import concurrent.futures,subprocess,os
base=os.environ.get('SITE','https://rationalallocation.com/').rstrip('/')+'/'
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'dist'
def verify(f):
 data=subprocess.check_output(['curl','-fsSL','--max-time','20',base+('' if f.name=='index.html' else f.name)])
 print(f.name,len(data),data==f.read_bytes(),flush=True)
 return data==f.read_bytes()
with concurrent.futures.ThreadPoolExecutor(5) as pool:
 results=list(pool.map(verify,sorted(src.glob('*'))))
 assert all(results)
 print('OK',len(results))
