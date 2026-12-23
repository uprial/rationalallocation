"""Small current view of decisions and proposals. Closed versions stay in the archive."""
import argparse
import json
import re
import subprocess
if __package__:
    from .rules import registry_records, registry_decisions
    from .exam import HERE, ROOT, read, require, normalized
else:
    from rules import registry_records, registry_decisions
    from exam import HERE, ROOT, read, require, normalized

ARCHIVE = HERE/'versions'


def choices(text, version):
    result = {}
    for line in text.splitlines():
        if not line.startswith('- **v'):
            continue
        row = re.fullmatch(r'- \*\*(v[1-9]\d*(?:\.[1-9]\d*){2,})\*\* — (.+)',line)
        require(row and row[1].startswith(f'v{version}.') and len(row[2].strip())>=10,
                'Нет расшифровки номера в '+line)
        require(row[1] not in result, 'Повтор номера '+row[1])
        result[row[1]] = row[2]
    return result


def unique(items):
    require(isinstance(items,list) and len(items)==len(set(items)), 'Повтор номера')
    return set(items)


def check_record(item, proposed, root=ROOT):
    selected = unique(item['selected'])
    known = set(proposed)
    require(selected<=known, 'Выбор без расшифровки '+str(selected-known))
    finished=[]
    for group in item['results']:
        require(group['items'] and group['status'] in {'done','declined','deferred'} and
                len(group['decision'].strip())>=12, 'Нет решения или статуса')
        require(group['status']!='done' or group['checks'], 'Нет проверки результата')
        for file in group['checks']:
            require((root/file).resolve().is_relative_to(root) and (root/file).is_file(),file)
        finished.extend(group['items'])
    handled=unique(finished)
    require(handled<=selected, 'Итог без выбора')
    rest=unique(item['unselected'])
    moved=set(item['forward'])
    deferred={i for g in item['results'] if g['status']=='deferred' for i in g['items']}
    require(not rest & (moved|selected) and moved&selected==deferred, 'Неоднозначный статус номера')
    require((moved|rest)<=known, 'Нет исходного номера')
    if item['closed']:
        require(handled==selected and known==rest|moved|selected and item.get('tests','').strip(),
                'Закрытие без результата проверки, расшифровки или статуса')
    return proposed


def versions(folder=ARCHIVE):
    docs=sorted((read(p) for p in folder.glob('v*.json')),key=lambda r:r['version'])
    require(docs and [d['version'] for d in docs]==list(range(30,30+len(docs))), 'Нарушена последовательность версий')
    require([d['closed'] for d in docs]==[True]*(len(docs)-1)+[False], 'Нужна одна открытая версия')
    names={}
    previous=None
    for d in docs:
        n=d['version']
        text=(folder/f'v{n}.md').read_text()
        definitions=choices(text,n)
        if d.get('grouped'):
            for group in d['results']:
                number,*related=group['items']
                require(definitions.get(number)==group['decision'], 'Нет общего итога '+number)
                for key in related:
                    require(key not in definitions and re.fullmatch(r'v[1-9]\d*(?:\.[1-9]\d*){2,}',key)
                            and key.split('.')[:2]==number.split('.')[:2], 'Неверный номер группы '+key)
                    definitions[key]=definitions[number]
        names[n]=check_record(d,definitions)
        for target in re.findall(r'\]\(([^)#]+)',text):
            if '://' not in target:
                require((folder/target).is_file(),target)
        for src,target in previous['forward'].items() if previous else ():
            require(target in names[n] and target==src.replace(f'v{n-1}.',f'v{n}.',1)
                    and names[n][target]==names[n-1][src],
                    'Потерян перенос '+src)
        previous=d
    current=docs[-1]
    topics=unique([t['id'] for t in current['topics']])
    for key in names[current['version']]:
        require(any(key.startswith(t+'.') for t in topics), 'Нет темы '+key)
    return current,names


