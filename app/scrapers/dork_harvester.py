import re
import urllib.parse
import logging
import httpx
from typing import Dict, Any, List, Optional
from app.scrapers.base import classify_target

logger = logging.getLogger(__name__)

# Curated Google Dorks for independent / self-hosted bug bounties
GOOGLE_DORK_PRESETS = [
    {
        "id": "responsible_disclosure_bounty",
        "title": "Responsible Disclosure with Bounty Rewards",
        "dork": 'inurl:/responsible-disclosure "bug bounty" -site:hackerone.com -site:bugcrowd.com -site:intigriti.com',
        "description": "Finds self-hosted company disclosure pages explicitly mentioning bug bounties."
    },
    {
        "id": "security_txt_bounty",
        "title": "RFC 9116 Security.txt Policies",
        "dork": 'inurl:/.well-known/security.txt "policy:" "contact:"',
        "description": "Finds modern RFC 9116 security.txt files with defined vulnerability reporting policies."
    },
    {
        "id": "bug_bounty_hall_of_fame",
        "title": "Independent Bug Bounty & Hall of Fame",
        "dork": 'inurl:/bug-bounty "hall of fame" OR "rewards" -site:hackerone.com -site:bugcrowd.com',
        "description": "Discovers companies with self-run programs rewarding researchers with cash or Hall of Fame."
    },
    {
        "id": "security_advisory_swag",
        "title": "Vulnerability Disclosure with Swag / Rewards",
        "dork": 'inurl:/responsible-disclosure "swag" OR "reward" -site:hackerone.com',
        "description": "Finds companies offering merchandise, swag, or financial incentives directly."
    },
    {
        "id": "whitehat_programs",
        "title": "Self-Hosted Whitehat Programs",
        "dork": 'intitle:"whitehat" "bounty" OR "disclosure" -site:hackerone.com -site:bugcrowd.com',
        "description": "Targets independent corporate whitehat portals and reporting desks."
    },
    {
        "id": "vdp_terms",
        "title": "Vulnerability Disclosure Policy (VDP) Terms",
        "dork": '"vulnerability disclosure policy" "in scope" "out of scope" -site:hackerone.com -site:bugcrowd.com',
        "description": "Finds detailed independent scope definitions and safe harbor terms."
    }
]

async def probe_security_txt(domain: str) -> Optional[Dict[str, Any]]:
    """
    Probes https://<domain>/.well-known/security.txt and https://<domain>/security.txt (RFC 9116)
    and extracts contact, policy, acknowledgments, and hiring information.
    """
    clean_domain = domain.lower().strip()
    if clean_domain.startswith("https://") or clean_domain.startswith("http://"):
        parsed = urllib.parse.urlparse(clean_domain)
        clean_domain = parsed.netloc

    if clean_domain.startswith("www."):
        clean_domain = clean_domain[4:]

    urls_to_try = [
        f"https://{clean_domain}/.well-known/security.txt",
        f"https://{clean_domain}/security.txt",
        f"https://www.{clean_domain}/.well-known/security.txt"
    ]

    headers = {
        "User-Agent": "BountyRadar-SecurityScanner/1.0 (+https://github.com/BountyRadar)",
        "Accept": "text/plain"
    }

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, verify=False) as client:
        for url in urls_to_try:
            try:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200 and ("contact:" in resp.text.lower() or "policy:" in resp.text.lower()):
                    return parse_security_txt_content(clean_domain, url, resp.text)
            except Exception as e:
                logger.debug(f"Failed to probe {url}: {e}")

    return None

def parse_security_txt_content(domain: str, found_url: str, text: str) -> Dict[str, Any]:
    lines = text.splitlines()
    fields = {
        "contacts": [],
        "policies": [],
        "acknowledgments": [],
        "hiring": [],
        "expires": None,
        "canonical": None
    }

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip().lower()
            val = val.strip()

            if key == "contact":
                fields["contacts"].append(val)
            elif key == "policy":
                fields["policies"].append(val)
            elif key in ["acknowledgments", "acknowledgements"]:
                fields["acknowledgments"].append(val)
            elif key == "hiring":
                fields["hiring"].append(val)
            elif key == "expires":
                fields["expires"] = val
            elif key == "canonical":
                fields["canonical"] = val

    policy_url = fields["policies"][0] if fields["policies"] else found_url
    contact_email = next((c.replace("mailto:", "").strip() for c in fields["contacts"] if "@" in c), None)

    # Check for bounty indicators
    has_bounty = any(
        kw in text.lower()
        for kw in ["bounty", "reward", "compensation", "payout"]
    )

    handle = domain.replace(".", "-")
    name = f"{domain.capitalize()} Independent Bug Bounty"

    targets = [
        {
            "target": f"*.{domain}",
            "target_type": "wildcard",
            "in_scope": True,
            "eligible_for_bounty": has_bounty,
            "instruction": f"Wildcard scope for {domain}"
        },
        {
            "target": domain,
            "target_type": "domain",
            "in_scope": True,
            "eligible_for_bounty": has_bounty,
            "instruction": f"Primary domain"
        },
        {
            "target": policy_url,
            "target_type": "url",
            "in_scope": True,
            "eligible_for_bounty": False,
            "instruction": "Security Policy"
        }
    ]

    program = {
        "id": f"independent:{handle}",
        "platform": "independent",
        "handle": handle,
        "name": name,
        "url": policy_url,
        "logo_url": f"https://www.google.com/s2/favicons?domain={domain}&sz=64",
        "offers_bounties": has_bounty,
        "min_bounty": 0,
        "max_bounty": 0,
        "currency": "USD",
        "managed_by": "Independent (RFC 9116 security.txt)",
        "submission_state": "open",
        "raw_json": {
            "securitytxt_url": found_url,
            "contacts": fields["contacts"],
            "contact_email": contact_email,
            "acknowledgments": fields["acknowledgments"],
            "expires": fields["expires"]
        }
    }

    return {
        "program": program,
        "targets": targets
    }
