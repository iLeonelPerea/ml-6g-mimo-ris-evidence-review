# ml-6g-mimo-ris-evidence-review

Data and code of the review *Scoring the Evidence Behind Machine Learning for 6G Networks: A Systematic Review and Synthesis of Seven Physical-Layer Technologies*.

## Contents

| Path | Content |
|---|---|
| `protocol.pdf` | Protocol of the review, with the amendments made after the search |
| `data/search/` | OpenAlex export of the search with its manifest, the counts of the screening log, and the two checks of the coverage of the search |
| `data/screening_log.csv` | One row per record, with the decisions on the title and abstract and on the full text |
| `data/assistant/ta_*` | Instructions and answers of the two screening runs |
| `data/assistant/ft_*` | Instructions and answers of the full-text readings, one JSON file per work |
| `data/assistant/ft_results.csv` | Charting form with the decisions, the grades, and the passages that support them |
| `data/assistant/author_corrections.csv` | Corrections made by hand to the grades, with their passages |
| `data/best_supported_cells.csv` | Cells of the area tables |
| `data/citation_order.csv` | Order in which the section of each area cites the works of its table |
| `data/otfs_path_gains.csv` | How each OTFS work models the gains of its paths, classified by hand |
| `data/ota_learned_part.csv` | What each work on over-the-air computation learns, and its mark of the second criterion under the reading of that criterion for the area, classified by hand |
| `data/task_classes.csv` | The task of each work on channel estimation and feedback and of each work on beamforming without a RIS, classified from its charted function |
| `data/q2_tests.csv` | For each work tested in new conditions, whether it tests the model as trained, after an adaptation, or both, and the budget of the adaptation, classified from its charted test conditions |
| `data/q4_reports.csv` | The kinds of complexity that each work meeting the fourth criterion reports, classified from its charted complexity |
| `data/family_classes.csv` | Whether each test in new conditions of a graph network changes the size of the system, and the role of the generative model in each work that uses one |
| `scripts/` | Code of the search, the screening log, the charting form, and every count, table, and figure |

`ft_first/` holds the first reading of every full text, `ft_second/` the second reading of each exclusion by the other model, `ft_published/` the grading of the published version of the preprints that met at least two criteria, and `ft_published_second/` the second reading of its exclusions. The first readings of the 28 works listed in `ft_first_v2.txt` followed `ft_instructions_v2.md`, and all other readings followed `ft_instructions.md`. The full texts are not released, since they belong to their publishers.

## Counts, tables, and figures

```
python3 scripts/evidence_stats.py
python3 scripts/best_supported_tables.py
python3 scripts/method_families.py
python3 scripts/prisma_flow.py
python3 scripts/eligibility_table.py
python3 scripts/threshold_sensitivity.py
python3 scripts/group_contrasts.py
python3 scripts/criteria_details.py
python3 scripts/build_evidence_figures.py
python3 scripts/graphical_abstract.py
```

`evidence_stats.py` prints the aggregate numbers of the review. The other scripts write to `figures/` the tables of the seven areas and of the learned methods, the flow diagram, the table of the inclusion and exclusion criteria, the table of the sensitivity of the comparison of the areas to the threshold, the table of the contrasts within the areas and years, the figures, and the graphical abstract. The counts on the path gains of the OTFS works in Section III-D are the counts of the classes in `data/otfs_path_gains.csv`. The counts of what the works on over-the-air computation learn in Section XI are those of the classes in `data/ota_learned_part.csv`, which `threshold_sensitivity.py` also reads to print the contrasts without that area that Section XII quotes. The tasks of Sections VI and XII are those of `data/task_classes.csv`, which `group_contrasts.py` reads to print the comparisons by task that Section XII quotes. `criteria_details.py` prints, from `data/q2_tests.csv`, `data/q4_reports.csv`, and `data/family_classes.csv`, the kinds of test in new conditions and of complexity report and the evidence of the unfolded, graph, and generative networks that Sections XII and XIII and the table of directions quote. The scripts use the Python standard library, except `build_evidence_figures.py` and `graphical_abstract.py`, which need `pip install -r requirements.txt`, and `pdf_text.py`, the text extractor that the assistant used to read the full texts, which needs poppler.

## Coverage of the search

```
python3 scripts/search_drift.py
python3 scripts/search_coverage.py
```

`search_drift.py` runs the search again and compares its records with those of the export, writing `data/search/drift_<date>/` with the search of that day, the records of the export that it no longer returns with their metadata of that day, and the counts. The reference set in `data/search/xplore_2026-12-16/` holds the articles of the fourteen journals that eight queries of IEEE Xplore return from 2024 to 2026, gathered in the browser with `collect.js`. `search_coverage.py` counts how many of them the export holds and the latest search returns, and why the others are missing, and writes `coverage.json` and `missing.jsonl` in the same folder. `data/search/recount_2026-11-26.json` holds the counts by year of the same search on 26 November 2026. Both scripts query OpenAlex, never overwrite what they wrote, and record the SHA-256 of the script as it ran, before its comments were removed.

## Rebuilding the screening log and the charting form

`scripts/search_openalex.py` ran the search on 21 October 2026, with the query and filter recorded in the manifest of the export. An OpenAlex API key is optional and is read from the `OPENALEX_API_KEY` environment variable. The SHA-256 in the manifest is that of the script as it ran, before its comments and two auxiliary commands were removed. To rebuild the log and the charting form from the export and the answers, delete `data/screening_log.csv`, `data/search/log_summary.json`, and `data/assistant/ft_results.csv` in a copy of the repository and run:

```
python3 scripts/build_log.py data/search/openalex_2026-10-21
python3 scripts/assistant_screening.py batches
python3 scripts/assistant_screening.py merge
python3 scripts/assistant_screening.py apply --agreed
python3 scripts/assistant_grading.py
```

The rebuilt files are identical to the released ones, except for the build time and the Python version that `log_summary.json` records.

## License

MIT
