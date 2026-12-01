#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# Imports libraries
import time
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel
from job_alerts.core.config import load_config
from job_alerts.core.db import get_conn, get_client_id
from job_alerts.core.llm import call_llm
from job_alerts.sources import xray_search
from job_alerts.sources.xray_search import normalize_linkedin_url
import random
#--------------------------------------------------------------#

# Global variables and classes
COMPANY_TITLES = 2      # how many target titles to search for at each job alerts company
BATCH_SIZE = 10         # search results sent to the LLM per call
PARSE_MAX_TOKENS = 4000 # output limit for one parsing call

class Person(BaseModel):
    url: str
    full_name: str | None = None
    title: str | None = None
    company: str | None = None
    location: str | None = None
    is_match: bool
    reason: str

class ParsedResults(BaseModel):
    people: list[Person]
#--------------------------------------------------------------#

# Prompt for AI call
PARSE_PROMPT = """
                You read LinkedIn profile search results for {display_name}.
                {display_name} wants to connect with people in these roles: {titles}.
                About {display_name}: {positioning}
                {company_context}

                For each result, extract the person's name, current title, company and location from the
                result title and snippet. Use only what the text says. If something isn't stated, use null.
                Never add people who are not in the results.

                is_match: true only if the person's CURRENT title matches one of the target roles or a close
                equivalent (including local-language titles), and they don't work for a staffing or recruitment agency.
                Seniority: {seniority}
                If the snippet doesn't show the person's current title, is_match must be false.
                If these results are for a specific company, is_match must also be false when the
                snippet shows the person works at a different company.
                reason: one short sentence on why this person is worth connecting with, in English.
                Keep each url exactly as given.

                Return ONLY the people where is_match is true. Leave everyone else out.
                If nobody matches, return an empty list.

                Results: {results}
"""
#--------------------------------------------------------------#

def _now() -> datetime:
    return datetime.now(timezone.utc)
#--------------------------------------------------------------#

# The regions to search, each with its own titles (people_finder.regions), or one region from the
# old flat people_finder.titles + locations
def _regions(pf) -> list[dict]:
    regions = pf.get("regions") or {}
    if regions:
        return [{"name": name, "countries": [c.upper() for c in r.get("countries", [])],
                 "locations": r.get("locations", []), "titles": r.get("titles", []),
                 "industries": r.get("industries")} for name, r in regions.items()]
    return [{"name": "all", "countries": [], "locations": pf.get("locations", []), "titles": pf.get("titles", [])}]

def _all_titles(pf) -> list[str]:
    return list(dict.fromkeys(t for r in _regions(pf) for t in r["titles"]))

# Searches to run: (query, priority, company or None, the titles that count as a match)
def _build_queries(cfg, conn, client_id) -> list[tuple[str, int, str | None, list[str]]]:
    pf = cfg.people_finder
    regions = _regions(pf)
    all_titles = _all_titles(pf)
    company_queries = []
    region_queries = []
    # 0. Every target title at the watchlist companies, hiring or not (never cut by the caps below)
    watchlist_queries = []
    for company in (getattr(getattr(cfg, "listening", None), "watchlist", None) or []):
        for title in all_titles:
            watchlist_queries.append((f'{title} at {company}', 1, company, all_titles))
    #--------------------------------------------------------------#

    # 1. Target titles at companies from recent job alerts (only the employer types we care about most),
    #    using the titles of the company's region
    if pf.get("from_job_alerts", True):
        since = (_now() - timedelta(days=14)).isoformat()
        employer_types = pf.get("company_employer_types", ["manufacturer_supplier"])
        placeholders = ", ".join("?" for _ in employer_types)
        companies = conn.execute(
            "SELECT DISTINCT company_name, country FROM job_postings WHERE client_id = ? "
            f"AND is_relevant = 1 AND employer_type IN ({placeholders}) AND created_at >= ? "
            "AND company_name IS NOT NULL",
            (client_id, *employer_types, since),
        ).fetchall()
        for row in companies:
            country = (row["country"] or "").upper()
            region = next((r for r in regions if not r["countries"] or country in r["countries"]), None)
            if not region:
                continue                                # a market this client doesn't search for people in
            for title in region["titles"][:COMPANY_TITLES]:
                company_queries.append((f'{title} at {row["company_name"]}', 1, row["company_name"], region["titles"]))
    #--------------------------------------------------------------#

    # 2. Each region's titles × its locations × industries: broader reach, still on target
    for region in regions:
        industries = region.get("industries") or pf.get("industries") or [""]   # a region's own words first
        for title in region["titles"]:
            for location in region["locations"]:
                for industry in industries:
                    region_queries.append((f'{title} {location} {industry}'.strip(), 2, None, region["titles"]))
    #--------------------------------------------------------------#

    # Skip searches that ran recently, so each week brings new people
    cutoff = (_now() - timedelta(days=pf.get("search_cooldown_days", 30))).isoformat()
    recent = {r["query"] for r in conn.execute(
        "SELECT query FROM people_searches WHERE client_id = ? AND run_at >= ?",
        (client_id, cutoff),
    )}
    watchlist_queries = [q for q in watchlist_queries if q[0] not in recent]
    company_queries = [q for q in company_queries if q[0] not in recent]
    region_queries = [q for q in region_queries if q[0] not in recent]
    #--------------------------------------------------------------#

    # Company searches first (capped), then fill the rest of the run with region searches
    random.shuffle(region_queries)
    company_queries = company_queries[: pf.get("max_company_searches", 10)]
    others = (company_queries + region_queries)[: pf.get("max_searches_per_run", 30)]
    return watchlist_queries + others

