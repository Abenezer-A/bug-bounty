import logging
import httpx
from typing import List, Dict, Any, Tuple
from app.config import BOUNTY_TARGETS_DATA_BASE
from app.scrapers.base import BaseScraper, classify_target

logger = logging.getLogger(__name__)

class BountyTargetsFeedScraper(BaseScraper):
    def __init__(self, platform: str, filename: str):
        self._platform = platform
        self._filename = filename
        self._url = f"{BOUNTY_TARGETS_DATA_BASE}/{filename}"

    @property
    def platform_name(self) -> str:
        return self._platform

    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        logger.info(f"Fetching {self._platform} dataset from {self._url}...")
        headers = {
            "User-Agent": "BountyRadar-Scraper/1.0",
            "Accept": "application/json"
        }
        async with httpx.AsyncClient(timeout=45.0, follow_redirects=True) as client:
            resp = await client.get(self._url, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        programs = []
        total_targets = 0

        for item in data:
            try:
                parsed_prog, parsed_targets = self._parse_item(item)
                if parsed_prog:
                    programs.append({
                        "program": parsed_prog,
                        "targets": parsed_targets
                    })
                    total_targets += len(parsed_targets)
            except Exception as e:
                logger.warning(f"Error parsing item in {self._platform}: {e}")

        logger.info(f"Loaded {len(programs)} programs and {total_targets} targets for {self._platform}")
        return programs, total_targets

    def _parse_item(self, item: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        if self._platform == "hackerone":
            return self._parse_hackerone(item)
        elif self._platform == "bugcrowd":
            return self._parse_bugcrowd(item)
        elif self._platform == "intigriti":
            return self._parse_intigriti(item)
        elif self._platform == "yeswehack":
            return self._parse_yeswehack(item)
        else:
            raise ValueError(f"Unsupported platform: {self._platform}")

    def _parse_hackerone(self, item: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        handle = item.get("handle") or str(item.get("id"))
        prog_id = f"hackerone:{handle}"
        name = item.get("name") or handle
        url = item.get("url") or f"https://hackerone.com/{handle}"
        offers_bounties = bool(item.get("offers_bounties", False))
        managed_by = "HackerOne Managed" if item.get("managed_program") else None
        submission_state = item.get("submission_state", "open")

        targets_obj = item.get("targets", {})
        in_scope_raw = targets_obj.get("in_scope", []) if isinstance(targets_obj, dict) else []
        out_of_scope_raw = targets_obj.get("out_of_scope", []) if isinstance(targets_obj, dict) else []

        targets = []
        for t in in_scope_raw:
            ident = t.get("asset_identifier") or ""
            if not ident:
                continue
            raw_type = (t.get("asset_type") or "").lower()
            target_type = raw_type if raw_type in ["wildcard", "url", "domain", "cidr"] else classify_target(ident)
            targets.append({
                "target": ident,
                "target_type": target_type,
                "in_scope": True,
                "eligible_for_bounty": bool(t.get("eligible_for_bounty", True)),
                "instruction": t.get("instruction") or ""
            })

        for t in out_of_scope_raw:
            ident = t.get("asset_identifier") or ""
            if not ident:
                continue
            targets.append({
                "target": ident,
                "target_type": classify_target(ident),
                "in_scope": False,
                "eligible_for_bounty": False,
                "instruction": t.get("instruction") or ""
            })

        prog = {
            "id": prog_id,
            "platform": "hackerone",
            "handle": handle,
            "name": name,
            "url": url,
            "logo_url": None,
            "offers_bounties": offers_bounties,
            "min_bounty": 0,
            "max_bounty": 0,
            "currency": "USD",
            "managed_by": managed_by,
            "submission_state": submission_state,
            "raw_json": {
                "offers_swag": item.get("offers_swag"),
                "allows_bounty_splitting": item.get("allows_bounty_splitting")
            }
        }
        return prog, targets

    def _parse_bugcrowd(self, item: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        url = item.get("url") or ""
        handle = url.strip("/").split("/")[-1] if url else (item.get("name") or "unknown").lower().replace(" ", "-")
        prog_id = f"bugcrowd:{handle}"
        name = item.get("name") or handle
        if not url.startswith("http"):
            url = f"https://bugcrowd.com{url}"

        max_payout = item.get("max_payout") or 0
        offers_bounties = bool(max_payout > 0)
        managed_by = "Bugcrowd Managed" if item.get("managed_by_bugcrowd") else None

        targets_obj = item.get("targets", {})
        in_scope_raw = targets_obj.get("in_scope", []) if isinstance(targets_obj, dict) else []
        out_of_scope_raw = targets_obj.get("out_of_scope", []) if isinstance(targets_obj, dict) else []

        targets = []
        for t in in_scope_raw:
            ident = t.get("target") or t.get("uri") or t.get("name") or ""
            if not ident:
                continue
            raw_type = (t.get("type") or "").lower()
            target_type = classify_target(ident) if raw_type in ["api", "other", ""] else raw_type
            targets.append({
                "target": ident,
                "target_type": target_type,
                "in_scope": True,
                "eligible_for_bounty": offers_bounties,
                "instruction": t.get("description") or ""
            })

        for t in out_of_scope_raw:
            ident = t.get("target") or t.get("uri") or t.get("name") or ""
            if not ident:
                continue
            targets.append({
                "target": ident,
                "target_type": classify_target(ident),
                "in_scope": False,
                "eligible_for_bounty": False,
                "instruction": t.get("description") or ""
            })

        prog = {
            "id": prog_id,
            "platform": "bugcrowd",
            "handle": handle,
            "name": name,
            "url": url,
            "logo_url": None,
            "offers_bounties": offers_bounties,
            "min_bounty": 0,
            "max_bounty": max_payout,
            "currency": "USD",
            "managed_by": managed_by,
            "submission_state": "open",
            "raw_json": {
                "safe_harbor": item.get("safe_harbor"),
                "allows_disclosure": item.get("allows_disclosure")
            }
        }
        return prog, targets

    def _parse_intigriti(self, item: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        handle = item.get("handle") or item.get("company_handle") or str(item.get("id"))
        prog_id = f"intigriti:{handle}"
        name = item.get("name") or handle
        url = item.get("url") or f"https://app.intigriti.com/programs/{item.get('company_handle', handle)}/{handle}/detail"

        min_b = item.get("min_bounty", {})
        max_b = item.get("max_bounty", {})
        min_amount = min_b.get("value", 0) if isinstance(min_b, dict) else (min_b or 0)
        max_amount = max_b.get("value", 0) if isinstance(max_b, dict) else (max_b or 0)
        currency = max_b.get("currency", "EUR") if isinstance(max_b, dict) else "EUR"
        offers_bounties = bool(max_amount > 0 or min_amount > 0)

        targets_obj = item.get("targets", {})
        in_scope_raw = targets_obj.get("in_scope", []) if isinstance(targets_obj, dict) else []
        out_of_scope_raw = targets_obj.get("out_of_scope", []) if isinstance(targets_obj, dict) else []

        targets = []
        for t in in_scope_raw:
            ident = t.get("endpoint") or ""
            if not ident:
                continue
            impact = (t.get("impact") or "").lower()
            eligible = offers_bounties and ("no bounty" not in impact)
            targets.append({
                "target": ident,
                "target_type": classify_target(ident),
                "in_scope": True,
                "eligible_for_bounty": eligible,
                "instruction": t.get("description") or ""
            })

        for t in out_of_scope_raw:
            ident = t.get("endpoint") or ""
            if not ident:
                continue
            targets.append({
                "target": ident,
                "target_type": classify_target(ident),
                "in_scope": False,
                "eligible_for_bounty": False,
                "instruction": t.get("description") or ""
            })

        prog = {
            "id": prog_id,
            "platform": "intigriti",
            "handle": handle,
            "name": name,
            "url": url,
            "logo_url": None,
            "offers_bounties": offers_bounties,
            "min_bounty": min_amount,
            "max_bounty": max_amount,
            "currency": currency or "EUR",
            "managed_by": "Intigriti",
            "submission_state": item.get("status", "open"),
            "raw_json": {
                "confidentiality_level": item.get("confidentiality_level")
            }
        }
        return prog, targets

    def _parse_yeswehack(self, item: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        prog_id_raw = item.get("id") or item.get("slug") or item.get("name")
        handle = str(prog_id_raw)
        prog_id = f"yeswehack:{handle}"
        name = item.get("name") or handle
        url = item.get("url") or f"https://yeswehack.com/programs/{handle}"

        min_amount = item.get("min_bounty") or 0
        max_amount = item.get("max_bounty") or 0
        offers_bounties = bool(max_amount > 0 or min_amount > 0)
        managed_by = "YesWeHack Managed" if item.get("managed") else None

        targets_obj = item.get("targets", {})
        in_scope_raw = targets_obj.get("in_scope", []) if isinstance(targets_obj, dict) else []
        out_of_scope_raw = targets_obj.get("out_of_scope", []) if isinstance(targets_obj, dict) else []

        targets = []
        for t in in_scope_raw:
            ident = t.get("target") or ""
            if not ident:
                continue
            targets.append({
                "target": ident,
                "target_type": classify_target(ident),
                "in_scope": True,
                "eligible_for_bounty": offers_bounties,
                "instruction": t.get("instruction") or ""
            })

        for t in out_of_scope_raw:
            ident = t.get("target") or ""
            if not ident:
                continue
            targets.append({
                "target": ident,
                "target_type": classify_target(ident),
                "in_scope": False,
                "eligible_for_bounty": False,
                "instruction": t.get("instruction") or ""
            })

        prog = {
            "id": prog_id,
            "platform": "yeswehack",
            "handle": handle,
            "name": name,
            "url": url,
            "logo_url": None,
            "offers_bounties": offers_bounties,
            "min_bounty": min_amount,
            "max_bounty": max_amount,
            "currency": "EUR",
            "managed_by": managed_by,
            "submission_state": "open" if not item.get("disabled") else "disabled",
            "raw_json": {}
        }
        return prog, targets
