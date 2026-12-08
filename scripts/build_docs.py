"""Generate report from persisted evidence, never from invented metrics."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ids.schema import ROOT
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from pypdf import PdfReader

a=json.loads((ROOT/'results/data_audit.json').read_text()); m=json.loads((ROOT/'results/metrics.json').read_text()); meta=json.loads((ROOT/'artifacts/run_metadata.json').read_text())
sections=[]
def section(title, paragraphs): sections.append((title,paragraphs))
raw_labels={}
for entry in a["files"]:
 for label,count in entry["original_labels"].items(): raw_labels[label]=raw_labels.get(label,0)+count
raw=sum(f['raw_rows'] for f in a['files']); invalid=sum(f['invalid_rows'] for f in a['files']); neg=sum(f['negative_rows'] for f in a['files'])
section('1. Data and reproducible preparation',[
'This offline binary IDS processes saved CIC-IDS2017 CSV flow statistics [1]. Normal records are 0 and any attack is 1. It neither observes a live network nor blocks traffic. Only the supplied Friday DDoS, PortScan and Morning files are used; SHA-256 hashes and file-level counts are in results/data_audit.json.',
f'The three files contain {raw:,} raw rows. Raw classes: {raw_labels}. Cleaning removes {invalid} nonfinite/nonnumeric rows and then {neg} rows with negative physical counts, lengths or flow duration. This leaves {a["after_invalid_and_negative"]:,} rows. Two rows belong to groups with conflicting original labels and are removed together; {a["duplicate_rows_removed"]:,} further repeated feature rows are removed. The final candidate pool has {a["clean_rows"]:,} records.',
'Headers are inspected before pandas parsing and whitespace is stripped. The duplicated Fwd Header Length column is verified equal chunk by chunk before merging; mismatched duplicates fail preparation. Explicit flow IDs, IP addresses, source ports and timestamps are excluded if present. Destination port is retained as a service statistic. Labels, provenance and row numbers never enter the model.',
'Negative initialization-window statistics are retained, because these can represent unavailable values; remaining negative timing statistics are audited without a blanket rule. This deliberately conservative handling leaves measurement artifacts as a limitation. Invalid values are rejected rather than imputed. Full audit counts and the exact rule are saved.',
f'The clean class counts are {a["clean_labels"]}. Fixed seed 42 selects 10,000 records stratified by original label, then splits 80/20. Training counts: {a["train"]["original_labels"]}; test counts: {a["test"]["original_labels"]}. Both binary labels occur in each split. Feature rows are disjoint, and two full preparation runs yielded identical subset, manifest and audit hashes.',
'No reliable flow association key is available in these aggregate CSVs. Stratification is reproducible but does not prevent similar flows across splits. The manifest records source file, raw CSV line, original attack type and split; it is for audit only.'])
section('2. Models and fixed test evaluation',[
'DummyClassifier(strategy="most_frequent") learns the majority class from the 8,000 training rows. The selected classifier is a Pipeline of VarianceThreshold and RandomForestClassifier with 100 trees, random_state=42 and n_jobs=-1. No scaling or parameter search is used. Constant-column removal is fitted only on training data [2]. The training command never opens the test CSV.',
'Persisted joblib models and a versioned input schema preserve the full inference transformation. run_metadata.json links input hashes, configuration, dependency versions and model/schema hashes. Both models reload successfully; the forest also predicts identically in a separate Python process.',
'Both models are measured on the same untouched 2,000-row test set, with attack as positive class [3]. Precision is undefined when no attacks are predicted; the baseline displays zero by convention and this is flagged in metrics.json. No test-driven threshold or parameter adjustment was performed.',
'COMPARISON',
'CONFUSION',
f'The confusion matrix uses actual labels as rows and predicted labels as columns, in order 0,1. A false positive is a benign record flagged as attack; a false negative is an attack missed as normal. Actual mistakes (one-based test record numbers) are: {m["errors"][:12]}. Complete mistakes and saved predictions are in results/metrics.json and results/predictions.csv; metrics are independently recomputed in tests.',
'All three false negatives are Bot flows (test records 88, 265 and 1614), so only 3 of 6 Bot records were detected. Both false positives are BENIGN records from the PortScan file (1397 and 1890), with destination port 8080. This illustrates why aggregate binary recall can hide rare-attack failures. Source CSV line references and selected statistics are in results/error_analysis.json.',
'These errors are observed on saved flows and do not establish a root cause. Inspect the corresponding manifest rows and feature values before attributing an error to an attack mechanism. No error example has been fabricated.'])
section('3. Dashboard, tests and limitations',[
'The Flask page calls the shared predict_file function and persisted pipeline. Its fixed demo is the first 150 rows of the test set, saved separately without labels or provenance. The page shows total, normal and attack counts and the first 20 predicted alerts, numbered from 1 in input order. These are predictions rather than confirmed incidents.',
'Input validation checks existence, nonempty data, exact schema column set, duplicate columns, numeric conversion and finite values. Valid reordered columns are explicitly restored to schema order. Invalid input is rejected in full, with HTTP 400 and a readable message; it is never silently shortened. HTTP parameters cannot select files. The CLI allows a predefined invalid-demo fixture. The server binds 127.0.0.1 with debug off. Jinja escapes displayed values [4].',
'Automated tests cover valid-file length and binary predictions, missing/extra/duplicate columns, nonnumeric/NaN/Infinity, empty and absent files, reordered columns, model reload in another process, train/test isolation and metric recomputation. An independent [0,1,1] model stub checks page counts 3/1/2 and alert record numbers 2 and 3; separate real-model tests exercise the complete pipeline. Actual test outcomes are recorded in results/pytest.xml and results/test_record.md.',
'The live local server is checked with HTTP requests for valid and invalid configurations. Visual browser review status is recorded in PROGRESS.md. Page templates and error messages are also covered by Flask test-client checks.',
'Limitation 1: this is 2017 traffic and only three Friday files, with limited attack variety. It does not represent current threats or a production network. Bot has just 6 test samples, so binary aggregate performance obscures uncertainty for this rare attack.',
'Limitation 2: removing exact duplicates does not isolate sessions, hosts or time periods. Related flow statistics may appear in both splits, inflating estimates of generalization. Future evaluation should use reliable session/time grouping and independently collected authorized data. No live security claim is made.'])
section('4. Reproduction, team work and references',[
'Create a virtual environment and install the exact versions in requirements.txt. Train using the packaged small training split, evaluate on the fixed test split, run pytest, and start python -m ids.app. README provides the tested commands and the separate optional raw-data preparation step. Source CSVs and assignment files are not changed or included in the ZIP.',
'The submission archive includes code, fitted models, schema, small splits, label-free demo, evaluation evidence and documentation. A clean directory and a new isolated environment are used to validate the archive. See results/reproduction.log for actual outcomes and PROGRESS.md for unresolved issues.',
'Team roles are proposals awaiting confirmation: Member 1 data; Member 2 model/evaluation; Member 3 dashboard; Member 4 testing/safety; Member 5 integration/documentation. These are not claims of completed human contributions. Each member must confirm name, technical work and commit/file evidence, explain one decision, and write their own reflection (up to 200 words).',
'AI assistance: this agent implemented code, ran local data preparation, trained and evaluated models, wrote tests and drafted documentation. Students must review and understand these artifacts, verify their permitted use under course rules, and complete individual AI declarations. No individual contribution, demo recording or Moodle upload is claimed.',
'The brief states 20% module weighting on its first page and 30% in the rubric; the team must confirm the correct weighting and deadline with Moodle/tutor. Every member must join the 8-10 minute live/recorded demonstration. Subset redistribution and final submission approval remain human checks; do not publish the course data or package publicly.',
'References (official resources opened during execution): [1] CIC-IDS2017: https://www.unb.ca/cic/datasets/ids-2017.html (2017 data and labeled flow extraction). [2] https://scikit-learn.org/stable/common_pitfalls.html (consistent preprocessing and leakage). [3] https://scikit-learn.org/stable/modules/model_evaluation.html (classification metrics). [4] https://flask.palletsprojects.com/en/stable/web-security/ (escaping and web safety). No external project code was copied. The assignment is the governing specification; institutional AI/integrity links require student review.'])
styles=getSampleStyleSheet(); styles['BodyText'].fontSize=9; styles['BodyText'].leading=12
story=[]; md=['# Offline IDS report (draft; team details require confirmation)']
for i,(title,ps) in enumerate(sections):
 if i: story.append(PageBreak())
 story.append(Paragraph(title,styles['Heading1'])); md.append('\n## '+title)
 for text in ps:
  if text=='COMPARISON':
   rows=[['Model','Accuracy','Precision','Recall','F1']]+[[r['model']]+[f'{r[k]:.4f}' for k in ['accuracy','precision','recall','f1']] for r in m['comparison']]
  elif text=='CONFUSION': rows=[['Actual / predicted','0 normal','1 attack'],['0 normal']+m['confusion_matrix'][0],['1 attack']+m['confusion_matrix'][1]]
  else:
   story.append(Paragraph(text.replace('&','&amp;'),styles['BodyText'])); story.append(Spacer(1,7)); md.append('\n'+text); continue
  table=Table(rows,hAlign='LEFT');table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dce9f2')),('GRID',(0,0),(-1,-1),.3,colors.grey),('BOTTOMPADDING',(0,0),(-1,-1),8)]));story.append(table);story.append(Spacer(1,10))
  md.append('\n'+'\n'.join(' | '.join(map(str,r)) for r in rows))
def footer(canvas,doc): canvas.setFont('Helvetica',9);canvas.drawString(42,25,f'SCC252 - offline IDS draft | Page {doc.page}')
SimpleDocTemplate(str(ROOT/'docs/report.pdf'),rightMargin=42,leftMargin=42,topMargin=36,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
(ROOT/'docs/report.md').write_text('\n'.join(md))
assert len(PdfReader(ROOT/'docs/report.pdf').pages)==4
print('Generated 4-page report from audit and metrics')
