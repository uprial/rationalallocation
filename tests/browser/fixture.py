"""Deterministic, offline browser tests for a buildless checkout. No listener or TLS changes."""
from pathlib import Path
from urllib.parse import urlsplit
import os

def install_fixture(context):
 if os.environ.get('RA_FIXTURE')!='1':
  return
 root=Path(__file__).resolve().parents[2]/'dist'
 def serve(route):
  req=route.request
  url=urlsplit(req.url)
  filename=url.path.lstrip('/') or 'index.html'
  path=root/filename
  if url.netloc!='127.0.0.1:3198' or req.method!='GET' or path.parent!=root or not path.is_file():
   route.abort()
   return
  route.fulfill(path=path)
 context.route('**/*',serve)
