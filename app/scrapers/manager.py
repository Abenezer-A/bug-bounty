import asyncio
import time
import logging
from typing import Dict, Any, Optional
from app.database import (
    upsert_program_with_targets,
    log_scrape_start,
    log_scrape_complete
)
from app.scrapers.bounty_targets import BountyTargetsFeedScraper
from app.scrapers.live_apis import YesWeHackLiveScraper, BugcrowdLiveScraper, HackerOneLiveScraper
from app.scrapers.disclose_io import DiscloseIoScraper
from app.scrapers.independent_giants import IndependentGiantsScraper

logger = logging.getLogger(__name__)

class ScrapeManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ScrapeManager, cls).__new__(cls)
            cls._instance.is_running = False
            cls._instance.current_job = None
            cls._instance.status = "idle"
            cls._instance.progress = 0
            cls._instance.total_tasks = 0
            cls._instance.last_result = None
        return cls._instance

    def get_status(self) -> Dict[str, Any]:
        return {
            "is_running": self.is_running,
            "current_job": self.current_job,
            "status": self.status,
            "progress": self.progress,
            "total_tasks": self.total_tasks,
            "last_result": self.last_result
        }

    async def run_sync(self, target_platform: Optional[str] = None):
        if self.is_running:
            return {"status": "error", "message": "Scrape already in progress"}

        self.is_running = True
        self.status = "starting"
        self.current_job = target_platform or "all"
        self.progress = 0

        # Run in background task so API responds immediately
        asyncio.create_task(self._execute_sync(target_platform))
        return {"status": "started", "job": self.current_job}

    async def _execute_sync(self, target_platform: Optional[str] = None):
        log_id = log_scrape_start(target_platform or "all")
        start_time = time.time()
        total_progs = 0
        total_targets = 0

        scrapers = []
        # Register available scrapers
        all_scrapers = [
            # Primary comprehensive datasets with full scopes
            ("hackerone", BountyTargetsFeedScraper("hackerone", "hackerone_data.json")),
            ("bugcrowd", BountyTargetsFeedScraper("bugcrowd", "bugcrowd_data.json")),
            ("intigriti", BountyTargetsFeedScraper("intigriti", "intigriti_data.json")),
            ("yeswehack", BountyTargetsFeedScraper("yeswehack", "yeswehack_data.json")),
            # Independent & Self-Hosted Bug Bounty Programs (Disclose.io + Tech Giants)
            ("independent_disclose", DiscloseIoScraper()),
            ("independent_giants", IndependentGiantsScraper()),
            # Live direct APIs for brand-new and freshly updated programs & logos
            ("yeswehack_live", YesWeHackLiveScraper()),
            ("bugcrowd_live", BugcrowdLiveScraper()),
            ("hackerone_live", HackerOneLiveScraper()),
        ]

        if target_platform and target_platform.lower() != "all":
            platform_lower = target_platform.lower()
            scrapers = [s for s in all_scrapers if platform_lower in s[0]]
            if not scrapers:
                scrapers = all_scrapers
        else:
            scrapers = all_scrapers

        self.total_tasks = len(scrapers)

        try:
            for idx, (plat_name, scraper) in enumerate(scrapers):
                self.status = f"Scraping {plat_name} ({idx+1}/{self.total_tasks})"
                self.progress = idx + 1
                logger.info(f"Executing scraper: {plat_name}")

                try:
                    items, targets_count = await scraper.scrape()
                    is_live_enrichment = plat_name.endswith("_live")
                    for item in items:
                        # For live enrichment, only replace targets if it actually provided targets
                        replace = False if is_live_enrichment and not item.get("targets") else True
                        upsert_program_with_targets(item["program"], item.get("targets", []), replace_targets=replace)
                    total_progs += len(items)
                    total_targets += targets_count
                except Exception as ex:
                    logger.error(f"Scraper error for {plat_name}: {ex}", exc_info=True)

            duration = round(time.time() - start_time, 2)
            msg = f"Successfully synced {total_progs} programs and {total_targets} targets across {len(scrapers)} sources."
            log_scrape_complete(log_id, "success", total_progs, total_targets, duration, msg)

            self.status = "completed"
            self.last_result = {
                "success": True,
                "duration_seconds": duration,
                "programs_count": total_progs,
                "targets_count": total_targets,
                "message": msg
            }
        except Exception as e:
            duration = round(time.time() - start_time, 2)
            logger.error(f"Fatal error in scrape execution: {e}", exc_info=True)
            log_scrape_complete(log_id, "error", total_progs, total_targets, duration, str(e))
            self.status = "failed"
            self.last_result = {
                "success": False,
                "duration_seconds": duration,
                "error": str(e)
            }
        finally:
            self.is_running = False
