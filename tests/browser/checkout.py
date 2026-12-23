"""Enter synthetic answers through the form. Never read application state."""
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
from playwright.sync_api import sync_playwright
from fixture import install_fixture, launch, load_form
from rendered import check, exclude, expected, observation
from scenarios import eu, group_cases


world=json.loads((Path(__file__).resolve().parent.parent/'fixtures/access-world.json').read_text())

def verify(case, view):
    c, p, mode, _ = case
    if p in ('RU', 'BY') and mode in ('basic', 'permit-temporary', 'permit-permanent'):
        ok = c in eu or c in ('US', 'AU', 'NZ', 'GB', 'CA', 'AE', 'QA', 'CH')
        if p=='RU' and c in [*world['ibLLC'],*world['ibPrincipal'],'NO','IS','LI']:ok=True
        assert bool(view['orders']) == ok, (case, view['stop'])
    if not view['stop'] and mode not in ('836', '840', '846'):
        assert view['mix'] == [80, 17.5, 2.5]


def run(opts):
    if '--live' in opts:
        os.environ.pop('RA_FIXTURE', None)
        entries = Path(__file__).resolve().parents[2] / 'src/templates/entries.json'
        site = os.environ.get('SITE') or json.loads(entries.read_text())['origin']
    else:
        os.environ['RA_FIXTURE'] = '1'
        site = 'http://127.0.0.1:3198/'
    groups, jobs = group_cases(opts)
    out = Path(os.environ['QA_OUT']) if os.environ.get('QA_OUT') else None
    plans = expected([answers for answers, _ in jobs])
    results, errors, js = {}, [], []
    complete = passed = 0
    with sync_playwright() as pw:
        browser = launch(pw)
        ctx = browser.new_context(viewport=dict(width=390, height=844), locale='ru-RU', is_mobile=True, has_touch=True)
        install_fixture(ctx)
        pg = ctx.new_page()
        pg.set_default_timeout(3900)
        load_form(pg,site,js)
        for i, ((answers, labels), plan) in enumerate(zip(jobs, plans, strict=True)):
            try:
                view = check(pg, answers, plan)
                if labels[0][1][2] == 'change':
                    exclude(pg, view)
                observed = observation(view)
                for group, case in labels:
                    verify(case, view)
                    c, p, mode, h = case
                    results[group, case] = dict(c=c, p=p, mode=mode, h=h, **plan, observed=observed)
                complete += bool(view['orders'])
                passed += 1
                if i % 50 == 0:
                    print(i, labels[0][1], flush=True)
            except Exception as exc:
                print(labels, str(exc)[:460], flush=True)
                errors.append(labels)
                if out:
                    (out / 'error.txt').write_text(traceback.format_exc())
                if len(errors) >= 4:
                    break
                pg.reload(timeout=30000)
        browser.close()
    if out:
        for group, cases in groups.items():
            rows = [results[group, key] for key, _ in cases if (group, key) in results]
            (out / (group + '.json')).write_text(json.dumps(rows, ensure_ascii=False))
        (out / 'checkout-errors.json').write_text(json.dumps([errors, js], ensure_ascii=False))
    print('UI profiles', len(jobs), 'passed', passed, 'plans', complete, 'stops', passed - complete,
          'checks', len(results), errors, js[:2])
    assert len(results) == sum(map(len, groups.values()))
    assert passed == len(jobs) and not errors and not js


if __name__ == '__main__':
    run(sys.argv[1:])
