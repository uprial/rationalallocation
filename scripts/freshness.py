"""Check research changes and publication eligibility independently of the build clock."""
import argparse
import copy
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
META = 'workflow/freshness.json'
FEES = 'data/portfolios/fees.json'
RATES = 'data/housing/rates.json'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(path):
    raw=path.read_bytes()
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()


def read(path):
    return json.loads((ROOT/path).read_text())


def current(when, limit, today):
    return 0 <= (today-date.fromisoformat(when)).days <= limit


def inventory(meta, root=ROOT):
    data=root/'data'
    sources={p.name:blob(p) for p in (data/'research').glob('*.json')}
    known=meta['evidence']
    require(set(sources)==set(known),'Изменился состав исследовательских данных')
    limits={'access':7,'terms':30}
    require(meta['groups'].keys()==limits.keys(),'Неизвестный срок сверки')
    files=[]
    for group,record in meta['groups'].items():
        require(record['days']==limits[group],group)
        files.extend(record['files'])
    mutable={p.relative_to(data).as_posix() for p in data.glob('*/*')
             if p.suffix in ('.js','.json') and p.parent.name not in ('rial','research','questionnaires')
             and (p.parent.name!='portfolios' or p.suffix=='.json')}
    require(set(files)==mutable and len(files)==len(mutable),'Проверить перечень справочников')
    for key,ref in known.items():
        require(ref['blob']==sources[key],f'Не разобраны новые сведения {key}')
        require(ref['target'] in files and (data/ref['target']).is_file(),key)
    for entry in meta['changes']:
        require(entry['file'] in known and entry['target'] in files,'Нет рабочего адресата')
        require(entry['status'] in {'applied','same','outside'},'Факт остался в исследовании')
        require(len(entry['reason'].strip())>=15 and entry['source'].startswith('https://'),'Нет обоснования')
        if entry['status']!='outside':
            require(blob(data/entry['target'])==entry['result'],'Итог интеграции изменился')
    return sources


def transition(previous, meta, changed):
    for name,row in meta['evidence'].items():
        if row==previous['evidence'].get(name):
            continue
        records=[item for item in meta['changes'] if item['file']==name and item['input']==row['blob']]
        require(records,'Не указано влияние '+name)
        for item in records:
            if item['status']=='applied':
                require('data/'+item['target'] in changed,'Подтверждённое изменение осталось вне сборки')
            else:
                require(item['status'] in ('same','outside'),'Нет решения '+name)
    require(set(previous['evidence'])<=set(meta['evidence']),'Пропала исследовательская база')


def verified(meta, receipts, today):
    # A full check of the source and applicability, bound to these exact bytes.
    for name,group in meta['groups'].items():
        for path in group['files']:
            item=receipts.get(path,{})
            require(item.get('result')=='confirmed' and item.get('method')=='primary'
                    and item.get('source','').startswith('https://')
                    and item.get('blob')==blob(ROOT/'data'/path)
                    and current(item['date'],group['days'],today),
                    'Нужна актуальная сверка '+path)


def number(n):
    return type(n) in (float,int) and math.isfinite(n) and n>0


def period(value, today, daily=False):
    require(isinstance(value,str) and len(value)==(10 if daily else 7),'Неверный период')
    stamp=date.fromisoformat(value if daily else value+'-01')
    require(stamp<=today,'Период из будущего')


def numeric(path, before, after, today):
    """Project permissible leaves onto the base and compare the entire remaining document."""
    require(path in (RATES,FEES),'Вне списка разрешённых чисел')
    result=copy.deepcopy(before)
    def replace(src,dest,key):
        x=src[key]
        require(number(x),'Не число или неверный знак')
        dest[key]=x
    def advance(source,old,k,changed,daily=False):
        if changed or source[k]!=old[k]:
            period(source[k],today,daily)
            require(changed and source[k]>old[k],'Повтор или подмена даты')
            old[k]=source[k]
    if path==FEES:
        for section,key,table in [('fx','period','rates'),('usClose','asOf','funds')]:
            src=after[section]
            dest=result[section]
            advance(src,dest,key,src[table]!=dest[table],section=='usClose')
            for code,quote in dest[table].items():
                if section=='fx':
                    replace(src[table],dest[table],code)
                else:
                    replace(src[table][code],quote,'usd')
        require(after['fx']['rates'][before['fx']['base']]==1,'Единица валюты')
    else:
        for bank,old in result.items():
            src=after[bank]
            advance(src,old,'period',old['markets']!=src['markets'],len(old['period'])==10)
            for country,pair in old['markets'].items():
                replace(src['markets'][country],pair,1)
                require(pair[1]<100,'Ставка в процентах')
    canon=lambda x:json.dumps(x,sort_keys=True,allow_nan=False)
    require(canon(before)!=canon(after) and canon(result)==canon(after),'Нарушена область числовой правки')


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()


def audit(base, auto=False):
    previous=json.loads(git('show',base+':'+META))
    paths=set(git('diff','--no-renames','--name-only',base,'--').splitlines())
    transition(previous,read(META),paths)
    if auto:
        require(paths and paths<={RATES,FEES},'Посторонняя правка в автоматическом выпуске')
        require(not git('ls-files','--others','--exclude-standard'),'Есть неизвестные файлы')
        for path in paths:
            numeric(path,json.loads(git('show',base+':'+path)),read(path),date.today())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base')
    parser.add_argument('--auto',action='store_true')
    parser.add_argument('--receipts',type=Path)
    args=parser.parse_args()
    meta=read(META)
    inventory(meta)
    require(not args.auto or (args.base and args.receipts),'Нужны опубликованная база и свежие свидетельства')
    if args.base:
        audit(args.base,args.auto)
    if args.receipts:
        verified(meta,json.loads(args.receipts.read_text()),date.today())
    print('Проверены исследования и условия выпуска')
