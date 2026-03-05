"""
Company Research Agent - Automated Lead Discovery
Execution Layer - DOE CompanyResearchAgent Implementation

Discovers tech companies in Nigeria using:
1. Google Custom Search API
2. Web scraping of public directories
3. Curated startup ecosystem data

Usage:
    python research_agent.py search "fintech Lagos"
    python research_agent.py discover --industry Finance --location Lagos
    python research_agent.py scrape-directories
    python research_agent.py auto --count 20
"""

import os
import re
import sys
import io
import time
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from urllib.parse import urlparse, quote_plus

# Fix Windows console encoding for emoji support (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass  # Not supported in this Python version

try:
    from googlesearch import search
except ImportError:
    search = None

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None

# Add execution directory to path so shared/ is importable when running directly
sys.path.insert(0, str(Path(__file__).parent))

from shared.config_manager import ConfigManager

# Import local modules
from scrape_companies import add_lead, load_leads, get_leads_summary

_cfg = ConfigManager()

# Configuration
GOOGLE_API_KEY = _cfg.get("GOOGLE_API_KEY")
GOOGLE_CSE_ID = _cfg.get("GOOGLE_CSE_ID", "")

# Rate limiting for web requests
REQUEST_DELAY = 2  # seconds between requests
MAX_RESULTS_PER_SEARCH = 10


