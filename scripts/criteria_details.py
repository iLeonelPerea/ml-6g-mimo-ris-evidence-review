#!/usr/bin/env python3
"""Prints the kinds of test in new conditions and of complexity report, and the evidence of three families of methods."""
import argparse

from method_families import percent
from survey_protocol import APPROACHES, AREAS, ROOT, THRESHOLD, approaches, read_csv
from threshold_sensitivity import mean, problems, score

KINDS = ("as trained", "adapted", "both")
REPORTS = ("order", "operations", "parameters_or_memory", "measured_runtime", "runtime_below_one_second", "training_cost",
           "set_against_deadline")
ROLES = ("prior of the channel", "conditional estimator", "synthetic training data", "generator of the design",
         "compression or representation", "other")
SIZES = ("system size", "other condition")


def family(rows, name):
    return [r for r in rows if name in approaches(r["method"])]


def unclassified(rows, q2, q4, classes):
    out = []
    expected = {"data/q2_tests.csv": ({r["doi"] for r in rows if r["q2"] == "1"}, q2, KINDS),
                "data/q4_reports.csv": ({r["doi"] for r in rows if r["q4"] == "1"}, q4, None),
                "graph networks of data/family_classes.csv": ({r["doi"] for r in family(rows, "Graph") if r["q2"] == "1"},
                                                              classes["graph"], SIZES),
                "generative models of data/family_classes.csv": ({r["doi"] for r in family(rows, "Generative")},
                                                                 classes["generative"], ROLES)}
    for name, (need, got, allowed) in expected.items():
        out += [f"{d}: missing from {name}" for d in sorted(need - set(got))]
        out += [f"{d}: in {name} but not a work that it classifies" for d in sorted(set(got) - need)]
        if allowed:
            out += [f"{d}: class {c!r} of {name} is not one of {allowed}" for d, c in sorted(got.items()) if c not in allowed]
        else:
            out += [f"{d}: {name} needs 0 or 1 in each of {REPORTS}" for d, c in sorted(got.items())
                    if any(c.get(k) not in ("0", "1") for k in REPORTS)]
    return out


