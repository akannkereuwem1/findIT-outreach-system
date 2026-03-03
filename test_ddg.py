try:
    from duckduckgo_search import DDGS

    with DDGS() as ddgs:
        print("Testing text search...")
        results = list(ddgs.text("python programming", max_results=5))
        for r in results:
            print(f"- {r.get('title')}: {r.get('href')}")
            
except Exception as e:
    print(f"Error: {e}")
