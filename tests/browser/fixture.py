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

def target(url=None):
 host=url or os.environ.get('SITE')
 if host:
  os.environ.pop('RA_FIXTURE',None)
  return host
 os.environ['RA_FIXTURE']='1'
 return 'http://127.0.0.1:3198/'

def launch(pw,engine='chromium'):
 import shutil
 binary={'chromium':'chromium','chrome':'google-chrome','edge':'microsoft-edge'}
 if engine in binary:
  return pw.chromium.launch(executable_path=os.environ.get(engine.upper()) or shutil.which(binary[engine]))
 if engine=='firefox' and os.environ.get('QA_FIREFOX'):
  return pw.firefox.launch(executable_path=os.environ['QA_FIREFOX'])
 return getattr(pw,engine).launch()

def language(page,name):
 page.select_option('#lang',name.upper())
 assert page.locator('#lang').input_value()==name.upper()

def load_form(page,url,errors=None,timeout=30000):
 if errors is not None:
  page.on('pageerror',lambda error:errors.append(str(error)))
 page.goto(url,wait_until='load',timeout=timeout)
 page.evaluate('document.fonts.ready')
