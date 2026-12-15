# Execution evidence
Original raw CSVs and assignment unchanged. No applicable AGENTS.md found in ancestors or repository. Initial README contained only `# IDS`. Python command absent globally; Python 3.11 virtual environment used. No commits, pushes or uploads.

| Task | Status | Evidence |
|---|---|---|
|T1|Passed|All five module --help commands exit 0; config seed validated; isolated dependencies installed.|
|T2|Passed|prepare_data executed twice; byte-identical train/test/manifest/audit SHA256; split disjoint assertion passed. See results/data_audit.json and prepare logs.|
|T3|Passed|python -m ids.train exits 0; serialization equality assertions passed; both fitted models persisted with metadata.|
|T4|Passed|python -m ids.evaluate exits 0; confusion matrix [[1281,2],[3,714]], sum 2000; saved predictions and metrics.|
|T5|Passed|Real-model demo and reordered inputs work in tests; valid page 200 and invalid page 400. Fixed 150-row label-free demo.|
|T6|Passed (HTTP; visual review completed 2026-12-14)|16 passed in 3.54s; pytest XML and per-test record saved. Initial test command defect fixed. Browser tool reports access host unavailable at the time; the rendered page was reviewed later.|
|T7|Passed (draft human fields explicit)|README commands tested through local modules; scripts/build_docs.py generated 4 pages, pdftoppm rendered all pages, all inspected without clipping; demo/contribution/AI drafts saved.|
|T8|Passed (local package)|Fresh temp extraction + new Python 3.11 venv; pinned dependencies installed offline from downloaded uv cache; train/evaluate/predict/16 tests/real HTTP/PDF generation all exit 0. See results/reproduction.log. ZIP CRC, relative paths and allowlist checked.|

First pytest run: 15 passed, 1 failed due to an extra parenthesis in the subprocess test command. Corrected the test command before rerunning.

T6 live HTTP: scripts/http_smoke.py tested real local servers: valid 200, invalid 400; sandbox socket restrictions required approved execution. No browser host was available during that run, so the page was checked as returned HTML only; the rendered page was reviewed on 2026-12-14 (see Dashboard visual review below). PDF visual inspection completed.

T8 first sandbox run passed training/evaluation/prediction/16 tests, but socket creation failed. Approved rerun in another fresh directory passed all commands including real HTTP. Original raw SHA256s still match audit. All local implementation complete; the rendered dashboard was reviewed visually on 2026-12-14. Manual: confirm subset redistribution/course approval, deadline and 20%/30% weighting, five real contributions, individual statements and AI declarations, live/recorded demo, Moodle upload verification. No submission/publication performed.

## Git publication preparation (user-authorized follow-up)
User requested selecting deliverables, committing and pushing. Selected source/config/pinned dependencies, small processed splits and manifest, label-free demo, fitted model/schema, tests, evaluation evidence and report drafts. Excluded raw CSVs, assignment DOCX, execution-plan input, virtual environment/caches and regenerable dist ZIP. Remote cheems908/IDS was observed public; push is pending user choice because the coursework specifies a private shared repository. Earlier no-commit/no-upload statements describe the original development run.

Pre-commit validation: `python -m pytest -q`: 16 passed in 3.60s. Selected files scanned for common private-key/token patterns: no matches. PDF/joblib marked binary in .gitattributes for correct Git handling.

## Review remediation
User's later audit confirmed browser counts 150/96/54 and invalid-file 400. User authorized public push; c67eec6 was pushed to origin/main in the previous follow-up. Historical pending/no-push entries above describe earlier states.

- CSV row-width issue: replaced pandas file parsing with single strict csv parsing, rejecting over/under-width records, blank data rows and malformed quotes before DataFrame conversion.
- Range issue: preparation/inference now share field_constraints and constraint_violations. Ports use integer 0..65535, packet/flag counts nonnegative integers, existing length/duration minima preserved. Window fields permit -1; timing/mean exceptions tested. Schema version 2 records constraints. Full raw preparation found zero additional constraint violations; sampled data and model evaluation unchanged.
- Packaging issue: create target parent directory; regression builds/extracts/rebuilds without dist.
- Report issue: preparation config saved separately, actual forest parameters read from artifact, counts/errors/diagnostics joined from predictions and manifest. Hash/metric consistency checked before report generation; seed-43 retrain/evaluate/report regression passed. Evaluation regenerates error details and summary. Python dict/list prose replaced with tables.
- Commands: prepare_data, train, evaluate, scripts/build_docs.py; pytest --junitxml=results/pytest.xml: 34 passed in 11.78s. Report remains 4 pages; all four rendered with pdftoppm and inspected; no overlap/cropping. Full fresh-environment reproduction completed successfully with scripts/reproduce.py --offline --cache-dir /tmp/ids-uv: install, train, evaluate, predict, all 34 tests, real HTTP 200/400, report generation and no-dist repackaging all exit 0.
- Human-only material: names, actual contributions, personal statements/AI declarations, recorded demo and Moodle submission remain unconfirmed. No fabricated completions.

