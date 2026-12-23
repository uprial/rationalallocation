"""Research queue and paired comparison. Nothing written to the public catalogue."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse
import difflib

if __package__:
    from .research import rows, distinct
else:
    from research import rows, distinct

ROOT=Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(Path(path).read_text(),object_pairs_hook=distinct)


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def records(path):
    seen=set()
    with path.open() as f:
        for line in f:
            row=json.loads(line,object_pairs_hook=distinct)
            if row['id'] in seen:
                raise ValueError('Повтор анкеты '+row['id'])
            seen.add(row['id'])
            yield row


def classify(r):
    # A decision by our engine is not in itself proof of a legal prohibition.
    if r['stop'] in ('restricted','permit','tax','cross','passport','us'):
        return 'policy'
    if r['stop']:
        return 'unresolved'
    return 'critical' if r['critical'] else 'resilient'


def watch(old,new,failed=False):
    events=[]
    if failed:
        events.append(dict(type='test-failure',action='Воспроизвести сбой и найти действующую редакцию источника'))
    for entry in new.get('errors',[]):
        events.append(dict(type='evidence-failure',detail=entry))
    for k,item in old.get('sources',{}).items():
        fresh=new.get('sources',{}).get(k)
        label='missing' if not fresh else 'changed' if any(
            item.get(f)!=fresh.get(f) for f in ('url','query','sha256','visibleMainSHA256')) else None
        if label:
            events.append(dict(type=label,key=k,url=item['url'],updated=(fresh or {}).get('url'),
                action='Найти актуальную редакцию на сайте '+str(urlparse(item['url']).hostname)+
                ', сверить условия и исключения, при исчезновении найти официальный адрес замены.'))
    return events


def catalogues(paths):
    matches=[]
    discovery=[]
    for path in dict.fromkeys(paths):
        source=load(path)
        matches.extend(source['matches'])
        if source.get('discovery'):
            group={k:source[k] for k in ('adapter','documents','checked')}
            group['candidates']=source['discovery']
            if group not in discovery:
                discovery.append(group)
    return matches,discovery


def catalogue(extra):
    # Prioritise evidence for the same class. Never elevate a playlist, a quote,
    # an excluded entity or even a listing to an account-level permission.
    index=defaultdict(list)
    for item in [*rows('matches'),*extra]:
        if item.get('active') is False:
            continue
        key=item['isin']
        if not key:
            continue
        lead={k:None if item.get(k)=='' else item.get(k) for k in ('broker','source','product_id','broker_symbol','broker_venue',
             'broker_ccy','match','dealer_exclusions','effective_from','order_note')}
        if lead not in index[key]:
            index[key].append(lead)
    return index


def candidate_index():
    refs={r['source']:r['url'] for r in rows('sources')}
    prospects=[]
    for r in rows('international-candidates'):
        if r['enabled']:
            continue
        prospects.append(dict(channel=r['channel'],broker=r['broker'],countries=r['addressList'],
            passports=r['passports'],scope=r['scope'],reason=r['reason'],
            documents={k:refs.get(v,v) for k,v in r['references'].items()}))
    return prospects


def candidates(prospects,country,ids):
    # Absence of a published limitation is not positive evidence.
    return [p['channel'] for p in prospects if (country in p['countries'] or
            not p['countries'] and set(ids).intersection(p['passports']))
            and (not p['passports'] or set(ids).intersection(p['passports']))]


def queue(dataset,extra=(),monthly=False):
    facts=defaultdict(set)
    samples={}
    stats=Counter()
    models=[]
    prospects=candidate_index()
    index=catalogue(extra)
    targets={r['slide']:r['percentByISIN'] for r in load(ROOT/'data/rial/model-portfolios.json')}
    reasons=Counter()
    affected=Counter()
    def note(key,r):
        facts[key].add(r['id'])
        samples.setdefault(key,r)
    for r in dataset:
        ident=r['id']
        c=r['country']
        kind=classify(r)
        if ident.startswith('pair/'):
            stats[kind]+=1
            if r['stop']:
                reasons[r['stop']]+=1
        else:
            stats['additional']+=1
        if r.get('commonFailures') and ident.startswith('pair/'):
            stats['shared_failure']+=1
        if r.get('slide'):
            models.append({k:r.get(k) for k in ('id','stop','gap','currency','total','options')})
        if kind=='policy':
            note(('rule',c,r['stop']),r)
            continue
        if kind=='unresolved':
            note(('no-plan',c,r['stop']),r)
            continue
        for k in r['critical']:
            note(('backup',c,k),r)
            if ident.startswith('pair/'):
                affected[k]+=1
        for k in r['unknown']:
            note(('fee',k,''),r)
        for option in r['options']:
            if not (option['unknown'] or r['unknown']) and option['total']<r['total']['total']:
                note(('cost',c,option['broker']),r)
            if option['gap'] is not None and option['gap']<r['gap']:
                note(('model',c,option['broker']),r)
        for a,b in r['common']+r['futureCommon']+r['commonFailures']:
            note(('custody',a,b),r)
        for alt in r['substitutes']:
            for a,b in alt['shared']+alt['within']:
                note(('custody',a,b),r)
    ordered=sorted(facts,key=lambda key:(-len(facts[key]),key))
    tasks=[]
    for key in ordered:
        kind,subject,other=key
        r=samples[key]
        countries=sorted({ident.split('/')[1] for ident in facts[key] if ident.startswith('pair/')})
        isins=sorted({z[2] for z in r.get('orders',[]) if z[2]})
        if r.get('slide'):
            isins=sorted(set(isins)|set(targets[r['slide']]))
        action={
         'rule':'Сверить основание и исключения. Отдельно записать правило проекта и документированный запрет.',
         'no-plan':'Установить причину остановки. Найти юрлицо, допустимый счёт и полный набор покупок.',
         'backup':'Подтвердить замену без указанного брокера и проверить общий депозитарий.',
         'custody':'Уточнить цепочку хранения в договорах обоих юрлиц.',
         'fee':'Найти тариф юрлица и счёта, отдельно проверить минимумы, лимиты и период.',
         'cost':'Сверить полную стоимость альтернативы и возможную потерю диверсификации.',
         'model':'Сравнить веса с той же моделью Rial, учесть класс, состав и стоимость.'}[kind]
        tasks.append(dict(fact=list(key),count=len(facts[key]),sample=r['id'],countries=countries,
             action=action,leads=candidates(prospects,r['country'],r['citizens']),
             same_isin={k:index.get(k,[]) for k in isins},
             profiles=sorted(facts[key])))
    selected=[t for t in tasks if t['fact'][0]!='rule'][:5]
    common=stats.pop('shared_failure',0)
    return dict(shared_failure=common,matrix=dict(stats),stops=dict(reasons),dependent=dict(affected),models=models,
        first_plan=[t['fact'] for t in tasks if t['fact'][0]=='no-plan'],
        top=[t['fact'] for t in selected],tasks=tasks,candidates=prospects,
        research_only=True,monthly=monthly,
        search=(['Новые лицензированные брокеры и банки вне каталога','Новые ETF, биржи и обычные фонды',
         'Новые документы площадок, регуляторов и депозитариев'] if monthly else []))


def compare(before,after):
    old={x['id']:x for x in before}
    changes=[]
    counts=Counter()
    for b in after:
        key=b['id']
        a=old.pop(key,None)
        if not a or any(a.get(k)!=b.get(k) for k in ('country','citizens','currency','slide','input')):
            raise ValueError('Несопоставимые анкеты '+key)
        if a==b:
            counts['same']+=1
            continue
        tags=[]
        if a['stop'] or b['stop']:
            tags.append('new' if not b['stop'] else 'lost' if not a['stop'] else 'reason')
        else:
            if a['critical'] and not b['critical']: tags.append('backup-gained')
            if b['critical'] and not a['critical']: tags.append('backup-lost')
            if any(a[k]!=b[k] for k in ('common','futureCommon','independent','commonFailures')): tags.append('custody')
            if a['accounts']!=b['accounts'] or a['futureAccounts']!=b['futureAccounts']: tags.append('accounts')
            if a['orders']!=b['orders'] or a['future']!=b['future']: tags.append('orders')
            if a['gap']!=b['gap']: tags.append('model')
            if a['unknown']!=b['unknown']: tags.append('uncertainty')
            if a['total']['total']!=b['total']['total']:
                tags.append('higher' if b['total']['total']>a['total']['total'] else 'lower')
            if a['substitutes']!=b['substitutes'] or a['options']!=b['options']: tags.append('alternatives')
        counts.update(tags or ['detail'])
        changes.append(dict(id=key,tags=tags,before=a,after=b))
    if old or not counts:
        raise ValueError('Неполная пара расчётов')
    return dict(counts=dict(counts),changed=len(changes),changes=changes)


def tariff_patch(ratefile):
    doc=load(ratefile)
    if not doc.get('changes'):
        raise ValueError('Нет изменения ставки')
    file='data/portfolios/fees.json'
    source=(ROOT/file).read_text()
    table=load(ROOT/file)
    for change in doc['changes']:
        keys=change['path'].split('.')
        if keys[0]!='brokers' or keys[2] not in ('trade','fx','account','custody'):
            raise ValueError('Область вне тарифа')
        target=table
        for k in keys[:-1]:
            target=target[k]
        if target[keys[-1]]!=change['before']:
            raise ValueError('Тариф уже изменился')
        target[keys[-1]]=change['after']
    updated=json.dumps(table,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    return ''.join(difflib.unified_diff(source.splitlines(True),updated.splitlines(True),'a/'+file,'b/'+file))


def snapshot(dist,path,mode,fees=None):
    cmd=['node',str(ROOT/'scripts/study.cjs'),str(dist.resolve()),str(path),mode]
    subprocess.run(cmd+([str(fees)] if fees else []),check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['weekly','monthly','event','compare'])
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--focus',action='store_true',help='Короткий прогон без мировой матрицы')
    parser.add_argument('--catalog',type=Path,action='append',default=[])
    parser.add_argument('--old-sources',type=Path)
    parser.add_argument('--sources',type=Path)
    parser.add_argument('--failed',action='store_true')
    parser.add_argument('--baseline',type=Path,default=ROOT/'dist')
    choice=parser.add_mutually_exclusive_group()
    choice.add_argument('--candidate',type=Path)
    choice.add_argument('--fees',type=Path)
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        parser.error('Нужна новая папка для результатов')
    mode='focus' if args.focus else 'world'
    if args.mode=='event' and not (args.failed or args.sources):
        parser.error('Нужен отчёт сверки или сигнал сбоя')
    events=watch(load(args.old_sources) if args.old_sources else {},
                 load(args.sources) if args.sources else {},args.failed)
    save(out/'events.json',events)
    if args.mode=='event' and not events:
        print('Изменений источников и сбоев не обнаружено')
        return
    if args.mode=='compare' and not (args.candidate or args.fees):
        parser.error('Для сравнения нужна сборка или изменение тарифа')
    if args.candidate or args.fees:
        snapshot(args.baseline,out/'before.jsonl',mode)
        snapshot(args.candidate or args.baseline,out/'after.jsonl',mode,args.fees)
        diff=compare(records(out/'before.jsonl'),records(out/'after.jsonl'))
        save(out/'comparison.json',diff)
        for tag in ('lost','backup-lost'):
            affected=[x['id'] for x in diff['changes'] if tag in x['tags']]
            if affected:
                events.append(dict(type=tag,profiles=affected))
        save(out/'events.json',events)
        print('Изменения',diff['counts'])
        if args.fees:
            (out/'proposal.patch').write_text(tariff_patch(args.fees))
        if args.mode=='compare':
            return
    else:
        snapshot(args.baseline,out/'before.jsonl',mode)
    extra,discovery=catalogues(args.catalog)
    if discovery:
        save(out/'discovery.json',dict(research_only=True,groups=discovery))
    report=queue(records(out/'before.jsonl'),extra,args.mode=='monthly')
    report['scope']=mode
    report['events']=events
    save(out/'queue.json',report)
    print('Матрица',report['matrix'],'Приоритеты',report['top'])
    print('Полные данные',out)


if __name__=='__main__':
    main()
