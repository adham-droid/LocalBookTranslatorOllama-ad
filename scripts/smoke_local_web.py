"""Fork modification 2026-12-08; GPL-3.0. Local HTTP smoke test without model."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError, URLError

def smoke(root):
    root=Path(root).resolve()
    env=os.environ.copy()
    env.update(BOOK_TRANSLATOR_ENABLE_CLOUD="0",BOOK_TRANSLATOR_WORKSPACE="preview-smoke",BOOK_TRANSLATOR_PREVIEW="1",PYTHONUTF8="1")
    env.pop("DEEPSEEK_API_KEY",None)
    base="http://127.0.0.1:18761"
    opener=build_opener(ProxyHandler({}))
    process=subprocess.Popen([sys.executable,"-m","uvicorn","web.app:app","--host","127.0.0.1","--port","18761"],cwd=root,env=env)
    def get(path):
        with opener.open(base+path,timeout=5) as response:
            if response.status!=200: raise RuntimeError("Unexpected response")
            return response.read()
    try:
        for _ in range(60):
            if process.poll() is not None: raise RuntimeError("Server exited")
            try:
                get("/api/config")
                break
            except (URLError,TimeoutError): time.sleep(.5)
        else: raise RuntimeError("Server unavailable")
        for path in ("/","/projects","/diagnostics","/review","/book-builder","/config-editor","/static/app.js"):
            if not get(path): raise RuntimeError("Empty route "+path)
        if json.loads(get("/api/diagnostics"))["cloud_enabled"]:
            raise RuntimeError("Cloud enabled unexpectedly")
        try:
            opener.open(Request(base+"/api/config",headers={"Origin":"https://example.invalid"}),timeout=5).close()
            raise RuntimeError("Foreign origin accepted")
        except HTTPError as exc:
            if exc.code!=403: raise
        return {"status":"passed","cloud_enabled":False,"foreign_origin_rejected":True,"real_ollama_test":False}
    finally:
        if process.poll() is None:
            process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

if __name__=="__main__":
    result=smoke(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result)
