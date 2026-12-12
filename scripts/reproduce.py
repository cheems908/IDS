"""Verify a fresh archive extraction with a new Python environment."""
import argparse
import os
import sys
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--cache-dir')
    args=parser.parse_args()
    uv=shutil.which('uv')
    if not uv: raise SystemExit('uv is required for isolated reproduction')
    uv_args=[uv]+(['--cache-dir',args.cache_dir] if args.cache_dir else [])
    log=[]
    paths = {str(sys.executable): "python", uv: "uv", str(ROOT): "<project>", str(Path.home()): "<home>"}
    def run(command,cwd):
        result=subprocess.run(command,cwd=cwd,text=True,encoding="utf-8",env=dict(os.environ, PYTHONUTF8="1"),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        entry='$ '+' '.join(map(str,command))+'\n'+result.stdout+f'\nEXIT {result.returncode}\n'
        for path in sorted(paths, key=len, reverse=True):
            entry=entry.replace(path, paths[path])
        log.append(entry)
        (ROOT/'results/reproduction.log').write_text('\n'.join(log), encoding='utf-8')
        if result.returncode: raise SystemExit(result.returncode)
    run([sys.executable,'scripts/package.py'],ROOT)
    with tempfile.TemporaryDirectory(prefix='ids-verified-') as folder:
        dest=Path(folder)
        paths[folder]="<extracted>"
        with zipfile.ZipFile(ROOT/'dist/SCC252_IDS_submission.zip') as archive:
            archive.extractall(dest)
        assert not (dest/'dist').exists()
        run(uv_args+['venv','.venv','--python','3.11'],dest)
        python=dest/('.venv/Scripts/python.exe' if os.name == 'nt' else '.venv/bin/python')
        run(uv_args+['pip','install']+(['--offline'] if args.offline else [])+['--python',str(python),'-r','requirements.txt'],dest)
        for command in [['-m','ids.train'],['-m','ids.compare_models'],['-m','ids.evaluate'],['-m','ids.predict','--input','data/demo/demo.csv'],['-m','pytest','-q','-W','error'],['scripts/http_smoke.py'],['scripts/build_docs.py'],['scripts/package.py']]:
            run([str(python)]+command,dest)
        with zipfile.ZipFile(dest/'dist/SCC252_IDS_submission.zip') as archive:
            assert archive.testzip() is None
        log.append('PASS: fresh extraction; new virtual environment; no preexisting dist; rebuilt ZIP CRC valid. Temporary verification directory removed after success.')
    (ROOT/'results/reproduction.log').write_text('\n'.join(log), encoding='utf-8')
    print(log[-1])

if __name__=='__main__': main()
