"""Build a portable submission archive using an explicit allowlist."""
from pathlib import Path
import zipfile,json
root=Path(__file__).resolve().parents[1]
files=[root/n for n in ['README.md','requirements.txt','config.json','.gitignore']]
for directory in ['ids','tests','scripts','docs','artifacts','results','data']:
    files.extend(p for p in (root/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')
target=root/'dist/SCC252_IDS_submission.zip'
target.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files): z.write(p,p.relative_to(root))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert not any(n.startswith('/') or '..' in Path(n).parts or '.venv' in Path(n).parts or 'pcap_ISCX.csv' in n for n in z.namelist())
print(f'{target.name}: {len(files)} files, {target.stat().st_size} bytes; CRC and paths PASS')
