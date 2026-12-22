import os
import asyncio
from typing import Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, PlainTextResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import BASE_DIR, HOST, PORT
from app.database import (
    init_db,
    query_programs,
    get_program_by_id,
    search_targets,
    get_stats,
    export_in_scope_targets,
    get_recent_logs,
    upsert_program_with_targets
)
from app.scrapers.manager import ScrapeManager
from app.scrapers.dork_harvester import GOOGLE_DORK_PRESETS, probe_security_txt

manager = ScrapeManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database on startup
    init_db()
    # Check if database is empty; if so, trigger initial sync in the background
    stats = get_stats()
    if stats["total_programs"] == 0:
        asyncio.create_task(manager.run_sync())
    yield

app = FastAPI(
    title="BountyRadar API",
    description="Universal Bug Bounty Aggregator & Intelligence Engine",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
async def root():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "BountyRadar API is running. Visit /docs for API documentation."}

@app.get("/api/stats")
async def api_stats():
    stats = get_stats()
    scrape_status = manager.get_status()
    stats["scrape_status"] = scrape_status
    return stats

@app.get("/api/programs")
async def api_get_programs(
    q: Optional[str] = Query(None, description="Search query for program name, handle, or target"),
    platform: Optional[str] = Query(None, description="Filter by platform (hackerone, bugcrowd, intigriti, yeswehack, independent)"),
    industry: Optional[str] = Query(None, description="Filter by industry domain (e.g. Agriculture & Food, Finance & Banking, etc.)"),
    bounties_only: Optional[bool] = Query(None, description="Filter programs offering cash rewards"),
    target_type: Optional[str] = Query(None, description="Filter by target type (wildcard, domain, url, cidr, etc.)"),
    sort: str = Query("name_asc", description="Sorting order (name_asc, name_desc, targets_desc, updated_desc, max_bounty_desc)"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(24, ge=1, le=100, description="Items per page")
):
    programs, total = query_programs(
        query=q,
        platform=platform,
        industry=industry,
        offers_bounties=bounties_only,
        target_type=target_type,
        sort_by=sort,
        page=page,
        per_page=per_page
    )
    total_pages = (total + per_page - 1) // per_page
    return {
        "items": programs,
        "pagination": {
            "total_items": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        }
    }

@app.get("/api/programs/{program_id}")
async def api_get_program(program_id: str):
    prog = get_program_by_id(program_id)
    if not prog:
        raise HTTPException(status_code=404, detail="Program not found")
    return prog

@app.get("/api/targets")
async def api_search_targets(
    q: str = Query(..., min_length=2, description="Target search query (e.g., example.com)"),
    target_type: Optional[str] = Query(None, description="Filter by target type"),
    in_scope_only: bool = Query(True, description="Only search in-scope targets"),
    limit: int = Query(50, ge=1, le=200, description="Max results")
):
    results = search_targets(
        query=q,
        target_type=target_type,
        in_scope_only=in_scope_only,
        limit=limit
    )
    return {
        "query": q,
        "count": len(results),
        "results": results
    }

@app.post("/api/scrape/trigger")
async def api_trigger_scrape(platform: Optional[str] = Query(None, description="Platform to scrape or all")):
    result = await manager.run_sync(platform)
    return result

@app.get("/api/scrape/status")
async def api_scrape_status():
    return manager.get_status()

@app.get("/api/dork/presets")
async def api_dork_presets():
    return {
        "presets": GOOGLE_DORK_PRESETS,
        "count": len(GOOGLE_DORK_PRESETS)
    }

@app.post("/api/dork/probe")
async def api_dork_probe(
    domain: str = Query(..., description="Company domain to probe for security.txt (e.g. stripe.com)"),
    auto_ingest: bool = Query(True, description="Automatically save to BountyRadar database if found")
):
    result = await probe_security_txt(domain)
    if not result:
        return {
            "found": False,
            "domain": domain,
            "message": f"No RFC 9116 security.txt or valid disclosure policy found on {domain}."
        }

    if auto_ingest:
        upsert_program_with_targets(result["program"], result["targets"])

    return {
        "found": True,
        "domain": domain,
        "ingested": auto_ingest,
        "program": result["program"],
        "targets_count": len(result["targets"]),
        "targets": result["targets"]
    }

@app.get("/api/logs")
async def api_logs(limit: int = Query(10, ge=1, le=50)):
    return get_recent_logs(limit)

@app.get("/api/export")
async def api_export_targets(
    format: str = Query("txt", pattern="^(txt|json)$"),
    target_type: Optional[str] = Query(None, description="Filter target type (e.g., wildcard, domain)"),
    platform: Optional[str] = Query(None, description="Filter platform")
):
    targets = export_in_scope_targets(target_type=target_type, platform=platform)

    filename = f"bounty_targets_{platform or 'all'}_{target_type or 'all'}.{format}"

    if format == "txt":
        content = "\n".join(targets)
        return PlainTextResponse(
            content=content,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    else:
        return JSONResponse(
            content={
                "count": len(targets),
                "platform": platform or "all",
                "target_type": target_type or "all",
                "targets": targets
            },
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
