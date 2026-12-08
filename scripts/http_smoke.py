"""Exercise a real local HTTP server, then stop it."""
import sys, threading, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from werkzeug.serving import make_server
from ids.app import create_app
for demo,expected in [('data/demo/demo.csv',200),('tests/fixtures/missing.csv',400)]:
    server=make_server('127.0.0.1',0,create_app({'demo':demo}))
    t=threading.Thread(target=server.serve_forever);t.start()
    try:
        try: response=urllib.request.urlopen(f'http://127.0.0.1:{server.server_port}/')
        except urllib.error.HTTPError as e: response=e
        body=response.read().decode(); assert response.code==expected
        assert ('Total:' if expected==200 else 'Input rejected') in body
        print(demo,response.code,'PASS')
    finally: server.shutdown();t.join();server.server_close()
