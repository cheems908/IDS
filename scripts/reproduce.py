"""Verify a fresh archive extraction with a new Python environment."""
import argparse
import json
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
    def run(command,cwd):
        result=subprocess.run(command,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        log.append('$ '+' '.join(map(str,command))+'\n'+result.stdout+f'\nEXIT {result.returncode}\n')
        (ROOT/'results/reproduction.log').write_text('\n'.join(log))
        if result.returncode: raise SystemExit(result.returncode)
    import sys
    run([sys.executable,'scripts/package.py'],ROOT)
    with tempfile.TemporaryDirectory(prefix='ids-verified-') as folder:
        dest=Path(folder)
        with zipfile.ZipFile(ROOT/'dist/SCC252_IDS_submission.zip') as archive:
            archive.extractall(dest)
        assert not (dest/'dist').exists()
        run(uv_args+['venv','.venv','--python','3.11'],dest)
        python=dest/'.venv/bin/python'
        run(uv_args+['pip','install']+(['--offline'] if args.offline else [])+['--python',str(python),'-r','requirements.txt'],dest)
        for command in [['-m','ids.train'],['-m','ids.evaluate'],['-m','ids.predict','--input','data/demo/demo.csv'],['-m','pytest','-q'],['scripts/http_smoke.py'],['scripts/build_docs.py'],['scripts/package.py']]:
            run([str(python)]+command,dest)
        with zipfile.ZipFile(dest/'dist/SCC252_IDS_submission.zip') as archive:
            assert archive.testzip() is None
        log.append('PASS: fresh extraction; new virtual environment; no preexisting dist; rebuilt ZIP CRC valid. Temporary verification directory removed after success.')
    (ROOT/'results/reproduction.log').write_text('\n'.join(log))
    print(log[-1])

if __name__=='__main__': main()
