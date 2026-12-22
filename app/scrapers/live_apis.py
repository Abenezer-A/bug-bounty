import logging
import httpx
from typing import List, Dict, Any, Tuple
from app.scrapers.base import BaseScraper, classify_target
from app.config import YESWEHACK_API_URL, HACKERONE_SEARCH_API_URL, BUGCROWD_ENGAGEMENTS_API_URL

logger = logging.getLogger(__name__)

class YesWeHackLiveScraper(BaseScraper):
    @property
    def platform_name(self) -> str:
        return "yeswehack_live"

    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        logger.info("Scraping YesWeHack direct API...")
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        programs = []
        page = 1
        max_pages = 5  # fetch top active pages

        async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
            while page <= max_pages:
                try:
                    resp = await client.get(f"{YESWEHACK_API_URL}?page={page}", headers=headers)
                    if resp.status_code != 200:
                        break
                    data = resp.json()
                    items = data.get("items", [])
                    if not items:
                        break

                    for item in items:
                        slug = item.get("slug")
                        if not slug:
                            continue
                        prog_id = f"yeswehack:{slug}"
                        name = item.get("title") or slug
                        url = f"https://yeswehack.com/programs/{slug}"
                        min_bounty = item.get("bounty_reward_min") or 0
                        max_bounty = item.get("bounty_reward_max") or 0
                        has_bounty = bool(item.get("bounty", False) or max_bounty > 0)
                        logo = item.get("thumbnail", {}).get("url") if isinstance(item.get("thumbnail"), dict) else None

                        prog = {
                            "id": prog_id,
                            "platform": "yeswehack",
                            "handle": slug,
                            "name": name,
                            "url": url,
                            "logo_url": logo,
                            "offers_bounties": has_bounty,
                            "min_bounty": min_bounty,
                            "max_bounty": max_bounty,
                            "currency": "EUR",
                            "managed_by": "YesWeHack",
                            "submission_state": "open" if not item.get("disabled") else "disabled",
                            "raw_json": {
                                "reports_count": item.get("reports_count"),
                                "vdp": item.get("vdp")
                            }
                        }
                        programs.append({
                            "program": prog,
                            "targets": []  # Scopes are detailed in the scope feed
                        })

                    page += 1
                except Exception as e:
                    logger.warning(f"Error scraping YesWeHack page {page}: {e}")
                    break

        logger.info(f"YesWeHack live API returned {len(programs)} programs")
        return programs, 0


class BugcrowdLiveScraper(BaseScraper):
    @property
    def platform_name(self) -> str:
        return "bugcrowd_live"

    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        logger.info("Scraping Bugcrowd direct engagements...")
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        programs = []

        async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
            try:
                resp = await client.get(BUGCROWD_ENGAGEMENTS_API_URL, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    engs = data.get("engagements", [])
                    for eng in engs:
                        brief_url = eng.get("briefUrl") or ""
                        handle = brief_url.strip("/").split("/")[-1] if brief_url else eng.get("name", "").lower().replace(" ", "-")
                        prog_id = f"bugcrowd:{handle}"
                        name = eng.get("name")
                        url = f"https://bugcrowd.com{brief_url}" if brief_url.startswith("/") else brief_url
                        logo = eng.get("logoUrl")
                        reward_summary = eng.get("rewardSummary", "")
                        has_bounty = bool(reward_summary and "$" in reward_summary)
                        
                        prog = {
                            "id": prog_id,
                            "platform": "bugcrowd",
                            "handle": handle,
                            "name": name,
                            "url": url,
                            "logo_url": logo,
                            "offers_bounties": has_bounty,
                            "min_bounty": 0,
                            "max_bounty": 0,
                            "currency": "USD",
                            "managed_by": "Bugcrowd",
                            "submission_state": "open",
                            "raw_json": {
                                "tagline": eng.get("tagline"),
                                "rewardSummary": reward_summary
                            }
                        }
                        programs.append({
                            "program": prog,
                            "targets": []
                        })
            except Exception as e:
                logger.warning(f"Error scraping Bugcrowd engagements: {e}")

        logger.info(f"Bugcrowd live engagements returned {len(programs)} programs")
        return programs, 0


class HackerOneLiveScraper(BaseScraper):
    @property
    def platform_name(self) -> str:
        return "hackerone_live"

    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        logger.info("Scraping HackerOne directory search API...")
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        programs = []
        page = 1
        max_pages = 3

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            while page <= max_pages:
                try:
                    url = f"{HACKERONE_SEARCH_API_URL}?query=type:hackerone&sort=published_at:descending&page={page}"
                    resp = await client.get(url, headers=headers)
                    if resp.status_code != 200:
                        break
                    data = resp.json()
                    results = data.get("results", [])
                    if not results:
                        break

                    for r in results:
                        handle = r.get("handle")
                        if not handle:
                            continue
                        prog_id = f"hackerone:{handle}"
                        name = r.get("name") or handle
                        url = f"https://hackerone.com/{handle}"
                        logo = r.get("profile_picture")
                        
                        prog = {
                            "id": prog_id,
                            "platform": "hackerone",
                            "handle": handle,
                            "name": name,
                            "url": url,
                            "logo_url": logo,
                            "offers_bounties": bool(r.get("internet_bug_bounty", False)),
                            "min_bounty": 0,
                            "max_bounty": 0,
                            "currency": "USD",
                            "managed_by": "HackerOne",
                            "submission_state": "open",
                            "raw_json": {
                                "about": r.get("about")
                            }
                        }
                        programs.append({
                            "program": prog,
                            "targets": []
                        })

                    page += 1
                except Exception as e:
                    logger.warning(f"Error scraping HackerOne search page {page}: {e}")
                    break

        logger.info(f"HackerOne directory search returned {len(programs)} programs")
        return programs, 0
