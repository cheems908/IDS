"""Build four report pages from verified experiment artifacts."""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import joblib
import pandas as pd
from pypdf import PdfReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from ids.schema import ROOT
from ids.prepare_data import sha
from ids.evaluation_plots import NAMES


def report_sections(root):
    def read(p): return json.loads((root / p).read_text())
    audit = read('results/data_audit.json')
    metrics = read('results/metrics.json')
    metadata = read('artifacts/run_metadata.json')
    # Fail explicitly on stale model/data/schema instead of publishing mixed runs.
    for path, expected in metadata['hashes'].items():
        if sha(root / path) != expected: raise ValueError(f'Stale experiment artifact: {path}')
    predictions = pd.read_csv(root / 'results/predictions.csv')
    test = pd.read_csv(root / 'data/processed/test.csv')
    manifest = pd.read_csv(root / 'data/processed/manifest.csv')
    manifest = manifest.loc[manifest.split == 'test'].reset_index(drop=True)
    if len(predictions) != len(manifest) or not predictions.actual.equals(test.label):
        raise ValueError('Test predictions and manifest do not match')
    from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score
    if confusion_matrix(predictions.actual, predictions.model, labels=[0,1]).tolist() != metrics['confusion_matrix']:
        raise ValueError('Confusion matrix disagrees with predictions')
    if sorted(row['model'] for row in metrics['comparison']) != sorted(NAMES):
        raise ValueError('Expected each of the three classifiers exactly once')
    features = test.drop(columns='label')
    for row in metrics['comparison']:
        name = row['model']
        estimator = joblib.load(root / 'artifacts' / f'{name}.joblib')
        if not (estimator.predict(features) == predictions[name].to_numpy()).all():
            raise ValueError(f'Stale predictions for {name}. Run python -m ids.evaluate again.')
        if row['precision_undefined'] != (predictions[name].sum() == 0):
            raise ValueError(f'Incorrect precision flag for {name}')
        for key, f in [('accuracy',accuracy_score),('precision',precision_score),('recall',recall_score),('f1',f1_score)]:
            kwargs = {} if key == 'accuracy' else {'zero_division':0}
            if abs(row[key] - f(predictions.actual, predictions[row['model']], **kwargs)) > 1e-12:
                raise ValueError('Metrics disagree with predictions')
    forest = joblib.load(root / 'artifacts/model.joblib').steps[-1][1]
    if forest.random_state != metadata['config']['seed']: raise ValueError('Model seed and metadata disagree')
    config = audit.get('preparation_config', metadata['config'])
    raw_labels = {}
    for f in audit['files']:
        for label, n in f['original_labels'].items(): raw_labels[label] = raw_labels.get(label, 0) + n
    classes = sorted(set(raw_labels) | set(audit['clean_labels']))
    class_table = [['Original label','Raw','Clean','Train','Test']] + [
        [label, raw_labels.get(label,0), audit['clean_labels'].get(label,0), audit['train']['original_labels'].get(label,0), audit['test']['original_labels'].get(label,0)] for label in classes]
    removed_invalid = sum(f['invalid_rows'] for f in audit['files'])
    removed_negative = sum(f['negative_rows'] for f in audit['files'])
    removed_constraints = sum(f.get('constraint_rows',0) for f in audit['files'])
    counts = [['Stage','Rows']] + [[name,value] for name,value in [
        ('Raw',sum(f['raw_rows'] for f in audit['files'])),('Invalid numeric rows removed',removed_invalid),
        ('Negative physical values removed',removed_negative),('Additional range/integer violations removed',removed_constraints),
        ('Conflicting-label group rows removed',audit['conflicting_rows_removed']),('Duplicate feature rows removed',audit['duplicate_rows_removed']),
        ('Clean candidates',audit['clean_rows']),('Sampled',audit['sample_actual'])]]
    errors = [['Test record','Actual type','Predicted','Source CSV line']]
    for i in predictions.index[predictions.actual != predictions.model][:8]:
        r = manifest.iloc[i]
        errors.append([int(i+1),r.original_label,int(predictions.model[i]),int(r.source_row)])
    if len(errors)==1: errors.append(['No errors','-','-','-'])
    diagnostics = [['Original test label','Support','Predicted attack']]
    for label in sorted(manifest.original_label.unique()):
        mask = manifest.original_label == label
        diagnostics.append([label,int(mask.sum()),int(predictions.loc[mask,'model'].sum())])
    cm = metrics['confusion_matrix']
    comparison = [['Model', 'Accuracy', 'Precision', 'Recall', 'F1']]
    for row in metrics['comparison']:
        values = ['Undefined' if k == 'precision' and row['precision_undefined'] else f'{row[k]:.2%}'
                  for k in ('accuracy', 'precision', 'recall', 'f1')]
        comparison.append([NAMES[row['model']], *values])
    train_labels = pd.read_csv(root / 'data/processed/train.csv', usecols=['label']).label
    majority = int(train_labels.mode().iloc[0])
    if not predictions.baseline.eq(majority).all():
        raise ValueError('Baseline predictions do not match the training majority')
    majority_name = 'normal' if majority == 0 else 'attack'
    majority_count = int(train_labels.eq(majority).sum())
    (tn, fp), (fn, tp) = cm
    missed = manifest.loc[(predictions.actual == 1) & (predictions.model == 0), 'original_label']
    missed_types = ', '.join(f'{label} ({n})' for label, n in missed.value_counts().items())
    missed_note = f' Missed attacks by type: {missed_types}.' if missed_types else ''
    if len(missed) > 1 and missed.nunique() == 1:
        missed_note = f' All {len(missed)} missed attacks were labelled {missed.iloc[0]}.'
    precision_note = (
        f'The baseline predicts no attacks, so precision has a zero denominator (0/0). '
        f'It misses all {fn+tp:,} attacks. Recall and F1 are both zero. '
        'The machine-readable results store zero for undefined precision and flag it explicitly.'
        if majority == 0 else 'The baseline flags every record, including all normal records.'
    )
    bot = manifest.original_label=='Bot'
    bot_text = f'Bot detections are {int(predictions.loc[bot,"model"].sum())}/{int(bot.sum())}.' if bot.any() else 'There are no Bot test records in this run.'
    return [
        ('1. Data and reproducible preparation',[
            'This binary offline IDS uses saved CIC-IDS2017 Friday DDoS, PortScan and Morning flow CSVs [1]. BENIGN is 0; every attack is 1. It does not capture or block network traffic. Raw file hashes and per-file counts are recorded in results/data_audit.json.',
            counts, class_table,
            f'Preparation seed {config["seed"]} requested {config["sample_size"]:,} records and selected {audit["sample_actual"]:,}; test fraction {config["test_size"]:.0%}. Split sizes are {audit["train"]["rows"]:,} train and {audit["test"]["rows"]:,} test. Both stages stratify by original attack label. Full feature rows are deduplicated before sampling and no identical feature row crosses the split.',
            'Raw headers are checked before normalization. Equal duplicated Fwd Header Length columns are verified and merged; unequal duplicates stop preparation. Labels, provenance and explicit flow identities are excluded from X. Destination port remains a service feature. Counts and ports use shared fixed physical constraints; means and rates are not forced to integers. Initialization-window fields permit the -1 unavailable sentinel. Other negative timing measurements are audited and retained.',
            'No reliable flow association key is available: stratification cannot prevent related flows across splits. The manifest maps test order to source file, original CSV line and original label; none are model features.'
        ]),
        ('2. Models and test results',[
            f'The majority baseline always predicts {majority_name}, the most frequent training class ({majority_count:,} of {len(train_labels):,}). It ignores the features. We chose a random forest because trees can capture interactions between flow measurements without scaling. We kept the default {forest.n_estimators} trees, fixed random_state={forest.random_state} for repeatability and used n_jobs={forest.n_jobs} for parallel fitting.',
            'The forest removes constant columns. An additional logistic regression model uses standardized features. Both pipelines fit preprocessing only on training rows, including within each validation fold [2]. All three models predict the same held-out rows with their default decision rules. No test data were used to tune settings.',
            f'Comparison on {len(predictions):,} test records. Attack (1) is the positive class [3].',
            comparison,
            precision_note,
            'Random forest confusion matrix. Rows show the actual class and columns show the prediction.',
            [['Actual / predicted','0 normal','1 attack'],['0 normal']+cm[0],['1 attack']+cm[1]],
            f'The forest raised {fp} false alarms among {tn+fp:,} normal records ({fp/(tn+fp):.2%}). Reviewing these benign flows takes time away from real incidents. It missed {fn} of {fn+tp:,} attacks ({fn/(fn+tp):.2%}), so those records would not appear in the alert list.{missed_note}',
            errors,
            'The table lists up to eight forest errors by test record number (starting at 1). See results/error_analysis.json for the full list. The labels identify the errors but do not explain their causes.'
        ]),
        ('3. Dashboard, validation and limits',[
            f'The fixed demo contains {audit["demo"]["rows"]} test-derived records saved without labels or provenance. Flask calls the shared predict_file and persisted pipeline, showing total, predicted normal, predicted attack and a searchable, paginated list of alerts. Predictions are not confirmed incidents.',
            'CSV is parsed once with strict quoting and exact row width, preventing pandas from shifting an over-wide row into an index. Validation rejects empty inputs, duplicate/missing/extra columns, nonnumeric/nonfinite values, invalid ports and noninteger/negative packet or flag counts. Valid reordered columns are restored to schema order. Preparation and inference share the same field rules and -1 window exception.',
            'The page rejects invalid input with HTTP 400 and a readable message. Users may select a local CSV within the 8 MiB request limit. The server processes it locally and accepts no client-specified server paths. Binding is 127.0.0.1, debug is off, and requests never train. Jinja escapes rendered values [4].',
            'Regression tests cover row-width/quoting failures, range boundaries and sentinel exceptions, real model inference, column reordering, new-process reload, train/test separation, independently computed metrics, fresh extraction without dist, and alternate training seed report generation. An independent [0,1,1] stub verifies total 3, normal 1, attack 2 and alerts 2 and 3. Results and commands are in results/test_record.md and pytest.xml.',
            'Random forest predictions by original test label. For BENIGN, the last column counts false alarms.',
            diagnostics,
            f'Limitation 1: 2017 traffic and only three Friday files give limited attack coverage. {bot_text} Rare-attack support is small; strong aggregate performance can obscure misses.',
            'Limitation 2: exact deduplication does not isolate sessions, hosts or time periods. Correlated flows may remain across splits. A future authorized evaluation needs reliable group keys and independent data, rather than additional tuning on this test set.'
        ]),
        ('4. Reproduction and team handover',[
            'README describes a Python 3.11 virtual environment and exact dependencies. Packaged small splits suffice for training, evaluation, inference and tests. Optional full preparation needs the three original CSVs. Raw data and the assignment stay unchanged. Models, schema and input hashes are linked by run_metadata.json.',
            'scripts/package.py creates dist when missing, uses an explicit directory allowlist, excludes originals/environment/caches and checks archive CRC and paths. The fresh-extraction test rebuilds the ZIP without a preexisting dist directory. See results/reproduction.log for isolated-environment command outcomes and PROGRESS.md for current evidence and limitations.',
            'The team must confirm actual names and technical contributions. Suggested responsibilities below are assignments for review, not claims that students completed them:',
            [['Member (confirm name)','Suggested review area','Evidence required'],['1','Data and cleaning','Actual file/commit/issue'],['2','Model and evaluation','Actual file/commit/issue'],['3','Dashboard','Actual file/commit/issue'],['4','Tests and input safety','Actual file/commit/issue'],['5','Integration and documentation','Actual file/commit/issue']],
            'Each member must write an individual statement of at most 200 words, explain a decision and their learning, and complete a separate AI declaration. Templates are supplied. Codex generated and revised code/tests/documentation and executed local experiments; students must review and understand the work. Personal reflection and human contribution are not inferred.',
            'The team must rehearse and record an 8-10 minute demo with all five members, follow tutor submission instructions, and verify the Moodle upload. The brief conflicts on module weighting (20% versus 30%) and omits a specific deadline; confirm both. Public GitHub push was explicitly authorized by the user; course approval and data redistribution conditions remain student responsibilities.',
            'References: [1] CIC-IDS2017 dataset, https://www.unb.ca/cic/datasets/ids-2017.html. [2] scikit-learn common pitfalls, https://scikit-learn.org/stable/common_pitfalls.html. [3] Model evaluation, https://scikit-learn.org/stable/modules/model_evaluation.html. [4] Flask security, https://flask.palletsprojects.com/en/stable/web-security/. Official references were consulted in the initial implementation. Review the institutional AI/integrity resources in the assignment. No external project code was copied.'
        ])]


