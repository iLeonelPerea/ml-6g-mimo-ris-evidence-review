#!/usr/bin/env python3
"""Writes the table of the contrasts of the RIS and of reinforcement learning in each area and year, as LaTeX."""
import argparse
from pathlib import Path

from method_families import percent
from survey_protocol import AREAS, CRITERIA, ROOT, THRESHOLD, approaches, read_csv
from threshold_sensitivity import mean, problems, ranked, score

YEARS = ("2024", "2025", "2026")
TASKS = {"CSI": (("compression", "prediction"), ("estimation", "synthesis")),
         "BF-RIS": (("beam management",), ("precoding",))}
RL_AREAS = ("BF-RIS", "ISAC", "NTN")
COLUMNS = "P{4.9cm}" + "C{1.5cm}" * 4 + "C{1.8cm}" * 2


def ris(row):
    return row["ris"] == "1"


def rl(row):
    return "Reinforcement" in approaches(row["method"])


def split(rows, test):
    return [r for r in rows if test(r)], [r for r in rows if not test(r)]


def marks(row, drop=None):
    return sum(int(m) for c, m in zip(CRITERIA, row["assistant_marks"]) if c != drop)


def reach(rows, on_marks=False):
    return sum((marks(r) if on_marks else score(r)) >= THRESHOLD for r in rows), len(rows)


def shown(pair):
    return percent(*pair)


def lower(a, b):
    return a[0] * b[1] < b[0] * a[1]


def gap(rows, drop=None):
    with_ris, without = split(rows, ris)
    return mean(without, drop) - mean(with_ris, drop)


def classified(rows):
    code = {str(a): AREAS[a][0] for a in AREAS}
    return {r["doi"]: code[r["area"]] for r in rows
            if code.get(r["area"]) == "CSI" or (code.get(r["area"]) == "BF-RIS" and not ris(r))}


def unclassified(rows, tasks):
    need = classified(rows)
    return ([f"{d}: work of {need[d]} without its task" for d in sorted(set(need) - set(tasks))]
            + [f"{d}: not a work that data/task_classes.csv classifies" for d in sorted(set(tasks) - set(need))]
            + [f"{d}: task {tasks[d]!r} is not one of {sum(TASKS[need[d]], ())}" for d in sorted(set(need) & set(tasks))
               if tasks[d] not in sum(TASKS[need[d]], ())])


def figures(rows, tasks):
    area = {AREAS[a][0]: [r for r in rows if r["area"] == str(a)] for a in AREAS}
    year = {y: [r for r in rows if r["year"] == y] for y in YEARS}
    estimation = split([r for r in area["CSI"] if tasks.get(r["doi"]) == "estimation"], ris)
    custom = split([r for r in rows if r["q1"] == "0"], ris)
    with_ris, without = split(rows, ris)
    with_rl, other = split(rows, rl)
    use_cases = {}
    for name, (use, _) in TASKS.items():
        u, o = split([r for r in area[name] if not ris(r)], lambda r: tasks.get(r["doi"]) in use)
        use_cases[name] = (len(u), mean(u), mean(u, "q1"), len(o), mean(o), mean(o, "q1"))
    return {
        "ris gap by area": {n: gap(g) for n, g in area.items() if sum(map(ris, g)) > 1},
        "ris gap by year": {y: gap(g) for y, g in year.items()},
        "estimation": (len(estimation[0]), mean(estimation[0]), len(estimation[1]), mean(estimation[1])),
        "custom simulators": (len(custom[0]) + len(custom[1]), mean(custom[0], "q1"), mean(custom[1], "q1")),
        "rl by area": {n: tuple(reach(g) for g in split(area[n], rl)) for n in area if any(map(rl, area[n]))},
        "rl works in the three areas": sum(sum(map(rl, area[n])) for n in RL_AREAS),
        "rl among the works that configure a RIS": tuple(reach(g) for g in split(split(area["BF-RIS"], ris)[0], rl)),
        "rl by year": {y: tuple(reach(g) for g in split(g0, rl)) for y, g0 in year.items()},
        "marks of the assistant": (sum(map(marks, without)) / len(without) - sum(map(marks, with_ris)) / len(with_ris),
                                   reach(with_rl, True), reach(other, True)),
        "tasks": {n: {t: sum(tasks.get(r["doi"]) == t for r in area[n]) for t in sum(TASKS[n], ())} for n in TASKS},
        "use cases": use_cases,
        "without q1": {n: mean(area[n], "q1") for n in area},
    }


