import logging
import urllib.parse
import httpx
from typing import List, Dict, Any, Tuple
from app.scrapers.base import BaseScraper, classify_target

logger = logging.getLogger(__name__)

DISCLOSE_IO_URL = "https://raw.githubusercontent.com/disclose/diodb/master/program-list.json"

class DiscloseIoScraper(BaseScraper):
    @property
    def platform_name(self) -> str:
        return "independent"

    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        logger.info(f"Fetching disclose.io independent bug bounty programs from {DISCLOSE_IO_URL}...")
        headers = {
            "User-Agent": "BountyRadar-Scraper/1.0",
            "Accept": "application/json"
        }
        async with httpx.AsyncClient(timeout=45.0, follow_redirects=True) as client:
            resp = await client.get(DISCLOSE_IO_URL, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        programs = []
        total_targets = 0

        for item in data:
            try:
                name = item.get("program_name")
                policy_url = item.get("policy_url")
                if not name or not policy_url:
                    continue

                # Parse domain from policy URL
                parsed = urllib.parse.urlparse(policy_url)
                domain = parsed.netloc.lower()
                if domain.startswith("www."):
                    domain = domain[4:]

                if not domain:
                    continue

                handle = domain.replace(".", "-")
                prog_id = f"independent:{handle}"

                offers_bounty_raw = str(item.get("offers_bounty", "")).lower()
                offers_bounties = offers_bounty_raw in ["yes", "true", "1"]
                offers_swag = bool(item.get("offers_swag", False))

                targets = []
                # In-scope base domain & wildcard
                targets.append({
                    "target": f"*.{domain}",
                    "target_type": "wildcard",
                    "in_scope": True,
                    "eligible_for_bounty": offers_bounties,
                    "instruction": f"Main domain wildcard for {name}"
                })
                targets.append({
                    "target": domain,
                    "target_type": "domain",
                    "in_scope": True,
                    "eligible_for_bounty": offers_bounties,
                    "instruction": f"Primary domain for {name}"
                })
                targets.append({
                    "target": policy_url,
                    "target_type": "url",
                    "in_scope": True,
                    "eligible_for_bounty": offers_bounties,
                    "instruction": "Security Policy & Disclosure URL"
                })

                if item.get("securitytxt_url"):
                    targets.append({
                        "target": item["securitytxt_url"],
                        "target_type": "url",
                        "in_scope": True,
                        "eligible_for_bounty": False,
                        "instruction": "RFC 9116 security.txt URL"
                    })

                prog = {
                    "id": prog_id,
                    "platform": "independent",
                    "handle": handle,
                    "name": name,
                    "url": policy_url,
                    "logo_url": f"https://www.google.com/s2/favicons?domain={domain}&sz=64",
                    "offers_bounties": offers_bounties,
                    "min_bounty": 0,
                    "max_bounty": 0,
                    "currency": "USD",
                    "managed_by": "Independent (Self-Hosted)",
                    "submission_state": "open" if item.get("policy_url_status") != "dead" else "paused",
                    "raw_json": {
                        "contact_email": item.get("contact_email"),
                        "offers_swag": offers_swag,
                        "hall_of_fame": item.get("hall_of_fame"),
                        "safe_harbor": item.get("safe_harbor"),
                        "securitytxt_url": item.get("securitytxt_url")
                    }
                }

                programs.append({
                    "program": prog,
                    "targets": targets
                })
                total_targets += len(targets)
            except Exception as e:
                logger.debug(f"Error parsing disclose.io item: {e}")

        logger.info(f"Loaded {len(programs)} independent programs and {total_targets} targets from disclose.io")
        return programs, total_targets
