"""Verify the original posters against Rial's post, without importing new wording."""
from web_fetch import public_document
import hashlib, json, os, subprocess
from pathlib import Path
from lxml import html
root=Path(__file__).resolve().parent
ref=json.loads((root.parent/'fixtures'/'tier0.json').read_text())
def fetch(url):
 return public_document(['curl','-fsSL','--proto','=https','--proto-redir','=https','--retry','2','--max-time','35',url])
def compare():
 doc=html.fromstring(fetch(ref['post']))
 entries=doc.xpath('//article[contains(concat(" ", normalize-space(@class), " ")," post ")]')
 assert len(entries)==1 and entries[0].xpath('.//a[@href="/user/rial/"]')
 refs=entries[0].xpath('.//img/@src')
 for image in ref['originals']:
  assert image['source'] in refs
  body=fetch(image['source'])
  assert hashlib.sha256(body).hexdigest()==image['sha256']
  assert (root.parents[1]/'assets/rial'/image['file']).read_bytes()==body
 if os.environ.get('QA_OUT'):
  (Path(os.environ['QA_OUT'])/'brochure-source.json').write_text(json.dumps({k:ref[k] for k in ['post','originals']},indent=2))
 print('Rial post 430, both original images match')
try:compare()
except AssertionError:
 print('\033[1;31m🔴 ПРОИЗОШЛО СТРАШНОЕ! Брошюра тир-0 расходится с источником. Спросить владельца, что делать.\033[0m')
 raise
