#!/usr/bin/env python3
"""Conjugation cards. python3 tools/karty/sborka.py tener ir …  (no verbs = every card whose forms changed or that is missing)
-> docs/verbisto/conjugation/img/<verb>-conjugation.webp (1000x1500, on the page), <verb>-conjugation.jpg (1200x1800, to save), <verb>-og.jpg (1200x630, link preview).
The forms are read from the verb's page, so the order is: kvizy.py, this, kvizy.py. otpechatki.json keeps what every card shows; kvizy.py warns when a page has moved on.
Needs Pillow and Chrome. proverka.py compares all cards with the pages."""
import hashlib,http.server,json,re,threading,subprocess,sys,os,urllib.parse,signal,tempfile
from pathlib import Path
D=os.path.dirname(os.path.abspath(__file__)); SITE=str(Path(D).parents[1]); CONJ=Path(SITE)/'docs/verbisto/conjugation'; IMG=CONJ/'img'; OTP=Path(D)/'otpechatki.json'
OG=bool(os.environ.get('OG')); Q='&og=1' if OG else ''
def otpechatok(page):
    """What the card takes from the page: the table and the meaning."""
    t=re.search(r'<table class="t1">(.*?)<tfoot',page,re.S)[1]+re.search(r'<span class="en">(.*?)</span>',page)[1]
    return hashlib.sha256(t.encode()).hexdigest()[:12]
def starye(pages):
    """{verb: html} -> verbs whose card is missing or shows something else."""
    o=json.loads(OTP.read_text()) if OTP.exists() else {}
    return [v for v,h in pages.items() if o.get(v)!=otpechatok(h) or not (IMG/f'{v}-conjugation.webp').exists()]
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(s,p):
        p=os.path.normpath(urllib.parse.unquote(p.split('?')[0]))
        for a in('/conjugation/','/fonts/'):
            if p.startswith(a): return SITE+'/docs/verbisto'+p
        return D+p
    def log_message(s,*a): pass
def server():
    h=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=h.serve_forever,daemon=True).start(); return h,f'http://127.0.0.1:{h.server_port}/karta.html'
def chrome(*a,limit=110):
    """cdp.mjs в своей группе процессов и со своей временной папкой: при ошибке, обрыве или таймауте закрывается и его Chrome, и профиль."""
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(143))
    with tempfile.TemporaryDirectory(prefix='karta-',ignore_cleanup_errors=True) as t:
        p=subprocess.Popen(['node',SITE+'/tools/cdp.mjs',*a],stdout=subprocess.DEVNULL,env={**os.environ,'TMPDIR':t},start_new_session=True)
        try:
            if p.wait(limit): raise RuntimeError(f'cdp.mjs: код {p.returncode}')
        finally:
            try: os.killpg(p.pid,signal.SIGKILL)
            except (ProcessLookupError,PermissionError): pass  # штатно: группа уже пуста
            p.wait()
if __name__=='__main__':
    from PIL import Image
    pages={p.parent.name:p.read_text(encoding='utf-8') for p in sorted(CONJ.glob('*/index.html'))}
    h,u=server(); IMG.mkdir(exist_ok=True); L=Image.LANCZOS
    with tempfile.TemporaryDirectory() as t:
        for v in sys.argv[1:] or starye(pages):
            f=f'{t}/k.png'; a=u+'?v='+urllib.parse.quote(v)
            chrome('el',a,'1000','1500',f,'#k','2','400'); im=Image.open(f).convert('RGB')
            im.resize((1000,1500),L).save(IMG/f'{v}-conjugation.webp',quality=84,method=6)
            im.resize((1200,1800),L).save(IMG/f'{v}-conjugation.jpg',quality=84,optimize=True,progressive=True)
            chrome('el',a+'&og=1','1200','630',f,'#k','1','400')
            Image.open(f).convert('RGB').save(IMG/f'{v}-og.jpg',quality=86,optimize=True,progressive=True)
            o=json.loads(OTP.read_text()) if OTP.exists() else {}
            o[v]=otpechatok(pages[v]); OTP.write_text(json.dumps(o,ensure_ascii=False,indent=0,sort_keys=True)+'\n'); print(v)
    h.shutdown()
