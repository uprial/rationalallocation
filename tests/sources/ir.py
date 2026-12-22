"""Parse the visible Google Sheets cells only. Read-only, no execution or evaluation of source formulas."""
from lxml import html
def parse(ir,ranking):
 def cells(source):
  tree=html.fromstring(source,parser=html.HTMLParser(encoding='UTF-8'))
  return [[' '.join(c.text_content().split()) for c in row.xpath('./td')] for row in tree.xpath('//tr')]
 codes=['RU','LT','BY','DE']
 priorities={r[0]:[z.split(', ') if z!='-' else [] for z in r[1:6]] for r in cells(ranking) if len(r)==6 and r[0] in codes}
 assert set(priorities)==set(codes)
 matrix=cells(ir)
 assert any(row[:4]==codes for row in matrix)
 rows={r[0]:r[3:7] for r in matrix if len(r)>7 and r[0] and r[0]==r[7] and set(r[3:7])<={'-','+','—'}}
 assert len(rows)>=40
 exclude={c:[name for name,r in rows.items() if r[i]=='—'] for i,c in enumerate(codes)}
 aliases={'Tinkoff':'Т-Банк','Alfabank':'Альфа-Банк'}
 return dict(priority=priorities,exclude=exclude,rows=rows,banks={c:[aliases.get(s,s) for s in pri[3]] for c,pri in priorities.items()})