def figures(rows, q2, budget, q4, classes):
    best = [r for r in rows if score(r) >= THRESHOLD]
    kinds = {k: sum(v == k for v in q2.values()) for k in KINDS}
    adapted = [d for d, k in q2.items() if k != "as trained"]
    reports = {k: sum(v[k] == "1" for v in q4.values()) for k in REPORTS}
    only_order = sum(v["order"] == "1" and all(v[k] == "0" for k in REPORTS if k != "order") for v in q4.values())
    best_below = sum(q4[r["doi"]]["runtime_below_one_second"] == "1" for r in best if r["doi"] in q4)
    area = {AREAS[a][0]: [r for r in rows if r["area"] == str(a)] for a in AREAS}

    def share(works, test):
        return percent(sum(map(test, works)), len(works)) if works else ""

    fam = {}
    for name in ("Unfolded", "Graph", "Generative"):
        works, others = family(rows, name), [r for r in rows if name not in approaches(r["method"])]
        fam[name] = {
            "works": len(works), "best": share(works, lambda r: score(r) >= THRESHOLD),
            "q1": (share(works, lambda r: r["q1"] == "1"), share(others, lambda r: r["q1"] == "1")),
            "q2": (sum(r["q2"] == "1" for r in works), share(works, lambda r: r["q2"] == "1"),
                   share(others, lambda r: r["q2"] == "1")),
            "q4": (share(works, lambda r: r["q4"] == "1"), share(others, lambda r: r["q4"] == "1")),
            "by area": {n: {"works": sum(name in approaches(r["method"]) for r in g),
                            "mean": (mean([r for r in g if name in approaches(r["method"])]) if any(name in approaches(r["method"]) for r in g) else None,
                                     mean([r for r in g if name not in approaches(r["method"])])),
                            "q2": (share([r for r in g if name in approaches(r["method"])], lambda r: r["q2"] == "1"),
                                   share([r for r in g if name not in approaches(r["method"])], lambda r: r["q2"] == "1"))}
                        for n, g in area.items()}}
    graph_size = [d for d, c in classes["graph"].items() if c == "system size"]
    by = {r["doi"]: r for r in rows}
    roles = {}
    for role in ROLES:
        works = [by[d] for d, c in classes["generative"].items() if c == role]
        roles[role] = (len(works), sum(score(r) >= THRESHOLD for r in works), sum(r["q1"] == "1" for r in works))
    cost = {}
    for n, g in area.items():
        b = [r["doi"] for r in g if score(r) >= THRESHOLD]
        rep = [d for d in b if d in q4]
        cost[n] = (len(b), sum(q4[d]["measured_runtime"] == "1" for d in rep),
                   sum(q4[d]["operations"] == "1" or q4[d]["parameters_or_memory"] == "1" for d in rep),
                   sum(q4[d]["order"] == "1" and all(q4[d][k] == "0" for k in ("operations", "parameters_or_memory",
                                                                                "measured_runtime")) for d in rep))
    return {"tests": len(q2), "kinds": kinds, "adapted": len(adapted), "budget stated": sum(budget[d] == "yes" for d in adapted),
            "reports": len(q4), "kinds of report": reports, "only an order": only_order,
            "best-supported below one second": best_below, "families": fam,
            "graph size tests": len(graph_size), "graph size tests as trained": sum(q2[d] == "as trained" for d in graph_size),
            "graph tests": len(classes["graph"]), "generative roles": roles, "cost by area": cost,
            "tests by family": {n: (sum(r["q2"] == "1" for r in family(rows, n)), len(family(rows, n))) for n in APPROACHES
                                if family(rows, n)}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default=str(ROOT / "data" / "assistant" / "ft_results.csv"))
    parser.add_argument("--q2", default=str(ROOT / "data" / "q2_tests.csv"))
    parser.add_argument("--q4", default=str(ROOT / "data" / "q4_reports.csv"))
    parser.add_argument("--classes", default=str(ROOT / "data" / "family_classes.csv"))
    args = parser.parse_args(argv)
    rows = [r for r in read_csv(args.results) if r["decision"] == "include"]
    tests = read_csv(args.q2)
    q2, budget = {r["doi"]: r["kind"] for r in tests}, {r["doi"]: r["budget_stated"] for r in tests}
    q4 = {r["doi"]: r for r in read_csv(args.q4)}
    classes = {"graph": {}, "generative": {}}
    for r in read_csv(args.classes):
        classes.setdefault(r["family"], {})[r["doi"]] = r["class"]
    bad = problems(rows) + unclassified(rows, q2, q4, classes)
    if bad:
        for m in bad:
            print("ERROR", m)
        raise SystemExit(f"{len(bad)} problems in the classifications; nothing printed")
    f = figures(rows, q2, budget, q4, classes)
    print(f"tests in new conditions: {f['tests']}, {f['kinds']}; {f['budget stated']} of the {f['adapted']} adaptations "
          "state their budget")
    print(f"complexity reports: {f['reports']}, {f['kinds of report']}; only an order: {f['only an order']}; "
          f"best-supported works with a runtime below one second: {f['best-supported below one second']}")
    for name, v in f["families"].items():
        print(f"{name}: {v['works']} works, {v['best']}% best-supported, Q1 {v['q1'][0]}/{v['q1'][1]}%, "
              f"Q2 {v['q2'][0]} works, {v['q2'][1]}/{v['q2'][2]}%, Q4 {v['q4'][0]}/{v['q4'][1]}%")
        for n, a in v["by area"].items():
            if a["works"]:
                print(f"   {n}: {a['works']} works, mean {a['mean'][0]:.2f} against {a['mean'][1]:.2f}, "
                      f"Q2 {a['q2'][0]}% against {a['q2'][1]}%")
    print(f"graph networks: {f['graph size tests']} of {f['graph tests']} tests change the size of the system, "
          f"{f['graph size tests as trained']} of them with the model as trained")
    print("generative roles (works, best-supported, standard or measured channel):", f["generative roles"])
    print("tests in new conditions by family:", ", ".join(f"{n} {a}/{b}" for n, (a, b) in f["tests by family"].items()))
    print("cost of the best-supported works by area (works, measured runtime, operations or parameters, only an order):",
          f["cost by area"])


if __name__ == "__main__":
    main()
