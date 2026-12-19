#!/usr/bin/env python3
"""Writes the table of the sensitivity of the comparison of the areas to the threshold, as LaTeX."""
import argparse
from pathlib import Path

from method_families import percent
from survey_protocol import AREAS, CRITERIA, ROOT, THRESHOLD, approaches, read_csv


def score(row, drop=None):
    return sum(int(row[c]) for c in CRITERIA if c != drop)


SHARES = [("2 or more", lambda r: score(r) >= THRESHOLD - 1),
          ("3 or more", lambda r: score(r) >= THRESHOLD),
          ("4 or more", lambda r: score(r) >= THRESHOLD + 1),
          ("3 or more with Q3", lambda r: score(r) >= THRESHOLD and r["q3"] == "1"),
          ("3 or more with Q2", lambda r: score(r) >= THRESHOLD and r["q2"] == "1")]
MEANS = [("Mean score", None), ("Without Q1", "q1"), ("Without Q2", "q2"), ("Without Q5", "q5")]
COLUMNS = "P{4.9cm}" + "C{1.0cm}" * 3 + "C{1.3cm}" * 2 + "C{1.1cm}" * 4


def problems(rows):
    return [f"{r['doi']}: area {r['area']!r} is not one of the seven" for r in rows if r["area"] not in map(str, AREAS)]


def groups(rows):
    return {a: [r for r in rows if r["area"] == str(a)] for a in AREAS}


def mean(rows, drop=None):
    return sum(score(r, drop) for r in rows) / len(rows)


def ranked(rows):
    g = groups(rows)
    return sorted(AREAS, key=lambda a: -mean(g[a]))


def orders(rows):
    g = groups(rows)
    out = {}
    for name, rule in SHARES:
        value = {a: sum(map(rule, g[a])) / len(g[a]) for a in AREAS}
        out[name] = (sorted(AREAS, key=lambda a: -value[a]), value, {a: sum(map(rule, g[a])) for a in AREAS})
    for name, drop in MEANS[1:]:
        value = {a: mean(g[a], drop) for a in AREAS}
        out[name] = (sorted(AREAS, key=lambda a: -value[a]), value, None)
    return out


def contrasts(rows):
    rl = {id(r): "Reinforcement" in approaches(r["method"]) for r in rows}
    sets = {"RIS": [r for r in rows if r["ris"] == "1"], "no RIS": [r for r in rows if r["ris"] == "0"],
            "RL": [r for r in rows if rl[id(r)]], "no RL": [r for r in rows if not rl[id(r)]]}
    return {(k, t): percent(sum(score(r) >= t for r in v), len(v)) for k, v in sets.items()
            for t in (THRESHOLD - 1, THRESHOLD, THRESHOLD + 1)}


PARTS = ("federated model only", "radio design", "other part of the chain")


def seventh_area():
    return str(next(a for a in AREAS if AREAS[a][0] == "OTA-FL"))


def unclassified(rows, learned):
    area = {r["doi"] for r in rows if r["area"] == seventh_area()}
    return ([f"{d}: work of over-the-air computation without its part that learns" for d in sorted(area - set(learned))]
            + [f"{d}: not an included work of over-the-air computation" for d in sorted(set(learned) - area)]
            + [f"{d}: part that learns {p!r} is not one of {PARTS}" for d, p in sorted(learned.items()) if p not in PARTS])


def without_area(rows, learned):
    seventh = seventh_area()
    sets = {"without over-the-air computation": [r for r in rows if r["area"] != seventh],
            "with only its radio designs": [r for r in rows if r["area"] != seventh
                                            or learned[r["doi"]] == "radio design"]}

    def figures(works):
        rl = [r for r in works if "Reinforcement" in approaches(r["method"])]
        other = [r for r in works if "Reinforcement" not in approaches(r["method"])]
        return (f"{mean(works):.2f}", f"{mean([r for r in works if r['ris'] == '1']):.2f}",
                f"{mean([r for r in works if r['ris'] == '0']):.2f}",
                percent(sum(score(r) >= THRESHOLD for r in rl), len(rl)),
                percent(sum(score(r) >= THRESHOLD for r in other), len(other)))
    return {name: figures(works) for name, works in sets.items()}


def table(rows):
    g = groups(rows)

    def cells(works):
        shares = [percent(sum(map(rule, works)), len(works)) for _, rule in SHARES]
        means = [f"{mean(works, drop):.2f}" for _, drop in MEANS]
        return " & ".join(shares + means) + " \\\\"

    header = " & ".join(f"\\textbf{{{name}}}" for name, _ in SHARES + MEANS)
    lines = ["% Written by scripts/threshold_sensitivity.py from the readings; run the script instead of editing this "
             "file.",
             "\\begin{table*}[!t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
             "\\caption{Sensitivity of the comparison of the areas, which follow the order of their mean score. The "
             "first five columns give the percentage of the works of each area that meet at least two, three, or four "
             "criteria, or at least three including the baselines (Q3) or the tests in new conditions (Q2). The last "
             "four give the mean score with the five criteria and without the first, the second, or the fifth.}",
             "\\label{tab:sensitivity}", f"\\begin{{tabular}}{{{COLUMNS}}}", "\\toprule", "\\rowcolor{TableHeaderBand}",
             f"\\textbf{{Area}} & {header} \\\\", "\\midrule"]
    lines += [f"{AREAS[a][1]} & {cells(g[a])}" for a in ranked(rows)]
    lines += ["\\midrule", f"All areas & {cells(rows)}", "\\bottomrule", "\\end{tabular}", "\\end{table*}", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default=str(ROOT / "data" / "assistant" / "ft_results.csv"))
    parser.add_argument("--out", default=str(ROOT / "figures" / "tab_sensitivity.tex"))
    parser.add_argument("--learned", default=str(ROOT / "data" / "ota_learned_part.csv"))
    args = parser.parse_args(argv)
    rows = [r for r in read_csv(args.results) if r["decision"] == "include"]
    learned = {r["doi"]: r["learned_part"] for r in read_csv(args.learned)}
    bad = problems(rows) + unclassified(rows, learned)
    if bad:
        for m in bad:
            print("ERROR", m)
        raise SystemExit(f"{len(bad)} problems in the readings; nothing written")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(table(rows), encoding="utf-8")
    base = ranked(rows)
    print("order by mean score:", " > ".join(AREAS[a][0] for a in base))
    for name, (order, value, count) in orders(rows).items():
        moves = {AREAS[a][0]: order.index(a) - base.index(a) for a in AREAS if order.index(a) != base.index(a)}
        shown = ", ".join(f"{AREAS[a][0]} {100 * value[a]:.2f}%" + (f" ({count[a]})" if count else "")
                          if count is not None else f"{AREAS[a][0]} {value[a]:.4f}" for a in order)
        print(f"{name}: {shown} | places moved {moves or 'none'}")
    c = contrasts(rows)
    print("reach 2, 3, and 4 criteria:", ", ".join(
        f"{k} {c[(k, THRESHOLD - 1)]}/{c[(k, THRESHOLD)]}/{c[(k, THRESHOLD + 1)]}%" for k in ("RIS", "no RIS", "RL", "no RL")))
    for name, (m, ris, no_ris, rl, no_rl) in without_area(rows, learned).items():
        print(f"{name}: mean score {m}, RIS {ris} against {no_ris}, reinforcement learning reaching the "
              f"threshold {rl}% against {no_rl}%")
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