def build(root=ROOT):
    styles=getSampleStyleSheet()
    styles['BodyText'].fontSize=9; styles['BodyText'].leading=12
    story=[]; markdown=['# Offline IDS report', '\nTechnical results generated from artifacts; named human contributions await confirmation.']
    for i,(title,parts) in enumerate(report_sections(root)):
        if i: story.append(PageBreak())
        story.append(Paragraph(title,styles['Heading1'])); markdown.append('\n## '+title+'\n')
        for part in parts:
            if isinstance(part,str):
                story.extend([Paragraph(escape(part),styles['BodyText']),Spacer(1,7)])
                markdown.append(part+'\n')
            else:
                cells=[[Paragraph(escape(str(v)),styles['BodyText']) for v in row] for row in part]
                width=510/len(part[0]); table=Table(cells,colWidths=[width]*len(part[0]),hAlign='LEFT',repeatRows=1)
                table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dce9f2')),('GRID',(0,0),(-1,-1),.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
                story.extend([table,Spacer(1,8)])
                markdown.append('| '+' | '.join(map(str,part[0]))+' |\n| '+' | '.join(['---']*len(part[0]))+' |')
                markdown.extend('| '+' | '.join(map(str,row))+' |' for row in part[1:]); markdown.append('')
    def footer(canvas,doc):
        canvas.setFont('Helvetica',9); canvas.drawString(42,25,f'SCC252 - offline IDS | Page {doc.page}')
    target=root/'docs/report.pdf'
    SimpleDocTemplate(str(target),rightMargin=42,leftMargin=42,topMargin=36,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
    (root/'docs/report.md').write_text('\n'.join(markdown))
    pages=len(PdfReader(target).pages)
    if pages!=4: raise ValueError(f'Expected 4 report pages; got {pages}')
    print(f'Generated {pages}-page report from verified run artifacts')

if __name__=='__main__': build()