def table(rows):
    def cells(works):
        with_ris, without = split(works, ris)
        with_rl, other = split(works, rl)
        out = [str(len(with_ris)), f"{mean(with_ris):.2f}" if with_ris else "", f"{mean(without):.2f}",
               str(len(with_rl))]
        out += [shown(reach(with_rl)), shown(reach(other))] if with_rl else ["", ""]
        return " & ".join(out) + " \\\\"

    header = ("\\textbf{Area or year} & \\textbf{Works with a RIS} & \\textbf{Mean score with a RIS} & "
              "\\textbf{Mean score without} & \\textbf{Works with RL} & \\textbf{Best-supported with RL (\\%)} & "
              "\\textbf{Best-supported without (\\%)} \\\\")
    lines = ["% Written by scripts/group_contrasts.py from the readings; run the script instead of editing this file.",
             "\\begin{table*}[!t]", "\\centering", "\\footnotesize",
             "\\caption{Works with and without a RIS and with and without reinforcement learning (RL) in each area, "
             "which follow the order of their mean score, and in each year. The first three columns give the works with "
             "a RIS and the mean score of the works with and without one, and the last three the works that use RL and "
             "the percentage of best-supported works among those that use it and among the others, left blank where an "
             "area has no such works.}",
             "\\label{tab:contrasts}", f"\\begin{{tabular}}{{{COLUMNS}}}", "\\toprule", "\\rowcolor{TableHeaderBand}",
             header, "\\midrule"]
    lines += [f"{AREAS[a][1]} & {cells([r for r in rows if r['area'] == str(a)])}" for a in ranked(rows)]
    lines += ["\\midrule"] + [f"Published in {y} & {cells([r for r in rows if r['year'] == y])}" for y in YEARS]
    lines += ["\\midrule", f"All areas & {cells(rows)}", "\\bottomrule", "\\end{tabular}", "\\end{table*}", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default=str(ROOT / "data" / "assistant" / "ft_results.csv"))
    parser.add_argument("--tasks", default=str(ROOT / "data" / "task_classes.csv"))
    parser.add_argument("--out", default=str(ROOT / "figures" / "tab_contrasts.tex"))
    args = parser.parse_args(argv)
    rows = [r for r in read_csv(args.results) if r["decision"] == "include"]
    tasks = {r["doi"]: r["task"] for r in read_csv(args.tasks)}
    bad = problems(rows) + unclassified(rows, tasks)
    if bad:
        for m in bad:
            print("ERROR", m)
        raise SystemExit(f"{len(bad)} problems in the readings; nothing written")
    Path(args.out).write_text(table(rows), encoding="utf-8")
    f = figures(rows, tasks)
    print("gap of the RIS in the areas with more than one RIS work:",
          ", ".join(f"{n} {v:.2f}" for n, v in f["ris gap by area"].items()))
    print("gap of the RIS in each year:", ", ".join(f"{y} {v:.2f}" for y, v in f["ris gap by year"].items()))
    n_ris, m_ris, n_no, m_no = f["estimation"]
    print(f"estimation of the channel: {n_ris} works with a RIS average {m_ris:.2f}, {n_no} without one {m_no:.2f}")
    n, c_ris, c_no = f["custom simulators"]
    print(f"{n} works on custom simulators, without the first criterion: with a RIS {c_ris:.2f}, without {c_no:.2f}")
    print("best-supported with and without reinforcement learning:",
          ", ".join(f"{n} {shown(a)}/{shown(b)}%" for n, (a, b) in f["rl by area"].items()),
          f"| the three areas hold {f['rl works in the three areas']} of its works",
          "| works that configure a RIS {}/{}%".format(*map(shown, f["rl among the works that configure a RIS"])),
          "| by year " + ", ".join(f"{y} {shown(a)}/{shown(b)}%" for y, (a, b) in f["rl by year"].items()))
    g, a, b = f["marks of the assistant"]
    print(f"on the marks of the assistant: gap of the RIS {g:.2f}, reinforcement learning {shown(a)}/{shown(b)}%")
    print("tasks:", "; ".join(f"{n} " + ", ".join(f"{t} {k}" for t, k in c.items()) for n, c in f["tasks"].items()))
    for name, (nu, mu, mu1, no, mo, mo1) in f["use cases"].items():
        print(f"{name} without a RIS: {nu} works on the tasks of the use case average {mu:.2f} ({mu1:.2f} without the "
              f"first criterion), the other {no} {mo:.2f} ({mo1:.2f})")
    print("without the first criterion:", ", ".join(f"{n} {v:.4f}" for n, v in f["without q1"].items()))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
