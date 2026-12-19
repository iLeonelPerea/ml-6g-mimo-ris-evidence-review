#!/usr/bin/env python3
"""Measures the coverage of the search against the reference set of IEEE Xplore."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from search_drift import BATCH, GONE_SELECT, PER_PAGE, budget, failed_filter, get, key, lookup, place, short
from survey_protocol import ROOT, SEARCH, norm_doi

YEARS = ("2024", "2025", "2026")


def latest(pattern):
    found = sorted((ROOT / "data" / "search").glob(pattern))
    if not found:
        raise SystemExit(f"no data/search/{pattern}")
    return found[-1]


def share(part, whole):
    return {"n": part, "of": whole, "percent": round(100 * part / whole, 1) if whole else None}


def with_abstract(ids):
    found = set()
    for i in range(0, len(ids), BATCH):
        found |= {short(w["id"]) for w in get({"filter": "openalex:" + "|".join(ids[i:i + BATCH]) + ",has_abstract:true",
                                                "select": "id", "per-page": PER_PAGE})["results"]}
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    folder, drift = latest("xplore_*"), latest("drift_*")
    if (folder / "coverage.json").exists():
        raise SystemExit(f"{(folder / 'coverage.json').relative_to(ROOT)} already exists; it is never overwritten")
    ref = list(csv.DictReader(open(folder / "records.csv", encoding="utf-8")))
    export = json.loads((ROOT / "data" / "search" / "log_summary.json").read_text())["export"]
    with open(ROOT / export / "records.jsonl", encoding="utf-8") as f:
        then = {key(w): w for w in map(json.loads, f)}
    with open(drift / "records.jsonl", encoding="utf-8") as f:
        now = {key(w): w for w in map(json.loads, f)}
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    dois = [norm_doi(r["doi"]) for r in ref]
    if len(set(dois)) != len(dois) or not all(dois):
        raise SystemExit("the reference set has an empty or repeated DOI")

    missing = [d for d in dois if d not in now]
    urls = ["https://doi.org/" + d for d in missing]
    held = {norm_doi(w["doi"]): w for w in lookup("doi", urls, GONE_SELECT)} if missing else {}
    ids = [short(w["id"]) for w in held.values()]
    abstracts = with_abstract(ids)
    found = {short(w["id"]) for w in lookup("openalex", ids, "id", query=SEARCH)} if ids else set()
    xyear = {norm_doi(r["doi"]): r["xplore_year"] for r in ref}
    rows = []
    for d in missing:
        w = held.get(d)
        row = {"doi": d, "xplore_year": xyear[d]}
        if w is None:
            row["reason"] = "not in OpenAlex"
        else:
            p = place(w)
            fails = failed_filter(p)
            row.update(openalex=p, abstract=short(w["id"]) in abstracts, query_finds_it=short(w["id"]) in found)
            row["reason"] = ("outside the filter: " + ", ".join(fails) if fails else
                             "no abstract in OpenAlex" if not row["abstract"] else
                             "the query does not find it" if not row["query_finds_it"] else
                             "found by the query and the filter")
        rows.append(row)

    def oa_year(d):
        return str(now[d]["publication_year"]) if d in now else None

    in_window = [d for d in dois if d in now] + [r["doi"] for r in rows if r["reason"] != "not in OpenAlex"
                                                 and not r["reason"].startswith("outside the filter")]
    coverage = {
        "database": "IEEE Xplore and OpenAlex", "started_utc": started,
        "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "reference": str(folder.relative_to(ROOT)), "export": export, "today": str(drift.relative_to(ROOT)),
        "reference_count": len(dois),
        "by_xplore_year": {y: {"reference": sum(xyear[d] == y for d in dois),
                               "in_export": sum(xyear[d] == y and d in then for d in dois),
                               "in_search_today": sum(xyear[d] == y and d in now for d in dois)} for y in YEARS},
        "in_export": share(sum(d in then for d in dois), len(dois)),
        "in_search_today": share(sum(d in now for d in dois), len(dois)),
        "returned_today_by_openalex_year": {y: share(sum(oa_year(d) == y and d in then for d in dois),
                                                     sum(oa_year(d) == y for d in dois)) for y in YEARS},
        "missing_today": len(rows),
        "missing_reasons": dict(Counter(r["reason"] for r in rows)),
        "missing_reasons_by_xplore_year": {y: dict(Counter(r["reason"] for r in rows if r["xplore_year"] == y))
                                           for y in YEARS},
        "inside_the_window": share(sum(d in now for d in dois), len(in_window)),
        "credits_used": budget["used"], "python": sys.version.split()[0],
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with open(folder / "missing.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    with open(folder / "coverage.json", "w") as f:
        json.dump(coverage, f, indent=1)
    print(f"reference {len(dois):,}: in the export {coverage['in_export']}, in the search today "
          f"{coverage['in_search_today']}")
    print("by year of Xplore:", json.dumps(coverage["by_xplore_year"]))
    print("returned today, held by the export, by year of OpenAlex:",
          json.dumps(coverage["returned_today_by_openalex_year"]))
    print("missing today:", coverage["missing_reasons"])
    print("by year of Xplore:", json.dumps(coverage["missing_reasons_by_xplore_year"]))
    print("inside the window of the search:", coverage["inside_the_window"])
    print(f"written to {folder.relative_to(ROOT)}; credits used {budget['used']}, left today {budget['remaining']}")


if __name__ == "__main__":
    main()
