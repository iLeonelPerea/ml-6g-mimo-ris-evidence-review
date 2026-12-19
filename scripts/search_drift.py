#!/usr/bin/env python3
"""Compares the search run again today with the export that the review screened, record by record."""
import argparse
import datetime as dt
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from survey_protocol import FILTER, FROM_DATE, JOURNALS, ROOT, SEARCH, abstract_text, norm_doi, read_csv

API = "https://api.openalex.org/works"
SELECT = "id,doi,title,publication_date,publication_year,type,language,created_date,updated_date"
GONE_SELECT = SELECT + ",primary_location,abstract_inverted_index"
PER_PAGE = 100
BATCH = 50
PAUSE = 1.1
budget = {"used": 0, "remaining": "?"}


def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        time.sleep(PAUSE)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "survey-search/1.0"}),
                                        timeout=180) as r:
                data = json.load(r)
                budget["used"] += int(r.headers.get("X-RateLimit-Credits-Used") or 0)
                budget["remaining"] = r.headers.get("X-RateLimit-Remaining", "?")
                return data
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After") or 0)
            if e.code == 429 and (e.headers.get("X-RateLimit-Remaining") == "0" or wait > 60):
                raise SystemExit(f"OpenAlex: the daily budget is used up; it resets at midnight UTC ({wait} s)")
            if e.code == 429 or e.code >= 500:
                time.sleep(max(wait, 2 ** attempt))
                continue
            raise SystemExit(f"OpenAlex HTTP {e.code}: {e.read().decode(errors='replace')[:500]}")
    raise SystemExit("OpenAlex: no answer after 6 attempts")


def search_today():
    works, n, page = [], None, 1
    while True:
        d = get({"search.title_and_abstract": SEARCH, "filter": FILTER, "select": SELECT, "sort": "doi",
                 "per-page": PER_PAGE, "page": page})
        if n is None:
            n = d["meta"]["count"]
            if n > 10_000:
                raise SystemExit(f"{n:,} records: paging by page number stops at 10,000")
        works += d["results"]
        if not d["results"] or len(works) >= n:
            return n, works
        page += 1


def short(openalex_id):
    return (openalex_id or "").rsplit("/", 1)[-1]


def key(w):
    return norm_doi(w.get("doi")) or "id:" + short(w.get("id"))


def lookup(field, values, select, query=None):
    found = []
    for i in range(0, len(values), BATCH):
        params = {"filter": f"{field}:" + "|".join(values[i:i + BATCH]), "select": select, "per-page": PER_PAGE}
        if query:
            params["search.title_and_abstract"] = query
        found += get(params)["results"]
    return found


def place(w):
    src = (w.get("primary_location") or {}).get("source") or {}
    return {"date": w.get("publication_date") or "", "year": w.get("publication_year"), "type": w.get("type") or "",
            "language": w.get("language") or "", "source": short(src.get("id"))}


