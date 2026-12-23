"""Read the current requirements and questions. Older revisions live in Git."""
if __package__:
    from .exam import ROOT, read, require
else:
    from exam import ROOT, read, require

DIRECTORY = ROOT/'requirements'


def registry():
    rows = read(DIRECTORY/'registry.json')
    questions = read(DIRECTORY/'questions.json')
    topics = [r['topic'] for r in rows + questions]
    require(len(topics) == len(set(topics)), 'Повтор предмета требования или вопроса')
    require(all(r.get('kind') != 'open' and not {'until','once','replaces','body'} & r.keys() for r in rows),
            'Устаревшая или незакрытая запись в действующих требованиях')
    require(all(r['kind']=='open' and r['owner'] in ('owner','research') for r in questions),
            'Уточните, кому адресован вопрос')
    return rows, questions


def registry_records():
    rows, questions = registry()
    return [dict(r, body=r['text']) for r in rows + questions if 'id' in r]


def registry_decisions():
    rows,_ = registry()
    return [dict(r,memory=r.get('id')) for r in rows if 'origin' in r]