def verify_decisions(rows, memory, areas, current,root=ROOT):
    subjects,wording,linked={},set(),set()
    active=[]
    records={r['id']:r for r in memory if r['kind']=='decision'}
    for d in sorted(rows,key=lambda x:x['version']):
        k,version=d['topic'],d['version']
        require(0<version<=current and d['area'] in areas and d['origin'] in ('decision','observed')
                and len(d['text'])>=10, k)
        if 'until' in d:
            require(version<d['until']<=current and not d.get('once'),k)
        if d.get('once'):
            continue
        prior=subjects.get(k)
        if prior:
            require(prior.get('until')==version,'Две редакции '+k)
            require(prior['origin']!='decision' or d['origin']=='decision','Решение заменено наблюдением '+k)
        subjects[k]=d
        if 'until' in d:
            continue
        source,_,code=d['source'].partition('#')
        require((root/source).is_file(),source)
        if code:
            require((root/source).read_text().count('**'+code+'**')==1,code)
        for file in d['tests']:
            require((root/file).is_file(),file)
        require(normalized(d['text']) not in wording,'Повтор текста '+k)
        wording.add(normalized(d['text']))
        if d.get('memory'):
            m=records.get(d['memory'])
            require(d['origin']=='decision' and m and m['topic']==k and m['id'] not in linked, 'Разошлись решения '+k)
            linked.add(m['id'])
        active.append(d)
    require(all('until' not in d for d in subjects.values()),'Нет преемника решения')
    require(linked==set(records),'Решение выпало из обзора '+str(set(records)-linked))
    return active


def working(state,number):
    if state['version']==number:
        return state
    return read(ARCHIVE/f'v{number}.json')


def committed_version():
    if not (ROOT/'.git').exists():
        return None  # pre-commit runs the prospective snapshot outside Git
    files=subprocess.check_output(['git','ls-tree','-r','--name-only','HEAD','workflow/versions/'],
                                  cwd=ROOT,text=True).splitlines()
    return max((int(m[1]) for f in files if (m:=re.fullmatch(r'workflow/versions/v(\d+)\.json',f))),default=30)


def overview(active, areas, scopes=None):
    current,names=versions()
    decisions=verify_decisions(registry_decisions(),active,areas,current['version'])
    current=working(current,committed_version() or current['version'])
    relevant=lambda d:not scopes or d['area'] in scopes
    selected=[d for d in decisions if relevant(d)]
    topics=[t for t in current['topics'] if not scopes or scopes.intersection(t['areas'])]
    return current,selected,topics,names


def main():
    if __package__:
        from .team import ROUTES, memory
    else:
        from team import ROUTES, memory
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('number',nargs='?')
    cli.add_argument('--areas',nargs='+',choices=ROUTES)
    args=cli.parse_args()
    state,rows,topics,names=overview(memory(registry_records())[0],ROUTES,set(args.areas or []))
    if args.number:
        found=False
        for index in names.values():
            for key,body in index.items():
                if key==args.number or key.startswith(args.number+'.'):
                    found=True
                    print(key,body)
        require(found,'Номер не найден')
        return
    print('Действующие решения')
    for d in sorted(rows,key=lambda x:(x['area'],x['topic'])):
        if d['origin']=='decision':
            print(f"v{d['version']}  {d['text']}")
    for d in rows:
        if d['origin']=='observed':
            print(f"Наблюдение с v{d['version']}  {d['text']}")
    print('Открыта v'+str(state['version']))
    for t in topics:
        print(t['id'],t['title'])
    for k in state['selected']:
        if any(k.startswith(t['id']+'.') for t in topics):
            print('Выбрано',k,names[state['version']][k])


def preserve(previous,current):
    for k,text in previous.items():
        require(current.get(k)==text,'Уже выданный номер изменён или потерян '+k)


def transition(git,base,paths):
    """Check history on the index snapshot, including a push from a clean clone."""
    state,names=versions()
    location='workflow/versions/'
    prior=git('ls-tree','-r','--name-only',base,location).splitlines()
    for path in prior:
        if not path.endswith('.json'):
            continue
        record=json.loads(git('show',base+':'+path))
        number=record['version']
        if record['closed']:
            require(path not in paths and path[:-5]+'.md' not in paths,'Изменён архив v'+str(number))
        else:
            require(state['version']==number+1,'До коммита закройте v'+str(number))
            before=choices(git('show',base+':'+path[:-5]+'.md'),number)
            preserve(before,names[number])
            require(set(record['selected'])<=set(read(ARCHIVE/f'v{number}.json')['selected']),
                    'Пропущен выбор владельца')


if __name__=='__main__':
    main()