def failed_filter(p):
    return [name for name, ok in (("date", p["date"] >= FROM_DATE), ("type", p["type"] == "article"),
                                  ("language", p["language"] == "en"), ("source", p["source"] in JOURNALS))
            if not ok]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    today = dt.date.today().isoformat()
    out = ROOT / "data" / "search" / f"drift_{today}"
    if out.exists():
        raise SystemExit(f"{out.relative_to(ROOT)} already exists; a comparison is never overwritten")
    export = json.loads((ROOT / "data" / "search" / "log_summary.json").read_text())["export"]
    exported = json.loads((ROOT / export / "manifest.json").read_text())
    with open(ROOT / export / "records.jsonl", encoding="utf-8") as f:
        then = {key(w): w for w in map(json.loads, f)}
    included = {norm_doi(r["doi"]) for r in read_csv(ROOT / "data" / "assistant" / "ft_results.csv")
                if r["decision"] == "include"}
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    n, works = search_today()
    now = {}
    for w in works:
        now.setdefault(key(w), w)
    new = [d for d in now if d not in then]
    gone = sorted(d for d in then if d not in now)
    common = [d for d in now if d in then]
    export_day = exported["started_utc"][:10]

    ids = [short(then[d]["id"]) for d in gone]
    today_by_id = {short(w["id"]): w for w in lookup("openalex", ids, GONE_SELECT)}
    missing = [d for d in gone if short(then[d]["id"]) not in today_by_id]
    by_doi = [d for d in missing if not d.startswith("id:")]
    today_by_doi = {key(w): w for w in lookup("doi", ["https://doi.org/" + d for d in by_doi],
                                                GONE_SELECT)} if by_doi else {}
    current = {d: today_by_id.get(short(then[d]["id"])) or today_by_doi.get(d) for d in gone}
    found_ids = [short(w["id"]) for w in current.values() if w]
    matched = {short(w["id"]) for w in lookup("openalex", found_ids, "id", query=SEARCH)} if found_ids else set()
    left = []
    for d in gone:
        w, p_then = current[d], place(then[d])
        row = {"doi": d, "openalex_id": short(then[d]["id"]), "included": d in included, "then": p_then}
        if w is None:
            row.update(now=None, reason="not found")
        else:
            p_now = place(w)
            fails = failed_filter(p_now)
            row.update(now=p_now, openalex_id_now=short(w["id"]), query_finds_it=short(w["id"]) in matched,
                       title_changed=" ".join((w.get("title") or "").split()) != " ".join((then[d].get("title") or "").split()),
                       abstract_then=bool(abstract_text(then[d].get("abstract_inverted_index"))),
                       abstract_now=bool(abstract_text(w.get("abstract_inverted_index"))),
                       created_date=(w.get("created_date") or "")[:10], updated_date=(w.get("updated_date") or "")[:10])
            row["reason"] = ("filter: " + ", ".join(fails)) if fails else (
                "query" if not row["query_finds_it"] else "returned by the query and the filter separately")
        left.append(row)

    def year(w):
        return str(w.get("publication_year") or "")

    years = sorted({year(w) for w in then.values()} | {year(w) for w in now.values()})
    drift = {"database": "OpenAlex", "endpoint": API, "started_utc": started,
             "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "query": SEARCH, "filter": FILTER, "select": SELECT, "per_page": PER_PAGE,
             "paging": "page number, sort=doi", "export": export, "export_started_utc": exported["started_utc"],
             "export_count": len(then), "count": n, "saved": len(works), "unique": len(now),
             "without_doi": sum(k.startswith("id:") for k in now),
             "common": len(common), "new": len(new), "gone": len(gone),
             "by_year": {y: {"export": sum(year(w) == y for w in then.values()),
                             "today": sum(year(w) == y for w in now.values()),
                             "new": sum(year(now[d]) == y for d in new),
                             "gone": sum(year(then[d]) == y for d in gone)} for y in years},
             "new_created": {"before_export_day": sum((now[d].get("created_date") or "")[:10] < export_day for d in new),
                             "on_export_day": sum((now[d].get("created_date") or "")[:10] == export_day for d in new),
                             "after_export_day": sum((now[d].get("created_date") or "")[:10] > export_day for d in new)},
             "new_dated_1_january": {y: sum(year(now[d]) == y and (now[d].get("publication_date") or "").endswith("-01-01")
                                            for d in new) for y in years},
             "common_year_changed": dict(Counter(f"{year(then[d])} to {year(now[d])}" for d in common
                                                 if year(then[d]) != year(now[d]))),
             "gone_included": sum(r["included"] for r in left),
             "gone_reasons": dict(Counter(r["reason"] for r in left)),
             "gone_included_reasons": dict(Counter(r["reason"] for r in left if r["included"])),
             "credits_used": budget["used"], "python": sys.version.split()[0],
             "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    out.mkdir(parents=True)
    with open(out / "records.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(w, ensure_ascii=False) + "\n" for w in works)
    with open(out / "gone.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in left)
    with open(out / "drift.json", "w") as f:
        json.dump(drift, f, indent=1)
    print(f"OpenAlex, {today}: {n:,} records today ({len(now):,} unique) against {len(then):,} in {export}; "
          f"common {len(common):,}, new {len(new):,}, gone {len(gone):,} ({drift['gone_included']} included)")
    print("by year:", json.dumps(drift["by_year"]))
    print("new, created in OpenAlex:", drift["new_created"], "| dated 1 January:", drift["new_dated_1_january"])
    print("common records whose year changed:", drift["common_year_changed"])
    print("why the records left:", drift["gone_reasons"], "| included:", drift["gone_included_reasons"])
    print(f"written to {out.relative_to(ROOT)}; credits used {budget['used']}, left today {budget['remaining']}")
    if len(works) != n:
        print("WARNING, the count and the records saved do not match; run the comparison again on another day")
        sys.exit(1)


if __name__ == "__main__":
    main()
