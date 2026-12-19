#!/usr/bin/env python3
"""Writes the table of the inclusion and exclusion criteria, with the records that each one excluded, as LaTeX."""
import argparse
from collections import Counter
from pathlib import Path

from survey_protocol import REASONS, ROOT, read_csv

CRITERIA = [
    ("Learned method",
     "A method trained on data or by interaction, proposed or evaluated for a physical-layer function, which in "
     "over-the-air computation is the model trained across devices by federated learning",
     "Methods without a learned component", ("no_learning",)),
    ("Layer",
     "Learning that acts on the physical layer of a wireless link, including the power, resources, and beams of "
     "satellite and aerial links",
     "Learning above the physical layer, such as routing, network slicing, or traffic prediction", ("above_phy",)),
    ("Function",
     "The function of one of the seven areas of Table~\\ref{tab:areas}",
     "Other physical-layer functions, such as positioning, sensing without communication, signal recognition, or "
     "authentication", ("function",)),
    ("System",
     "Multiple antennas at the transmitter or the receiver, or a RIS, while OTFS and NTN also admit single-antenna links",
     "Single-antenna links without a RIS in the other five areas", ("system",)),
    ("Results",
     "Quantitative results from simulation, emulation, or measurement",
     "Works without quantitative results", ("results",)),
    ("Article type",
     "Research articles and letters",
     "Surveys and tutorials, which are kept for context, and other types of publication", ("survey", "source_type")),
    ("Source, period, and language",
     "The fourteen journals listed in the protocol, from 1 January 2024 to the search of 21 October 2026, in English",
     "Other journals, conference publications, preprints, earlier works, and other languages", ("period", "language")),
    ("Full text",
     "A full text that can be obtained",
     "Works whose full text cannot be obtained", ()),
]
QUERY = "Source, period, and language"


def covered():
    codes = [c for *_, cs in CRITERIA for c in cs]
    if len(codes) != len(set(codes)) or set(codes) != set(REASONS):
        raise SystemExit(f"the criteria cover {sorted(codes)}, not the fixed reasons {sorted(REASONS)} once each")
    return set(codes)


def counts(log):
    ta = Counter(r["ta_reason"] for r in log if r["ta_decision"] == "exclude")
    ft = Counter(r["ft_reason"] for r in log if r["ft_decision"] == "exclude")
    unknown = sorted((set(ta) | set(ft)) - covered())
    if unknown:
        raise SystemExit(f"reasons outside the fixed list of the protocol: {unknown}")
    sought = [r for r in log if r["ta_decision"] in ("include", "uncertain")]
    return ta, ft, sum(r["ft_retrieved"] == "no" for r in sought)


def table(ta, ft, not_retrieved):
    rows, totals = [], [0, 0]
    for name, inclusion, exclusion, codes in CRITERIA:
        pair = (0, not_retrieved) if name == "Full text" else (sum(ta[c] for c in codes), sum(ft[c] for c in codes))
        totals = [totals[0] + pair[0], totals[1] + pair[1]]
        cells = ("\\multicolumn{2}{c}{Applied by the query}" if name == QUERY and pair == (0, 0)
                 else f"{pair[0]:,} & {pair[1]:,}")
        rows.append(f"{name} & {inclusion} & {exclusion} & {cells} \\\\")
    return "\n".join([
        "% Written by scripts/eligibility_table.py from data/screening_log.csv; run the script instead of editing "
        "this file.",
        "\\begin{table*}[!t]",
        "\\centering",
        "\\footnotesize",
        "\\caption{Inclusion and exclusion criteria, with the records that each one excluded on the title and abstract "
        "and on the full text.}",
        "\\label{tab:elig}",
        "\\begin{tabular}{P{2.0cm}P{5.7cm}P{5.1cm}C{1.3cm}C{1.3cm}}",
        "\\toprule",
        "\\rowcolor{TableHeaderBand}",
        "\\textbf{Criterion} & \\textbf{Inclusion} & \\textbf{Exclusion} & \\textbf{Title and abstract} "
        "& \\textbf{Full text} \\\\",
        "\\midrule",
        *rows,
        "\\midrule",
        f"Total & & & {totals[0]:,} & {totals[1]:,} \\\\",
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table*}",
        "",
    ]), totals


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", default=str(ROOT / "data" / "screening_log.csv"))
    parser.add_argument("--out", default=str(ROOT / "figures" / "tab_elig.tex"))
    args = parser.parse_args(argv)
    tex, totals = table(*counts(read_csv(args.log)))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(tex, encoding="utf-8")
    print(f"excluded on the title and abstract {totals[0]:,}, on the full text {totals[1]:,}; written to {args.out}")


if __name__ == "__main__":
    main()