Final checks: updated preparation repeated twice with byte-identical train/test/manifest/audit/schema hashes. Original raw hashes unchanged. Train/test/model hashes equal prior c67eec6 artifacts. Latest local pytest: 34 passed in 11.39s; clean-environment run also passed all 34. Updated local ZIP rebuilt after documentation/evidence refresh; CRC/path checks passed. No new commit or push performed during this remediation.

## Remediation commit preparation (2026-12-09)
User explicitly requested committing and pushing the selected remediation deliverables to the existing public origin/main. Pre-commit rerun: `.venv/bin/python -m pytest -q` passed all 34 tests in 10.09s. Includes all four review fixes, regression tests, schema/metadata, audit and reproduction evidence, README and updated report. Raw CSVs, assignment, environment, caches and dist ZIP remain excluded.

## Dashboard visual review (2026-12-14)

Earlier runs inspected only the returned HTML text, because no browser host was
available at the time; the rendered page itself had not been opened. That gap is now
closed. The dashboard was served locally and rendered headlessly at 1600×1200 and
1366×768 for a first pass, and a team member then opened the same build in a normal
browser and reviewed it directly. No further layout or copy defects were reported
after the fixes below.

Confirmed on the rendered page:

| Check | Observed |
|---|---|
| Summary counts | 150 records, 96 normal (64%), 54 attack (36%), matching `predict_file` on `data/demo/demo.csv` |
| Record map | 150 cells, numbered 001–150, six rows of 25 |
| Alert table | all 54 rows present, "1–20 of 54" with the next-page control enabled |
| Duration bars | width equals `duration / longest flagged flow`; spot-checked arithmetically (508,999 → 0.50%, 1,216,181 → 1.20%, 80,305,601 → 79.53%, 95,627,367 → 94.71%) |
| Narrow viewport | no horizontal overflow at 1366×768 |

Two readability fixes, both presentation only:

- The record-map colour encoding was undocumented on the page. `ids/templates/index.html` now carries a Normal/Attack legend beside the "Record map" heading, styled by new `.map-title` and `.map-legend` rules in `ids/static/dashboard.css`.
- The footnote now states that duration bars are relative to the longest flagged flow, because the numbers beside them are absolute.

No change to prediction logic, model artefacts, metrics, tests or the report.
`python -m pytest -q` after the edits: 49 passed. The pinned packages also load and
pass on Python 3.12.4, in addition to the 3.11.9 environment recorded in the README.

## Task C dashboard styling and responsive layout (2026-12-14)

The summary ring, legend and record map now use the same greyscale key.
Each square represents one CSV row. A light square means the model predicted
Normal (0), and a dark square means it predicted Attack (1). The map keeps
the original row order and the record details still show the prediction in words.

`ids/static/dashboard.css` keeps the cells square as the window resizes,
stacks the summary above the map on narrow screens and centres the footnote.
The classifier menu has rounded corners in browsers that support customisable
selects. `ids/static/dashboard.js` opens the page in dark mode and keeps the
light mode switch available.

The following checks ran in headless Chrome against the local Flask app.

| Check | Observed |
|---|---|
| Random forest on `data/demo/demo.csv` | 96 light cells and 54 dark cells. All 150 matched the corresponding predictions. |
| Logistic regression on the same file | 93 light cells and 57 dark cells. All 150 matched after switching models and selecting Analyze. |
| Record and alert controls | Mouse and keyboard opened record details. Paging advanced to record positions 21–40, and a search with no matches showed the empty state. |
| Invalid input and recovery | `tests/fixtures/missing.csv` returned HTTP 400 and cleared the map. Use demo CSV restored all 150 cells. |
| No alerts | A CSV containing only the second demo record produced one light cell and the message "No records were flagged as attacks." |
| Layout | Cells stayed square and the page and alert table fitted without horizontal scrolling at widths of 320, 360, 375, 390, 768, 1024 and 1440 px. |

All 49 tests passed on Python 3.11.18 with `python -m pytest -q -W error`
and a fresh `--basetemp` directory. Windows denied access to the default
test directory on the first run. The prediction code, models and data are unchanged.
