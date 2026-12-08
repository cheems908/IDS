# Execution evidence
Original raw CSVs and assignment unchanged. No applicable AGENTS.md found in ancestors or repository. Initial README contained only `# IDS`. Python command absent globally; Python 3.11 virtual environment used. No commits, pushes or uploads.

| Task | Status | Evidence |
|---|---|---|
|T1|Passed|All five module --help commands exit 0; config seed validated; isolated dependencies installed.|
|T2|Passed|prepare_data executed twice; byte-identical train/test/manifest/audit SHA256; split disjoint assertion passed. See results/data_audit.json and prepare logs.|
|T3|Passed|python -m ids.train exits 0; serialization equality assertions passed; both fitted models persisted with metadata.|
|T4|Passed|python -m ids.evaluate exits 0; confusion matrix [[1281,2],[3,714]], sum 2000; saved predictions and metrics.|
|T5|Passed|Real-model demo and reordered inputs work in tests; valid page 200 and invalid page 400. Fixed 150-row label-free demo.|
|T6|Passed (HTTP; visual blocked)|16 passed in 3.54s; pytest XML and per-test record saved. Initial test command defect fixed. Browser tool reports access host unavailable.|
|T7|Passed (draft human fields explicit)|README commands tested through local modules; scripts/build_docs.py generated 4 pages, pdftoppm rendered all pages, all inspected without clipping; demo/contribution/AI drafts saved.|
|T8|Passed (local package)|Fresh temp extraction + new Python 3.11 venv; pinned dependencies installed offline from downloaded uv cache; train/evaluate/predict/16 tests/real HTTP/PDF generation all exit 0. See results/reproduction.log. ZIP CRC, relative paths and allowlist checked.|

First pytest run: 15 passed, 1 failed due to an extra parenthesis in the subprocess test command. Corrected the test command before rerunning.

T6 live HTTP: scripts/http_smoke.py tested real local servers: valid 200, invalid 400; sandbox socket restrictions required approved execution. Browser host unavailable, so website visual review remains an explicit manual check. PDF visual inspection completed.

T8 first sandbox run passed training/evaluation/prediction/16 tests, but socket creation failed. Approved rerun in another fresh directory passed all commands including real HTTP. Original raw SHA256s still match audit. All local implementation complete; website visual review unavailable. Manual: confirm subset redistribution/course approval, deadline and 20%/30% weighting, five real contributions, individual statements and AI declarations, live/recorded demo, Moodle upload verification. No submission/publication performed.

## Git publication preparation (user-authorized follow-up)
User requested selecting deliverables, committing and pushing. Selected source/config/pinned dependencies, small processed splits and manifest, label-free demo, fitted model/schema, tests, evaluation evidence and report drafts. Excluded raw CSVs, assignment DOCX, execution-plan input, virtual environment/caches and regenerable dist ZIP. Remote cheems908/IDS was observed public; push is pending user choice because the coursework specifies a private shared repository. Earlier no-commit/no-upload statements describe the original development run.

Pre-commit validation: `python -m pytest -q`: 16 passed in 3.60s. Selected files scanned for common private-key/token patterns: no matches. PDF/joblib marked binary in .gitattributes for correct Git handling.
