import sqlite3
import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from app.config import DB_PATH
from app.scrapers.classifier import classify_program_industry

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS programs (
        id TEXT PRIMARY KEY,
        platform TEXT NOT NULL,
        handle TEXT NOT NULL,
        name TEXT NOT NULL,
        url TEXT NOT NULL,
        logo_url TEXT,
        offers_bounties INTEGER NOT NULL DEFAULT 0,
        min_bounty REAL DEFAULT 0,
        max_bounty REAL DEFAULT 0,
        currency TEXT DEFAULT 'USD',
        managed_by TEXT,
        industry TEXT DEFAULT 'Technology & SaaS',
        submission_state TEXT DEFAULT 'open',
        in_scope_count INTEGER DEFAULT 0,
        out_of_scope_count INTEGER DEFAULT 0,
        raw_json TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_programs_platform ON programs(platform);
    CREATE INDEX IF NOT EXISTS idx_programs_offers_bounties ON programs(offers_bounties);
    CREATE INDEX IF NOT EXISTS idx_programs_name ON programs(name);
    CREATE INDEX IF NOT EXISTS idx_programs_updated ON programs(updated_at DESC);

    CREATE TABLE IF NOT EXISTS targets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        program_id TEXT NOT NULL,
        target TEXT NOT NULL,
        target_type TEXT NOT NULL DEFAULT 'other',
        in_scope INTEGER NOT NULL DEFAULT 1,
        eligible_for_bounty INTEGER NOT NULL DEFAULT 1,
        instruction TEXT,
        FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_targets_program_id ON targets(program_id);
    CREATE INDEX IF NOT EXISTS idx_targets_target ON targets(target);
    CREATE INDEX IF NOT EXISTS idx_targets_type ON targets(target_type);
    CREATE INDEX IF NOT EXISTS idx_targets_in_scope ON targets(in_scope);

    CREATE TABLE IF NOT EXISTS scrape_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        platform TEXT NOT NULL,
        status TEXT NOT NULL,
        programs_found INTEGER DEFAULT 0,
        targets_found INTEGER DEFAULT 0,
        started_at TEXT NOT NULL,
        completed_at TEXT,
        duration_seconds REAL DEFAULT 0,
        message TEXT
    );
    """)

    # Check if 'industry' column exists; if not, add it
    cursor.execute("PRAGMA table_info(programs)")
    columns = [row[1] for row in cursor.fetchall()]
    if "industry" not in columns:
        cursor.execute("ALTER TABLE programs ADD COLUMN industry TEXT DEFAULT 'Technology & SaaS'")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_programs_industry ON programs(industry)")

    # Backfill missing industries
    cursor.execute("SELECT id, name, handle, url, platform, raw_json FROM programs WHERE industry IS NULL OR industry = '' OR industry = 'Technology & SaaS'")
    to_backfill = cursor.fetchall()
    for row in to_backfill:
        pid, name, handle, url, platform, raw_json_str = row
        cat = classify_program_industry(name, handle=handle, url=url, platform=platform)
        if cat != "Technology & SaaS":
            cursor.execute("UPDATE programs SET industry = ? WHERE id = ?", (cat, pid))

    conn.commit()
    conn.close()

def upsert_program_with_targets(prog: Dict[str, Any], targets: Optional[List[Dict[str, Any]]] = None, replace_targets: bool = True):
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    cursor = conn.cursor()

    try:
        targets_list = targets if targets is not None else []
        in_scope_count = sum(1 for t in targets_list if t.get("in_scope", 1))
        out_of_scope_count = len(targets_list) - in_scope_count

        # Automatically classify industry if not explicitly supplied
        industry = prog.get("industry")
        if not industry:
            industry = classify_program_industry(
                name=prog.get("name", ""),
                handle=prog.get("handle", ""),
                url=prog.get("url", ""),
                platform=prog.get("platform", ""),
                raw_industry=prog.get("raw_industry"),
                targets=[t["target"] for t in targets_list if t.get("target")]
            )

        cursor.execute("""
            INSERT INTO programs (
                id, platform, handle, name, url, logo_url,
                offers_bounties, min_bounty, max_bounty, currency,
                managed_by, industry, submission_state, in_scope_count, out_of_scope_count,
                raw_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                platform = excluded.platform,
                handle = excluded.handle,
                name = excluded.name,
                url = excluded.url,
                logo_url = coalesce(excluded.logo_url, programs.logo_url),
                offers_bounties = excluded.offers_bounties,
                min_bounty = CASE WHEN excluded.min_bounty > 0 THEN excluded.min_bounty ELSE programs.min_bounty END,
                max_bounty = CASE WHEN excluded.max_bounty > 0 THEN excluded.max_bounty ELSE programs.max_bounty END,
                currency = excluded.currency,
                managed_by = coalesce(excluded.managed_by, programs.managed_by),
                industry = excluded.industry,
                submission_state = excluded.submission_state,
                in_scope_count = CASE WHEN ? THEN excluded.in_scope_count ELSE programs.in_scope_count END,
                out_of_scope_count = CASE WHEN ? THEN excluded.out_of_scope_count ELSE programs.out_of_scope_count END,
                raw_json = coalesce(excluded.raw_json, programs.raw_json),
                updated_at = excluded.updated_at
        """, (
            prog["id"],
            prog["platform"],
            prog["handle"],
            prog["name"],
            prog["url"],
            prog.get("logo_url"),
            1 if prog.get("offers_bounties") else 0,
            prog.get("min_bounty", 0) or 0,
            prog.get("max_bounty", 0) or 0,
            prog.get("currency", "USD") or "USD",
            prog.get("managed_by"),
            industry,
            prog.get("submission_state", "open"),
            in_scope_count,
            out_of_scope_count,
            json.dumps(prog.get("raw_json", {})) if prog.get("raw_json") else None,
            now,
            now,
            1 if replace_targets else 0,
            1 if replace_targets else 0
        ))

        # Only replace targets if replace_targets is True
        if replace_targets:
            cursor.execute("DELETE FROM targets WHERE program_id = ?", (prog["id"],))

            if targets_list:
                cursor.executemany("""
                    INSERT INTO targets (
                        program_id, target, target_type, in_scope, eligible_for_bounty, instruction
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, [
                    (
                        prog["id"],
                        t["target"].strip(),
                        t.get("target_type", "other"),
                        1 if t.get("in_scope", True) else 0,
                        1 if t.get("eligible_for_bounty", True) else 0,
                        t.get("instruction")
                    )
                    for t in targets_list if t.get("target") and t["target"].strip()
                ])

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def query_programs(
    query: Optional[str] = None,
    platform: Optional[str] = None,
    industry: Optional[str] = None,
    offers_bounties: Optional[bool] = None,
    target_type: Optional[str] = None,
    sort_by: str = "name_asc",
    page: int = 1,
    per_page: int = 24
) -> Tuple[List[Dict[str, Any]], int]:
    conn = get_connection()
    cursor = conn.cursor()

    conditions = ["1=1"]
    params = []

    if platform and platform.lower() != "all":
        conditions.append("p.platform = ?")
        params.append(platform.lower())

    if industry and industry.lower() != "all":
        conditions.append("p.industry = ?")
        params.append(industry)

    if offers_bounties is not None:
        conditions.append("p.offers_bounties = ?")
        params.append(1 if offers_bounties else 0)

    if query:
        q = f"%{query}%"
        conditions.append("""(
            p.name LIKE ? OR
            p.handle LIKE ? OR
            EXISTS (SELECT 1 FROM targets t WHERE t.program_id = p.id AND t.target LIKE ?)
        )""")
        params.extend([q, q, q])

    if target_type and target_type.lower() != "all":
        conditions.append("""
            EXISTS (SELECT 1 FROM targets t WHERE t.program_id = p.id AND t.target_type = ?)
        """)
        params.append(target_type.lower())

    where_clause = " AND ".join(conditions)

    # Count total
    count_sql = f"SELECT COUNT(*) FROM programs p WHERE {where_clause}"
    cursor.execute(count_sql, params)
    total_count = cursor.fetchone()[0]

    # Sorting
    sort_dict = {
        "name_asc": "p.name COLLATE NOCASE ASC",
        "name_desc": "p.name COLLATE NOCASE DESC",
        "targets_desc": "p.in_scope_count DESC",
        "updated_desc": "p.updated_at DESC",
        "max_bounty_desc": "p.max_bounty DESC"
    }
    order_by = sort_dict.get(sort_by, "p.name COLLATE NOCASE ASC")

    offset = (page - 1) * per_page
    query_sql = f"""
        SELECT p.id, p.platform, p.handle, p.name, p.url, p.logo_url,
               p.offers_bounties, p.min_bounty, p.max_bounty, p.currency,
               p.managed_by, p.industry, p.submission_state, p.in_scope_count, p.out_of_scope_count,
               p.updated_at
        FROM programs p
        WHERE {where_clause}
        ORDER BY {order_by}
        LIMIT ? OFFSET ?
    """
    cursor.execute(query_sql, params + [per_page, offset])
    rows = cursor.fetchall()
    programs = [dict(r) for r in rows]

    conn.close()
    return programs, total_count

def get_program_by_id(program_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM programs WHERE id = ?", (program_id,))
    prog_row = cursor.fetchone()
    if not prog_row:
        conn.close()
        return None

    program = dict(prog_row)

    cursor.execute("""
        SELECT id, target, target_type, in_scope, eligible_for_bounty, instruction
        FROM targets
        WHERE program_id = ?
        ORDER BY in_scope DESC, target_type ASC, target ASC
    """, (program_id,))
    targets = [dict(r) for r in cursor.fetchall()]
    program["targets"] = targets

    conn.close()
    return program

def search_targets(
    query: str,
    target_type: Optional[str] = None,
    in_scope_only: bool = True,
    limit: int = 100
) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()

    conditions = ["1=1"]
    params = []

    if query:
        conditions.append("t.target LIKE ?")
        params.append(f"%{query}%")

    if target_type and target_type.lower() != "all":
        conditions.append("t.target_type = ?")
        params.append(target_type.lower())

    if in_scope_only:
        conditions.append("t.in_scope = 1")

    where_clause = " AND ".join(conditions)

    sql = f"""
        SELECT t.id, t.target, t.target_type, t.in_scope, t.eligible_for_bounty,
               p.id as program_id, p.name as program_name, p.platform, p.url as program_url,
               p.offers_bounties
        FROM targets t
        JOIN programs p ON t.program_id = p.id
        WHERE {where_clause}
        ORDER BY t.target ASC
        LIMIT ?
    """
    cursor.execute(sql, params + [limit])
    results = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return results

def get_stats() -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM programs")
    total_programs = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM programs WHERE offers_bounties = 1")
    paid_bounties = cursor.fetchone()[0]

    vdp_count = total_programs - paid_bounties

    cursor.execute("SELECT COUNT(*) FROM targets WHERE in_scope = 1")
    total_in_scope_targets = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM targets WHERE in_scope = 1 AND target_type = 'wildcard'")
    wildcard_targets = cursor.fetchone()[0]

    cursor.execute("""
        SELECT platform, COUNT(*) as count,
               SUM(CASE WHEN offers_bounties = 1 THEN 1 ELSE 0 END) as paid_count,
               SUM(in_scope_count) as total_targets
        FROM programs
        GROUP BY platform
        ORDER BY count DESC
    """)
    platform_stats = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT industry, COUNT(*) as count,
               SUM(CASE WHEN offers_bounties = 1 THEN 1 ELSE 0 END) as paid_count,
               SUM(in_scope_count) as total_targets
        FROM programs
        WHERE industry IS NOT NULL AND industry != ''
        GROUP BY industry
        ORDER BY count DESC
    """)
    industry_stats = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT target_type, COUNT(*) as count
        FROM targets
        WHERE in_scope = 1
        GROUP BY target_type
        ORDER BY count DESC
    """)
    target_type_stats = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT started_at, completed_at, status, programs_found, duration_seconds
        FROM scrape_logs
        ORDER BY id DESC
        LIMIT 1
    """)
    last_log_row = cursor.fetchone()
    last_sync = dict(last_log_row) if last_log_row else None

    conn.close()
    return {
        "total_programs": total_programs,
        "paid_bounties": paid_bounties,
        "vdp_count": vdp_count,
        "total_in_scope_targets": total_in_scope_targets,
        "wildcard_targets": wildcard_targets,
        "platform_stats": platform_stats,
        "industry_stats": industry_stats,
        "target_type_stats": target_type_stats,
        "last_sync": last_sync
    }

def export_in_scope_targets(target_type: Optional[str] = None, platform: Optional[str] = None) -> List[str]:
    conn = get_connection()
    cursor = conn.cursor()

    conditions = ["t.in_scope = 1"]
    params = []

    if target_type and target_type.lower() != "all":
        conditions.append("t.target_type = ?")
        params.append(target_type.lower())

    if platform and platform.lower() != "all":
        conditions.append("p.platform = ?")
        params.append(platform.lower())

    where_clause = " AND ".join(conditions)

    sql = f"""
        SELECT DISTINCT t.target
        FROM targets t
        JOIN programs p ON t.program_id = p.id
        WHERE {where_clause}
        ORDER BY t.target ASC
    """
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return [r[0] for r in rows]

def log_scrape_start(platform: str) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()
    cursor.execute("""
        INSERT INTO scrape_logs (platform, status, started_at)
        VALUES (?, 'running', ?)
    """, (platform, now))
    log_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return log_id

def log_scrape_complete(log_id: int, status: str, programs_found: int, targets_found: int, duration: float, message: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()
    cursor.execute("""
        UPDATE scrape_logs
        SET status = ?, programs_found = ?, targets_found = ?,
            completed_at = ?, duration_seconds = ?, message = ?
        WHERE id = ?
    """, (status, programs_found, targets_found, now, duration, message, log_id))
    conn.commit()
    conn.close()

def get_recent_logs(limit: int = 10) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM scrape_logs
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]
