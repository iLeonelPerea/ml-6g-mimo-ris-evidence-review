#!/usr/bin/env python3
"""Writes the table of the families of learned methods in each area, as LaTeX."""
import argparse
import re
from pathlib import Path

from survey_protocol import (APPROACHES, ARCHITECTURES, AREAS, ROOT, SCHEMES, THRESHOLD, approaches, read_csv,
                             without_negations)

SECTIONS = {1: "sec:det", 2: "sec:csi", 3: "sec:bf", 4: "sec:otfs", 5: "sec:isac", 6: "sec:ntn", 7: "sec:otafl"}
COLUMNS = "P{2.15cm}" + "C{0.56cm}" * len(AREAS) + "C{0.74cm}"
ALGORITHMS = {"DDPG": r"ddpg", "PPO": r"\b(ma)?ppo\b", "SAC": r"\b(ma)?sac\b|soft actor", "TD3": r"\b(ma)?td3\b",
              "value-based": r"\bdqn|\bddqn|\bd3qn|q-network|deep q|double q|dueling|qmix|qtran",
              "actor-critic": (r"ddpg|\btd3\b|\bppo\b|mappo|\bsac\b|soft actor|actor-critic|actor critic|\ba2c\b|\ba3c\b|"
                               r"maddpg")}
LORA = r"\blora\b"


def percent(count, total):
    value = (200 * count + total) // (2 * total)
    return "$<$1" if count and not value else str(value)


def problems(rows):
    return [f"{r['doi']}: area {r['area']!r} is not one of the seven" for r in rows if r["area"] not in map(str, AREAS)]


def counts(rows):
    named = [(r["area"], approaches(r["method"])) for r in rows]
    table = {f: {a: sum(f in fams for area, fams in named if area == str(a)) for a in AREAS} for f in APPROACHES}
    for f in table:
        table[f]["all"] = sum(table[f][a] for a in AREAS)
    return table


def table(rows):
    n = {a: sum(r["area"] == str(a) for r in rows) for a in AREAS}
    n["all"] = len(rows)
    c = counts(rows)
    cols = list(AREAS) + ["all"]

    def line(label, family):
        return label + " & " + " & ".join(percent(c[family][a], n[a]) for a in cols) + " \\\\"

    lines = ["% Written by scripts/method_families.py from the readings; run the script instead of editing this file.",
             "\\begin{table}[!t]", "\\centering", "\\footnotesize\\setlength{\\tabcolsep}{2.5pt}",
             "\\caption{Percentage of the included works of each area, given by its section, whose charted method "
             "names each family of learned methods. A work counts in every family that its method names.}",
             "\\label{tab:methods}", f"\\begin{{tabular}}{{{COLUMNS}}}", "\\toprule", "\\rowcolor{TableHeaderBand}",
             "\\textbf{Family} & " + " & ".join(f"\\textbf{{\\ref{{{SECTIONS[a]}}}}}" for a in AREAS) + " & \\textbf{All} \\\\",
             "\\rowcolor{TableHeaderBand}",
             "Works & " + " & ".join(f"{n[a]:,}" for a in cols) + " \\\\", "\\midrule",
             f"\\multicolumn{{{len(cols) + 1}}}{{l}}{{\\textit{{Architecture}}}} \\\\"]
    lines += [line(f, f) for f in ARCHITECTURES]
    lines += ["\\midrule", f"\\multicolumn{{{len(cols) + 1}}}{{l}}{{\\textit{{Learning scheme}}}} \\\\"]
    lines += [line("\\quad multi-agent" if f == "Multi-agent" else f, f) for f in SCHEMES]
    none = {a: sum(r["area"] == str(a) and not approaches(r["method"]) for r in rows) for a in AREAS}
    none["all"] = sum(none[a] for a in AREAS)
    lines += ["\\midrule", "None of these & " + " & ".join(percent(none[a], n[a]) for a in cols) + " \\\\",
              "\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines), c, n, none


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default=str(ROOT / "data" / "assistant" / "ft_results.csv"))
    parser.add_argument("--out", default=str(ROOT / "figures" / "tab_methods.tex"))
    args = parser.parse_args(argv)
    rows = [r for r in read_csv(args.results) if r["decision"] == "include"]
    bad = problems(rows)
    if bad:
        for m in bad:
            print("ERROR", m)
        raise SystemExit(f"{len(bad)} problems in the readings; nothing written")
    text, c, n, none = table(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text, encoding="utf-8")
    best = [r for r in rows if int(r["score"]) >= THRESHOLD]
    print("works:", ", ".join(f"{AREAS[a][0]} {n[a]}" for a in AREAS), f"| all {n['all']}")
    for f in ARCHITECTURES + SCHEMES:
        b = sum(f in approaches(r["method"]) for r in best)
        print(f"{f:16s} {c[f]['all']:4d} ({percent(c[f]['all'], n['all'])}% of all), best-supported {b:3d} | "
              + ", ".join(f"{AREAS[a][0]} {c[f][a]} ({percent(c[f][a], n[a])}%)" for a in AREAS))
    print(f"{'None of these':16s} {none['all']:4d} | " + ", ".join(f"{AREAS[a][0]} {none[a]}" for a in AREAS))
    for name, p in ALGORITHMS.items():
        rs = [r for r in rows if re.search(p, without_negations(r["method"]), re.I)]
        print(f"{name} (with its multi-agent version): {len(rs)} works, best-supported {sum(r in best for r in rs)}")
    ota = [r for r in rows if r["area"] == "7"]
    cnn = [r for r in ota if "Convolutional" in approaches(r["method"])]
    print(f"over-the-air: {len(ota)} works, a convolutional network in {len(cnn)}, of which "
          f"{sum('Federated' in approaches(r['method']) for r in cnn)} name federated learning; "
          f"federated learning outside the area: {sum('Federated' in approaches(r['method']) for r in rows if r['area'] != '7')} "
          f"of {len(rows) - len(ota)}")
    print(f"LoRA: {sum(bool(re.search(LORA, without_negations(r['method']), re.I)) for r in rows)} works")
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