# Titles below the level the client wants (people_finder.exclude_title_words), e.g. "Supply Chain Analyst"
def _too_junior(title: str | None, words: list[str]) -> bool:
    low = (title or "").lower()
    return any(w.lower() in low for w in words)
#--------------------------------------------------------------#

def find_people(client: str) -> None:
    cfg = load_config(client)
    pf = cfg.people_finder
    conn = get_conn()
    client_id = get_client_id(conn, client)

    queries = _build_queries(cfg, conn, client_id)
    print(f"[{client}] running {len(queries)} searches")

    new = 0
    seniority = " ".join((pf.get("seniority_rule") or "Any seniority.").split())
    junior_words = pf.get("exclude_title_words") or []
    for i, (query, priority, company, titles) in enumerate(queries, start=1):
        try:
            results = xray_search.search(query)
        except Exception as e:
            print(f"  {i}/{len(queries)}  search failed: {query} ({e})")
            continue

        conn.execute(
            "INSERT INTO people_searches (client_id, query, results, run_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (client_id, query) DO UPDATE SET results = excluded.results, run_at = excluded.run_at",
            (client_id, query, len(results), _now().isoformat()),
        )
        conn.commit()

        # Only send people we haven't seen to the LLM, to save cost
        known = {r["linkedin_url"] for r in conn.execute(
            "SELECT linkedin_url FROM people WHERE client_id = ?", (client_id,))}
        fresh = [r for r in results if r["url"] not in known]
        if not fresh:
            print(f"  {i}/{len(queries)}  {len(results)} profiles, none new: {query}")
            continue

        company_context = (
            f"These results are for people at {company}, which recently posted a relevant job."
            if company else ""
        )
        fresh_urls = {r["url"] for r in fresh}
        matched = 0
        failed_batches = 0
        #--------------------------------------------------------------#

        # Send the fresh results to the LLM in small batches, so answers never get cut off
        for start in range(0, len(fresh), BATCH_SIZE):
            batch = fresh[start:start + BATCH_SIZE]
            prompt = PARSE_PROMPT.format(
                display_name=cfg.display_name,
                titles=", ".join(titles),
                seniority=seniority,
                positioning=cfg.positioning.strip(),
                company_context=company_context,
                results="\n".join(
                    f"- url: {r['url']}\n  title: {r['title']}\n  snippet: {r['snippet']}" for r in batch
                ),
            )
            try:
                parsed = call_llm("parse_people", prompt, ParsedResults, client_id,
                                  max_tokens=PARSE_MAX_TOKENS)
            except RuntimeError as e:
                failed_batches += 1
                print(f"  {i}/{len(queries)}  parse failed for one batch: {query} ({e})")
                continue

            for p in parsed.people:
                url = normalize_linkedin_url(p.url)
                if not p.is_match or url not in fresh_urls:   # ignore anything not in the actual results
                    continue
                if _too_junior(p.title, junior_words):        # below the level the client wants
                    continue
                matched += 1
                cur = conn.execute(
                    """INSERT INTO people (client_id, full_name, title, company_name, location,
                       linkedin_url, source, query, reason, priority, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT (client_id, linkedin_url) DO NOTHING""",
                    (client_id, p.full_name, p.title, p.company or company, p.location, url,
                     "job_alerts_company" if company else "title_search",
                     query, p.reason, priority, _now().isoformat()),
                )
                new += cur.rowcount
            conn.commit()
        #--------------------------------------------------------------#

        print(f"  {i}/{len(queries)}  {len(fresh)} new profiles, {matched} matched, "
              f"{new} added so far: {query}")
        time.sleep(1)

    conn.close()
    print(f"[{client}] added {new} new people")
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#