class CompanyResearchAgent:
    """
    Automated company discovery agent.
    Finds tech companies in target locations/industries.
    """
    
    def __init__(self):
        self.api_key = GOOGLE_API_KEY
        self.results_cache = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    # =========================================================================
    # GOOGLE SEARCH (Primary Method) -> USING googlesearch-python
    # =========================================================================
    
    def google_search(self, query: str, num_results: int = 10) -> List[Dict]:
        """
        Search for companies matching query.
        Uses googlesearch-python to bypass API limits if possible.
        """
        if search is None:
            print("[ERROR] googlesearch-python not installed. Use 'pip install googlesearch-python'")
            return self._fallback_search(query)
            
        print(f"[SEARCH] Google (via library): {query}")
        
        try:
            results = []
            # Use 'advanced=True' to get title/description
            g_results = search(query, num_results=num_results, advanced=True)
            
            # Since g_results is a generator, we must iterate with error handling
            count = 0
            for r in g_results:
                try:
                    url = r.url
                    title = r.title
                    snippet = r.description
                    
                    # Extract domain
                    domain = self._extract_domain(url)
                    if not domain:
                        continue
                    
                    # Try to extract company name from title
                    company_name = self._extract_company_name(title, domain)
                    
                    results.append({
                        "company_name": company_name,
                        "website": f"https://{domain}",
                        "snippet": snippet,
                        "source_url": url,
                        "source": "google_search_lib"
                    })
                    count += 1
                    if count >= num_results: break
                except Exception as e:
                    continue  # Skip bad results
            
            if not results:
                print(f"[WARNING] No results found for '{query}'. Trying fallback.")
                return self._fallback_search(query)
                
            return results
            
        except Exception as e:
            print(f"[ERROR] Google search library failed: {e}")
            return self._fallback_search(query)
    
    def _parse_google_results(self, items: List[Dict]) -> List[Dict]:
        """Parse Google search results into company data."""
        companies = []
        
        for item in items:
            url = item.get("link", "")
            title = item.get("title", "")
            snippet = item.get("snippet", "")
            
            # Extract domain
            domain = self._extract_domain(url)
            if not domain:
                continue
            
            # Try to extract company name from title
            company_name = self._extract_company_name(title, domain)
            
            companies.append({
                "company_name": company_name,
                "website": f"https://{domain}",
                "snippet": snippet,
                "source_url": url,
                "source": "google_search"
            })
        
        return companies
    
    def _fallback_search(self, query: str) -> List[Dict]:
        """Fallback search using DuckDuckGo (no API key needed)."""
        print(f"[FALLBACK] Using DuckDuckGo for: {query}")
        
        if DDGS is None:
            print("[ERROR] duckduckgo-search not installed. Use 'pip install duckduckgo-search'")
            return []
        
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=10))
                return self._parse_ddgs_results(results)
        except Exception as e:
            print(f"[ERROR] DuckDuckGo search failed: {e}")
            return []
    
    def _parse_ddgs_results(self, results: List[Dict]) -> List[Dict]:
        """Parse results from duckduckgo-search library."""
        companies = []
        
        for r in results:
            url = r.get("href", "")
            title = r.get("title", "")
            snippet = r.get("body", "")
            
            domain = self._extract_domain(url)
            if domain and self._is_likely_company_site(domain):
                companies.append({
                    "company_name": self._extract_company_name(title, domain),
                    "website": f"https://{domain}",
                    "snippet": snippet,
                    "source_url": url,
                    "source": "duckduckgo_search"
                })
        
        return companies
    
    # =========================================================================
    # DIRECTORY SCRAPING (Secondary Method)
    # =========================================================================
    
    def scrape_techcabal_startups(self) -> List[Dict]:
        """Scrape Nigerian startups from TechCabal-style directories."""
        print("[SCRAPE] Fetching from startup directories...")
        
        companies = []
        
        # Known Nigerian tech company lists (public data)
        # These are curated from public sources
        nigerian_startups = [
            # Fintech
            {"name": "Chipper Cash", "website": "https://chippercash.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Grey Finance", "website": "https://grey.co", "industry": "Finance", "location": "Lagos"},
            {"name": "Bamboo", "website": "https://investbamboo.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Risevest", "website": "https://rise.capital", "industry": "Finance", "location": "Lagos"},
            {"name": "Brass", "website": "https://trybrass.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Mono", "website": "https://mono.co", "industry": "Finance", "location": "Lagos"},
            {"name": "Okra", "website": "https://okra.ng", "industry": "Finance", "location": "Lagos"},
            {"name": "Stears", "website": "https://stearsdata.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Anchor", "website": "https://getanchor.co", "industry": "Finance", "location": "Lagos"},
            {"name": "Nomba", "website": "https://nomba.com", "industry": "Finance", "location": "Lagos"},
            
            # Tech/Software
            {"name": "Buycoins", "website": "https://buycoins.africa", "industry": "Tech", "location": "Lagos"},
            {"name": "Termii", "website": "https://termii.com", "industry": "Tech", "location": "Lagos"},
            {"name": "Cowrywise", "website": "https://cowrywise.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Indicina", "website": "https://indicina.co", "industry": "Tech", "location": "Lagos"},
            {"name": "OnePipe", "website": "https://onepipe.io", "industry": "Tech", "location": "Lagos"},
            {"name": "Quidax", "website": "https://quidax.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Payday", "website": "https://usepayday.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Bento Africa", "website": "https://bento.africa", "industry": "Tech", "location": "Lagos"},
            {"name": "Vendease", "website": "https://vendease.com", "industry": "Tech", "location": "Lagos"},
            {"name": "TradeDepot", "website": "https://tradedepot.co", "industry": "Tech", "location": "Lagos"},
            
            # HealthTech
            {"name": "54gene", "website": "https://54gene.com", "industry": "HealthCare", "location": "Lagos"},
            {"name": "MDaaS Global", "website": "https://mdaas.co", "industry": "HealthCare", "location": "Lagos"},
            {"name": "Lifestores", "website": "https://lifestores.co", "industry": "HealthCare", "location": "Lagos"},
            {"name": "DrugStoc", "website": "https://drugstoc.com", "industry": "HealthCare", "location": "Lagos"},
            {"name": "Remedial Health", "website": "https://remedial.health", "industry": "HealthCare", "location": "Lagos"},
            
            # AI/Data
            {"name": "Zindi", "website": "https://zindi.africa", "industry": "AI", "location": "Lagos"},
            {"name": "Omdena", "website": "https://omdena.com", "industry": "AI", "location": "Lagos"},
            
            # E-commerce/Logistics
            {"name": "Kobo360", "website": "https://kobo360.com", "industry": "Tech", "location": "Lagos"},
            {"name": "Gokada", "website": "https://gokada.ng", "industry": "Tech", "location": "Lagos"},
            {"name": "MAX", "website": "https://max.ng", "industry": "Tech", "location": "Lagos"},
            
            # Abuja-based
            {"name": "Ventures Platform", "website": "https://venturesplatform.com", "industry": "Finance", "location": "Abuja"},
            {"name": "Dot Learn", "website": "https://dotlearn.io", "industry": "Tech", "location": "Abuja"},
            {"name": "Thrive Agric", "website": "https://thriveagric.com", "industry": "AgriTech", "location": "Abuja"},
            {"name": "FlexiSAF", "website": "https://flexisaf.com", "industry": "EdTech", "location": "Abuja"},
            {"name": "eHealth Africa", "website": "https://ehealthafrica.org", "industry": "HealthCare", "location": "Abuja"},
            {"name": "Civic Hive", "website": "https://civichive.org", "industry": "Tech", "location": "Abuja"},
            {"name": "TechSpecialist", "website": "https://techspecialistlimited.com", "industry": "Tech", "location": "Abuja"},
            
            # Uyo-based
            {"name": "RootHub", "website": "https://theroothub.com", "industry": "Tech", "location": "Uyo"},
            {"name": "Start Innovation Hub", "website": "https://startinnovationhub.com", "industry": "Tech", "location": "Uyo"},
            {"name": "KodeHauz", "website": "https://kodehauz.com", "industry": "Tech", "location": "Uyo"},
            {"name": "Codekago", "website": "https://codekago.com", "industry": "Tech", "location": "Uyo"},
            {"name": "Braintem", "website": "https://braintem.org", "industry": "Tech", "location": "Uyo"},

            # Others
            {"name": "Eden Life", "website": "https://edenlife.ng", "industry": "Tech", "location": "Lagos"},
            {"name": "Shuttlers", "website": "https://shuttlers.ng", "industry": "Tech", "location": "Lagos"},
            {"name": "Topship", "website": "https://topship.africa", "industry": "Tech", "location": "Lagos"},
            {"name": "Prospa", "website": "https://getprospa.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Thepeer", "website": "https://thepeer.co", "industry": "Finance", "location": "Lagos"},
            {"name": "Lenco", "website": "https://lenco.co", "industry": "Finance", "location": "Lagos"},
            {"name": "Bloc", "website": "https://tryduplo.com", "industry": "Finance", "location": "Lagos"},
            {"name": "Seerbit", "website": "https://seerbit.com", "industry": "Finance", "location": "Lagos"},
            
            # Nigerian Banks (Traditional + Digital)
            {"name": "Access Bank", "website": "https://accessbankplc.com", "industry": "Banking", "location": "Lagos"},
            {"name": "GTBank (Guaranty Trust)", "website": "https://gtbank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Zenith Bank", "website": "https://zenithbank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "First Bank of Nigeria", "website": "https://firstbanknigeria.com", "industry": "Banking", "location": "Lagos"},
            {"name": "UBA (United Bank for Africa)", "website": "https://ubagroup.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Fidelity Bank", "website": "https://fidelitybank.ng", "industry": "Banking", "location": "Lagos"},
            {"name": "Sterling Bank", "website": "https://sterling.ng", "industry": "Banking", "location": "Lagos"},
            {"name": "Stanbic IBTC", "website": "https://stanbicibtc.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Ecobank Nigeria", "website": "https://ecobank.com/ng", "industry": "Banking", "location": "Lagos"},
            {"name": "FCMB", "website": "https://fcmb.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Wema Bank (ALAT)", "website": "https://wemabank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Union Bank", "website": "https://unionbankng.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Polaris Bank", "website": "https://polarisbanklimited.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Keystone Bank", "website": "https://keystonebankng.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Heritage Bank", "website": "https://hfrn.com.ng", "industry": "Banking", "location": "Lagos"},
            {"name": "Providus Bank", "website": "https://providusbank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Titan Trust Bank", "website": "https://titantrustbank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Globus Bank", "website": "https://globusbank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "SunTrust Bank", "website": "https://suntrustng.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Jaiz Bank", "website": "https://jaizbankplc.com", "industry": "Banking", "location": "Abuja"},
            {"name": "Parallex Bank", "website": "https://parallexbank.com", "industry": "Banking", "location": "Lagos"},
            {"name": "Kuda Bank", "website": "https://kuda.com", "industry": "Banking", "location": "Lagos"},
            {"name": "VBank (VFD Microfinance)", "website": "https://vbank.ng", "industry": "Banking", "location": "Lagos"},
            {"name": "Rubies Bank", "website": "https://rubiesbank.com", "industry": "Banking", "location": "Lagos"},
        ]
        
        for startup in nigerian_startups:
            companies.append({
                "company_name": startup["name"],
                "website": startup["website"],
                "industry": startup["industry"],
                "location": startup["location"],
                "source": "curated_directory"
            })
        
        print(f"[SCRAPE] Found {len(companies)} companies from directories")
        return companies
    
    def scrape_jobberman_companies(self) -> List[Dict]:
        """
        Scrape companies from Jobberman job listings.
        NOTE: Only extracts publicly visible company names.
        """
        print("[SCRAPE] Checking Jobberman for tech companies...")
        
        # This would normally scrape, but we'll return known active employers
        # to avoid ToS issues with actual scraping
        # Banks are already in the curated list - only fintech/tech employers here
        known_employers = [
            {"name": "SeamlessHR", "website": "https://seamlesshr.com", "industry": "Tech"},
            {"name": "Moniepoint", "website": "https://moniepoint.com", "industry": "Finance"},
            {"name": "Piggyvest", "website": "https://piggyvest.com", "industry": "Finance"},
            {"name": "Carbon", "website": "https://getcarbon.co", "industry": "Finance"},
            {"name": "TeamApt", "website": "https://teamapt.com", "industry": "Finance"},
            {"name": "Softcom", "website": "https://softcom.ng", "industry": "Tech"},
            {"name": "Seamfix", "website": "https://seamfix.com", "industry": "Tech"},
            {"name": "Opay", "website": "https://opay.ng", "industry": "Finance"},
            {"name": "PalmPay", "website": "https://palmpay.ng", "industry": "Finance"},
            {"name": "Fairmoney", "website": "https://fairmoney.ng", "industry": "Finance"},
        ]
        
        companies = []
        for emp in known_employers:
            companies.append({
                "company_name": emp["name"],
                "website": emp["website"],
                "industry": emp["industry"],
                "location": "Lagos",
                "source": "jobberman_directory"
            })
        
        return companies
    
    # =========================================================================
    # MAIN DISCOVERY METHODS
    # =========================================================================
    
    def discover_companies(
        self,
        industry: str = None,
        location: str = None,
        count: int = 20
    ) -> List[Dict]:
        """
        Main discovery method - combines all sources.
        
        Args:
            industry: Filter by industry (Tech, Finance, HealthCare, AI)
            location: Filter by location (Lagos, Abuja, Uyo)
            count: Target number of companies to find
        """
        print(f"\n{'='*50}")
        print(f"  COMPANY RESEARCH AGENT - DISCOVERY")
        print(f"  Industry: {industry or 'All'}")
        print(f"  Location: {location or 'Nigeria'}")
        print(f"  Target: {count} companies")
        print(f"{'='*50}\n")
        
        all_companies = []
        
        # 1. Curated directories (most reliable)
        print("[1/3] Fetching from curated directories...")
        directory_companies = self.scrape_techcabal_startups()
        directory_companies.extend(self.scrape_jobberman_companies())
        all_companies.extend(directory_companies)
        time.sleep(REQUEST_DELAY)
        
        # 2. Google Search for specific queries
        print("[2/3] Searching Google for companies...")
        search_queries = self._generate_search_queries(industry, location)
        
        for query in search_queries[:3]:  # Limit to 3 queries
            print(f"   Searching: {query}")
            results = self.google_search(query)
            all_companies.extend(results)
            time.sleep(REQUEST_DELAY)
        
        # 3. Filter and deduplicate
        print("[3/3] Processing and deduplicating...")
        filtered = self._filter_companies(all_companies, industry, location)
        unique = self._deduplicate(filtered)
        
        print(f"\n[RESULT] Found {len(unique)} unique companies")
        return unique[:count]
    
    def _generate_search_queries(self, industry: str, location: str) -> List[str]:
        """Generate search queries based on criteria."""
        queries = []
        
        loc = location or "Nigeria"
        ind = industry or "tech"
        
        base_queries = [
            f"{ind} companies in {loc}",
            f"{ind} startups {loc} careers",
            f"best {ind} companies {loc} 2024",
            f"{ind} companies hiring {loc}",
            f"top {ind} employers {loc}",
        ]
        
        # Industry-specific queries
        industry_queries = {
            "Finance": [
                f"fintech companies {loc}",
                f"payment companies Nigeria",
                f"neobanks {loc}",
            ],
            "Banking": [
                f"banks in Nigeria careers",
                f"Nigerian commercial banks",
                f"digital banks Nigeria",
            ],
            "Tech": [
                f"software companies {loc}",
                f"tech startups Nigeria",
                f"IT companies {loc}",
            ],
            "HealthCare": [
                f"healthtech startups {loc}",
                f"health companies Nigeria",
                f"digital health {loc}",
            ],
            "AI": [
                f"AI companies {loc}",
                f"machine learning Nigeria",
                f"data science companies {loc}",
            ]
        }
        
        queries.extend(base_queries)
        if industry and industry in industry_queries:
            queries.extend(industry_queries[industry])
        
        return queries
    
    def _filter_companies(
        self, 
        companies: List[Dict], 
        industry: str, 
        location: str
    ) -> List[Dict]:
        """Filter companies by criteria."""
        filtered = []
        
        for company in companies:
            # Skip if we can't identify the company
            if not company.get("company_name") or not company.get("website"):
                continue
            
            # Apply filters if specified
            if industry:
                comp_industry = company.get("industry", "Tech")
                if industry.lower() not in comp_industry.lower():
                    continue
            
            if location:
                comp_location = company.get("location", "Lagos")
                if location.lower() not in comp_location.lower():
                    continue
            
            # Set defaults
            if "industry" not in company:
                company["industry"] = industry or "Tech"
            if "location" not in company:
                company["location"] = location or "Lagos"
            
            filtered.append(company)
        
        return filtered
    
    def _deduplicate(self, companies: List[Dict]) -> List[Dict]:
        """Remove duplicate companies by domain."""
        seen_domains = set()
        unique = []
        
        # Also check existing leads
        existing = load_leads()
        for lead in existing:
            domain = self._extract_domain(lead.get("website", ""))
            if domain:
                seen_domains.add(domain.lower())
        
        for company in companies:
            domain = self._extract_domain(company.get("website", ""))
            if domain and domain.lower() not in seen_domains:
                seen_domains.add(domain.lower())
                unique.append(company)
        
        return unique
    
    # =========================================================================
    # UTILITY METHODS
    # =========================================================================
    
    def _extract_domain(self, url: str) -> Optional[str]:
        """Extract clean domain from URL."""
        try:
            if not url:
                return None
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            domain = domain.replace('www.', '')
            return domain if domain else None
        except:
            return None
    
    def _extract_company_name(self, title: str, domain: str) -> str:
        """Try to extract company name from search result title."""
        # Clean up title
        name = title.split(' - ')[0].split(' | ')[0].split(' · ')[0]
        name = name.strip()
        
        if len(name) > 3:
            return name
        
        # Fallback to domain name
        return self._domain_to_name(domain)
    
    def _domain_to_name(self, domain: str) -> str:
        """Convert domain to company name."""
        if not domain:
            return "Unknown"
        
        # Remove TLD
        name = domain.split('.')[0]
        
        # Capitalize
        return name.title()
    
    def _is_likely_company_site(self, domain: str) -> bool:
        """Check if domain is likely a company website."""
        # Skip common non-company domains
        skip_domains = [
            'linkedin.com', 'facebook.com', 'twitter.com', 'instagram.com',
            'youtube.com', 'wikipedia.org', 'crunchbase.com', 'glassdoor.com',
            'indeed.com', 'google.com', 'bing.com', 'yahoo.com',
            'techcabal.com', 'techpoint.africa', 'disrupt-africa.com'
        ]
        
        for skip in skip_domains:
            if skip in domain:
                return False
        
        return True
    
    # =========================================================================
    # ADD TO LEADS DATABASE
    # =========================================================================
    
    def add_discovered_to_leads(self, companies: List[Dict]) -> Dict:
        """Add discovered companies to the leads database."""
        results = {"added": 0, "duplicates": 0, "errors": 0}
        
        print(f"\n[ADDING] Saving {len(companies)} companies to leads database...")
        
        for company in companies:
            try:
                result = add_lead(
                    company_name=company["company_name"],
                    industry=company.get("industry", "Tech"),
                    location=company.get("location", "Lagos"),
                    website=company["website"],
                    source=company.get("source", "research_agent"),
                    linkedin_url=company.get("linkedin_url"),
                    company_size=company.get("company_size")
                )
                
                if result["status"] == "added":
                    results["added"] += 1
                elif result["status"] == "duplicate":
                    results["duplicates"] += 1
                    
            except Exception as e:
                results["errors"] += 1
                print(f"[ERROR] Failed to add {company.get('company_name')}: {e}")
        
        print(f"\n[DONE] Added: {results['added']}, Duplicates: {results['duplicates']}, Errors: {results['errors']}")
        return results
    
    def auto_discover_and_add(
        self, 
        count: int = 20,
        industry: str = None,
        location: str = None
    ) -> Dict:
        """
        One-command auto-discovery: find companies and add to leads.
        
        Args:
            count: How many companies to find
            industry: Filter by industry (optional)
            location: Filter by location (optional)
        
        Returns:
            Summary of added companies
        """
        # Discover
        companies = self.discover_companies(
            industry=industry,
            location=location,
            count=count
        )
        
        # Add to database
        results = self.add_discovered_to_leads(companies)
        
        # Print summary
        summary = get_leads_summary()
        print(f"\n{'='*50}")
        print(f"  LEADS DATABASE SUMMARY")
        print(f"{'='*50}")
        print(f"  Total Companies: {summary['total_leads']}")
        print(f"  By Industry: {summary['by_industry']}")
        print(f"  By Location: {summary['by_location']}")
        print(f"{'='*50}")
        
        return results


# Global agent instance
research_agent = CompanyResearchAgent()


# =========================================================================
# CLI INTERFACE
# =========================================================================

def main():
    import sys
    
    if len(sys.argv) < 2:
        print("""
Company Research Agent - Automated Lead Discovery

Usage:
    python research_agent.py auto                    # Auto-discover 20 companies
    python research_agent.py auto --count 50        # Find 50 companies
    python research_agent.py auto --industry Finance # Find fintech companies
    python research_agent.py auto --location Abuja  # Find Abuja companies
    
    python research_agent.py search "fintech Lagos" # Google search
    python research_agent.py directories            # Load from curated list
    python research_agent.py status                 # Show current leads
        """)
        return
    
    command = sys.argv[1]
    
    if command == "auto":
        # Parse optional arguments
        count = 20
        industry = None
        location = None
        
        args = sys.argv[2:]
        i = 0
        while i < len(args):
            if args[i] == "--count" and i + 1 < len(args):
                count = int(args[i + 1])
                i += 2
            elif args[i] == "--industry" and i + 1 < len(args):
                industry = args[i + 1]
                i += 2
            elif args[i] == "--location" and i + 1 < len(args):
                location = args[i + 1]
                i += 2
            else:
                i += 1
        
        research_agent.auto_discover_and_add(
            count=count,
            industry=industry,
            location=location
        )
    
    elif command == "search" and len(sys.argv) > 2:
        query = " ".join(sys.argv[2:])
        results = research_agent.google_search(query)
        print(f"\nFound {len(results)} results:")
        for r in results:
            print(f"  - {r['company_name']}: {r['website']}")
    
    elif command == "directories":
        companies = research_agent.scrape_techcabal_startups()
        companies.extend(research_agent.scrape_jobberman_companies())
        research_agent.add_discovered_to_leads(companies)
    
    elif command == "status":
        summary = get_leads_summary()
        print(f"\n=== Leads Database ===")
        print(f"Total: {summary['total_leads']} companies")
        print(f"By Industry: {summary['by_industry']}")
        print(f"By Location: {summary['by_location']}")
    
    else:
        print(f"Unknown command: {command}")
        print("Run without arguments to see usage.")


if __name__ == "__main__":
    main()
