from typing import List, Optional
from pydantic import BaseModel

class TargetItem(BaseModel):
    id: Optional[int] = None
    target: str
    target_type: str = "other"
    in_scope: bool = True
    eligible_for_bounty: bool = True
    instruction: Optional[str] = None

class ProgramItem(BaseModel):
    id: str
    platform: str
    handle: str
    name: str
    url: str
    logo_url: Optional[str] = None
    offers_bounties: bool = False
    min_bounty: float = 0
    max_bounty: float = 0
    currency: str = "USD"
    managed_by: Optional[str] = None
    submission_state: str = "open"
    in_scope_count: int = 0
    out_of_scope_count: int = 0
    targets: Optional[List[TargetItem]] = None

class ScrapeStatusResponse(BaseModel):
    is_running: bool
    current_job: Optional[str] = None
    status: str
    progress: int = 0
    total_tasks: int = 0
    last_result: Optional[dict] = None
