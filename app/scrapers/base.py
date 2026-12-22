import re
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple

IP_OR_CIDR_PATTERN = re.compile(r"^(\d{1,3}\.){3}\d{1,3}(/\d{1,2})?$")
DOMAIN_PATTERN = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)+$")

def classify_target(target_str: str) -> str:
    t = target_str.strip().lower()
    if not t:
        return "other"
    
    if "*" in t:
        return "wildcard"
    
    if IP_OR_CIDR_PATTERN.match(t):
        return "cidr"
    
    if t.startswith("http://") or t.startswith("https://"):
        if "play.google.com" in t or "apps.apple.com" in t:
            return "mobile"
        if "github.com" in t or "gitlab.com" in t:
            return "source_code"
        return "url"
    
    if "android" in t or "play.google.com" in t or re.match(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$", t) and ("app" in t or "mobile" in t):
        return "android"
        
    if "ios" in t or "testflight" in t or "apple.com" in t:
        return "ios"
        
    if DOMAIN_PATTERN.match(t):
        return "domain"
        
    return "other"

class BaseScraper(ABC):
    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Name of the platform (e.g. 'hackerone', 'bugcrowd')"""
        pass

    @abstractmethod
    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        """
        Execute scrape. Returns:
        - List of dicts representing programs and their targets
        - Total count of targets found
        """
        pass
