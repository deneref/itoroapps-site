#!/usr/bin/env python3
"""OG=1: то же для картинок ссылок. Все 108 глаголов: формы, цветные буквы, имена и лица карточки против страницы (читает своим разбором), выход за поля и наложения."""
import json,re,html,os,collections,urllib.parse,sborka
R=[];ok=False
def post(s):
    global ok; d=json.loads(s.rfile.read(int(s.headers['Content-Length']))); s.send_response(204); s.end_headers()
    if d=="konec": ok=True
    else: R.append(d)
sborka.H.do_POST=post
B=sborka.SITE+'/docs/verbisto/conjugation/'; V=[v for v in sorted(os.listdir(B)) if os.path.exists(f'{B}{v}/index.html')]
h,u=sborka.server()
try: sborka.chrome('js',u+'?vse='+urllib.parse.quote(','.join(V))+sborka.Q,'1200','1500','/dev/null','gotovo')
finally: h.shutdown()
bad=0
for d in R:
    s=open(f"{B}{d['v']}/index.html").read(); t=re.search(r'<table class="t1">(.*?)</table>',s,re.S)[1]; f=collections.defaultdict(list)
    for k,x in re.findall(r'<td data-t="(\w+)" lang="es">(.*?)</td>',t.split('<tfoot')[0]): f[k].append(html.unescape(x))
    im={k:n for k,n in re.findall(r'<th scope="col" data-t="(\w+)"><button type="button"><span>(.*?)</span>',t)}
    li=[html.unescape(x) for x in re.findall(r'<th scope="row">(.*?)</th>',t)]
    e=[]
    if sborka.OG: f={d['on']:f[d['on']]}; im={d['on']:im[d['on']]}
    if f!={k:[html.unescape(x) for x in v] for k,v in d['formy'].items()} or sum(map(len,f.values()))!=(6 if sborka.OG else 36): e.append('формы')
    if im!=d['imena']: e.append('имена времён')
    if li*(1 if sborka.OG else 3)!=d['lica']: e.append('лица')
    if html.unescape(re.search(r'<span class="en">(.*?)</span>',s)[1])!=d['en']: e.append('перевод')
    e+=d['bad']
    if e: bad+=1; print(d['v'],e[:6])
print(f'проверено {len(R)} из {len(V)}, дошло до конца: {ok}, с ошибками {bad}')
print('свет:',dict(collections.Counter(d['on'] for d in R)))
print('формы мельче 36:',sorted((d['ff'],d['v']) for d in R if d['ff']<36))
print('самые мелкие слова:',sorted((d['fs'],d['v']) for d in R)[:4],'переводы:',sorted((d['f'],d['v'],d['en']) for d in R)[:6])
assert ok and len(R)==len(V) and not bad
