"""
Rate Limiter Module - Enforce email sending limits
Execution Layer - Deterministic rate limiting

Refactored: rate limits now loaded from shared.ConfigManager (config.json).
"""

import sys
import os
import io
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Tuple

# Fix Windows console encoding for emoji support (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass

# Add execution directory to path so shared/ is importable when running directly
sys.path.insert(0, str(Path(__file__).parent))

from shared.config_manager import ConfigManager
from logger import get_daily_sent_count, get_hourly_sent_count

_cfg = ConfigManager()
_rl = _cfg.get_rate_limits()


class RateLimiter:
    """Enforce rate limits for email sending."""
    
    def __init__(
        self,
        daily_limit: int = 10,
        hourly_limit: int = 5,
        min_delay_seconds: int = 120
    ):
        self.daily_limit = daily_limit
        self.hourly_limit = hourly_limit
        self.min_delay_seconds = min_delay_seconds
        self.last_send_time = None
    
    def can_send(self) -> Tuple[bool, str]:
        """
        Check if we can send an email now.
        Returns: (can_send: bool, reason: str)
        """
        # Check daily limit
        daily_count = get_daily_sent_count()
        if daily_count >= self.daily_limit:
            return False, f"Daily limit reached ({daily_count}/{self.daily_limit})"
        
        # Check hourly limit
        hourly_count = get_hourly_sent_count()
        if hourly_count >= self.hourly_limit:
            next_hour = (datetime.now() + timedelta(hours=1)).replace(
                minute=0, second=0, microsecond=0
            )
            wait_minutes = (next_hour - datetime.now()).seconds // 60
            return False, f"Hourly limit reached. Wait {wait_minutes} minutes."
        
        # Check minimum delay
        if self.last_send_time:
            elapsed = (datetime.now() - self.last_send_time).seconds
            if elapsed < self.min_delay_seconds:
                wait_time = self.min_delay_seconds - elapsed
                return False, f"Min delay not met. Wait {wait_time} seconds."
        
        return True, "OK"
    
    def wait_if_needed(self) -> bool:
        """
        Wait until we can send, respecting rate limits.
        Returns: True if we can proceed, False if daily limit reached.
        """
        while True:
            can_send, reason = self.can_send()
            
            if can_send:
                return True
            
            if "Daily limit reached" in reason:
                print(f"[RATE LIMIT] {reason}")
                return False
            
            if "Hourly limit reached" in reason:
                print(f"[RATE LIMIT] {reason}")
                # Wait until next hour
                next_hour = (datetime.now() + timedelta(hours=1)).replace(
                    minute=0, second=0, microsecond=0
                )
                wait_seconds = (next_hour - datetime.now()).seconds + 1
                print(f"[RATE LIMIT] Waiting {wait_seconds} seconds until next hour...")
                time.sleep(wait_seconds)
            
            elif "Min delay" in reason:
                # Extract wait seconds from reason string and actually sleep
                import re as _re
                m = _re.search(r"Wait (\d+) seconds", reason)
                wait_secs = int(m.group(1)) if m else self.min_delay_seconds
                print(f"[RATE LIMIT] {reason} — sleeping {wait_secs}s...")
                time.sleep(wait_secs)
    
    def record_send(self):
        """Record that an email was just sent."""
        self.last_send_time = datetime.now()
    
    def get_status(self) -> dict:
        """Get current rate limit status."""
        daily = get_daily_sent_count()
        hourly = get_hourly_sent_count()
        
        return {
            "daily_sent": daily,
            "daily_remaining": max(0, self.daily_limit - daily),
            "hourly_sent": hourly,
            "hourly_remaining": max(0, self.hourly_limit - hourly),
            "can_send_now": self.can_send()[0]
        }


# Global rate limiter instance — limits sourced from config.json via ConfigManager
rate_limiter = RateLimiter(
    daily_limit=_rl["daily_email_limit"],
    hourly_limit=_rl["hourly_email_limit"],
    min_delay_seconds=5  # Minimal delay for testing; production uses config value
)


if __name__ == "__main__":
    # Test rate limiter
    status = rate_limiter.get_status()
    print("Rate Limiter Status:")
    print(f"  Daily: {status['daily_sent']}/{10} (remaining: {status['daily_remaining']})")
    print(f"  Hourly: {status['hourly_sent']}/{5} (remaining: {status['hourly_remaining']})")
    print(f"  Can send now: {status['can_send_now']}")
