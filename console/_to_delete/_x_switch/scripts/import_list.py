#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: scripts/import_list.py
# Purpose: brings a client's own lead list (CSV) into the leads table, one lead per row.
#          Which column goes where: list_import in the client's config (no client details in here).
#          Run it again with a newer file: rows already in are updated (their list fields only: the
#          website, emails, handles and status you added in the app are never overwritten).
# Run:     python3 scripts/import_list.py --client r3ply
#          (reads the newest CSV in data/inbox/<client>/, or pass --file path/to/list.csv)
#          --dry-run shows what it would do and writes nothing.
#--------------------------------------------------------------#

# Imports libraries
import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from job_alerts.core.config import load_config                       # noqa: E402
from job_alerts.core.db import ROOT, get_client_id, get_conn          # noqa: E402
#--------------------------------------------------------------#

# Global variables
FIELDS = {"company_name", "company_x", "contact_name", "contact_x", "contact_title", "contact_telegram",
          "contact_discord", "contact_email", "contact_linkedin", "domain", "country", "notes"}
#--------------------------------------------------------------#

def _key(header: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (header or "").strip().lower()).strip("_")

def _handle(value: str) -> str:
    """'@0xMGB', 'x.com/0xMGB' or '0xMGB' -> '0xMGB'"""
    v = (value or "").strip().rstrip("/")
    v = v.rsplit("/", 1)[-1] if "/" in v else v
    return v.lstrip("@").strip()

def _column(row: dict, names) -> str:
    for name in [names] if isinstance(names, str) else names:
        value = row.get(_key(name))
        if value not in (None, ""):
            return value.strip()
    return ""

def _newest_csv(client: str) -> Path:
    files = sorted((ROOT / "data" / "inbox" / client).glob("*.csv"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise SystemExit(f"No CSV in data/inbox/{client}/: put the list there or pass --file")
    return files[-1]
#--------------------------------------------------------------#

def read(path: Path, spec: dict) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [{_key(k): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    if not rows:
        raise SystemExit(f"{path.name} has no rows")
    headers = set(rows[0])
    wanted = spec.get("columns") or {}
    missing = [f for f, names in wanted.items()
               if not any(_key(n) in headers for n in ([names] if isinstance(names, str) else names))]
    if missing:
        raise SystemExit(f"Columns not found for {missing}. The file has: {sorted(headers)}. "
                         "Fix list_import.columns in the client's config.")
    handles = set(spec.get("x_handles") or [])
    at_handles = set(spec.get("at_handles") or [])
    out = []
    for n, row in enumerate(rows, start=2):
        lead = {}
        for field, names in wanted.items():
            if field not in FIELDS:
                raise SystemExit(f"list_import.columns: '{field}' isn't a lead field ({sorted(FIELDS)})")
            value = _column(row, names)
            if field in handles and value:
                value = f"https://x.com/{_handle(value)}"
            elif field in at_handles and value:
                value = f"@{_handle(value)}"
            lead[field] = value or None
        if not lead.get("company_name"):
            print(f"  row {n}: no company, skipped")
            continue
        prio = spec.get("priority_from") or {}
        if prio:
            lead["priority"] = (prio.get("values") or {}).get(_column(row, prio["column"]).upper())
        meta = {_key(m): _column(row, m) for m in spec.get("meta") or [] if _column(row, m)}
        lead["lead_meta"] = json.dumps(meta, ensure_ascii=False) if meta else None
        try:
            lead["latest_signal"] = (spec.get("signal") or "From the client's list").format(
                **{k: row.get(k, "") for k in row})
        except (KeyError, IndexError):
            lead["latest_signal"] = spec.get("signal")
        key_parts = [_column(row, k) for k in (spec.get("key") or [wanted.get("company_name")])]
        lead["name_normalized"] = " ".join(_handle(p).lower() for p in key_parts if p)
        out.append(lead)
    return out
#--------------------------------------------------------------#

def save(client: str, leads: list[dict], source: str, dry_run: bool) -> None:
    conn = get_conn()
    now = datetime.now(timezone.utc).isoformat()
    conn.execute("INSERT INTO clients (name, config_path, created_at) VALUES (?, ?, ?) ON CONFLICT (name) DO NOTHING",
                 (client, f"config/clients/{client}/config.yaml", now))     # a new client: its row too
    client_id = get_client_id(conn, client)
    new = updated = 0
    for lead in leads:
        found = conn.execute("SELECT id FROM leads WHERE client_id = ? AND name_normalized = ?",
                             (client_id, lead["name_normalized"])).fetchone()
        if dry_run:
            new += not found
            updated += bool(found)
            continue
        if found:                                    # list fields only; what was added in the app stays
            keep = {k: v for k, v in lead.items() if k not in ("name_normalized",) and v is not None
                    and k not in ("domain", "contact_email", "contact_telegram", "contact_discord")}
            conn.execute(f"UPDATE leads SET {', '.join(f'{k} = ?' for k in keep)}, updated_at = ? WHERE id = ?",
                         (*keep.values(), now, found["id"]))
            updated += 1
            continue
        fields = {**lead, "client_id": client_id, "sources": source, "latest_signal_at": now, "status": "new",
                  "lead_type": "list", "contact_source": "manual" if lead.get("contact_name") else None,
                  "domain_status": "manual" if lead.get("domain") else None,
                  "domain_source": "list" if lead.get("domain") else None,
                  "created_at": now, "updated_at": now, "last_updated": now[:10]}
        conn.execute(f"INSERT INTO leads ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                     tuple(fields.values()))
        new += 1
    if not dry_run:
        conn.commit()
    conn.close()
    print(f"{client}: {new} new leads, {updated} updated{' (dry run: nothing written)' if dry_run else ''}")
#--------------------------------------------------------------#

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--client", required=True)
    parser.add_argument("--file", help="the CSV (default: newest in data/inbox/<client>/)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    spec = getattr(load_config(args.client), "list_import", None)
    if not spec:
        raise SystemExit(f"No list_import section in config/clients/{args.client}/config.yaml")
    path = Path(args.file) if args.file else _newest_csv(args.client)
    leads = read(path, spec)
    print(f"{path.name}: {len(leads)} rows")
    save(args.client, leads, f"list:{path.name}", args.dry_run)


if __name__ == "__main__":
    main()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
