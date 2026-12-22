from typing import List, Dict, Any, Tuple
from app.scrapers.base import BaseScraper

class IndependentGiantsScraper(BaseScraper):
    @property
    def platform_name(self) -> str:
        return "independent_giants"

    async def scrape(self) -> Tuple[List[Dict[str, Any]], int]:
        giants = [
            {
                "program": {
                    "id": "independent:google-vrp",
                    "platform": "independent",
                    "handle": "google-vrp",
                    "name": "Google Vulnerability Reward Program (VRP)",
                    "url": "https://bughunters.google.com/",
                    "logo_url": "https://www.google.com/s2/favicons?domain=google.com&sz=64",
                    "offers_bounties": True,
                    "min_bounty": 500,
                    "max_bounty": 31337,
                    "currency": "USD",
                    "managed_by": "Google Security",
                    "submission_state": "open",
                    "raw_json": {
                        "contact": "https://g.co/vulnz",
                        "policy": "https://g.co/vrp",
                        "security_txt": "https://www.google.com/.well-known/security.txt"
                    }
                },
                "targets": [
                    {"target": "*.google.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Google Core Web Services"},
                    {"target": "*.youtube.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "YouTube Properties"},
                    {"target": "*.blogger.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Blogger"},
                    {"target": "*.android.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Android Ecosystem"},
                    {"target": "*.googleusercontent.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Google User Content"},
                    {"target": "https://bughunters.google.com", "target_type": "url", "in_scope": True, "eligible_for_bounty": True, "instruction": "Bug Hunters Portal"}
                ]
            },
            {
                "program": {
                    "id": "independent:microsoft-bounty",
                    "platform": "independent",
                    "handle": "microsoft-bounty",
                    "name": "Microsoft Bug Bounty Program",
                    "url": "https://www.microsoft.com/msrc/bounty",
                    "logo_url": "https://www.google.com/s2/favicons?domain=microsoft.com&sz=64",
                    "offers_bounties": True,
                    "min_bounty": 1000,
                    "max_bounty": 250000,
                    "currency": "USD",
                    "managed_by": "MSRC (Microsoft Security Response Center)",
                    "submission_state": "open",
                    "raw_json": {
                        "contact": "https://msrc.microsoft.com/create-report",
                        "policy": "https://www.microsoft.com/msrc/bounty"
                    }
                },
                "targets": [
                    {"target": "*.microsoft.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Microsoft Core"},
                    {"target": "*.azure.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Azure Cloud Services"},
                    {"target": "*.office.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Office 365"},
                    {"target": "*.live.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Microsoft Live"},
                    {"target": "*.windows.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Windows Services"},
                    {"target": "*.xbox.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Xbox Live"}
                ]
            },
            {
                "program": {
                    "id": "independent:apple-security-bounty",
                    "platform": "independent",
                    "handle": "apple-security-bounty",
                    "name": "Apple Security Bounty",
                    "url": "https://security.apple.com/bounty/",
                    "logo_url": "https://www.google.com/s2/favicons?domain=apple.com&sz=64",
                    "offers_bounties": True,
                    "min_bounty": 5000,
                    "max_bounty": 2000000,
                    "currency": "USD",
                    "managed_by": "Apple Product Security",
                    "submission_state": "open",
                    "raw_json": {
                        "contact": "https://security.apple.com",
                        "policy": "https://security.apple.com/bounty/guidelines/"
                    }
                },
                "targets": [
                    {"target": "*.apple.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Apple Web Infrastructure"},
                    {"target": "*.icloud.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "iCloud Cloud Services"},
                    {"target": "iOS / iPadOS Operating System", "target_type": "other", "in_scope": True, "eligible_for_bounty": True, "instruction": "Core OS & Kernel"},
                    {"target": "macOS Operating System", "target_type": "other", "in_scope": True, "eligible_for_bounty": True, "instruction": "macOS Kernel & Daemons"},
                    {"target": "watchOS & tvOS", "target_type": "other", "in_scope": True, "eligible_for_bounty": True, "instruction": "watchOS & tvOS Ecosystem"}
                ]
            },
            {
                "program": {
                    "id": "independent:meta-whitehat",
                    "platform": "independent",
                    "handle": "meta-whitehat",
                    "name": "Meta Bug Bounty (Whitehat)",
                    "url": "https://www.facebook.com/whitehat",
                    "logo_url": "https://www.google.com/s2/favicons?domain=meta.com&sz=64",
                    "offers_bounties": True,
                    "min_bounty": 500,
                    "max_bounty": 100000,
                    "currency": "USD",
                    "managed_by": "Meta Security",
                    "submission_state": "open",
                    "raw_json": {
                        "contact": "https://www.facebook.com/whitehat/report",
                        "policy": "https://www.facebook.com/whitehat"
                    }
                },
                "targets": [
                    {"target": "*.facebook.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Facebook Core"},
                    {"target": "*.instagram.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Instagram"},
                    {"target": "*.whatsapp.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "WhatsApp"},
                    {"target": "*.meta.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Meta Enterprise"},
                    {"target": "*.oculus.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Oculus / Quest VR"}
                ]
            },
            {
                "program": {
                    "id": "independent:netflix-bug-bounty",
                    "platform": "independent",
                    "handle": "netflix-bug-bounty",
                    "name": "Netflix Vulnerability Disclosure & Bounty",
                    "url": "https://netflix.com/responsible-disclosure",
                    "logo_url": "https://www.google.com/s2/favicons?domain=netflix.com&sz=64",
                    "offers_bounties": True,
                    "min_bounty": 500,
                    "max_bounty": 25000,
                    "currency": "USD",
                    "managed_by": "Netflix Security",
                    "submission_state": "open",
                    "raw_json": {
                        "contact": "security@netflix.com",
                        "policy": "https://netflix.com/responsible-disclosure"
                    }
                },
                "targets": [
                    {"target": "*.netflix.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Netflix Core"},
                    {"target": "*.nflxso.net", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Netflix Open Connect CDN"},
                    {"target": "*.nflxext.com", "target_type": "wildcard", "in_scope": True, "eligible_for_bounty": True, "instruction": "Netflix External"}
                ]
            }
        ]

        total_targets = sum(len(g["targets"]) for g in giants)
        return giants, total_targets
