import os,json,hmac,urllib.request
from flask import Flask,request,jsonify,send_from_directory
app=Flask(__name__,static_folder='static',static_url_path='/static')
@app.get('/')
def home(): return app.send_static_file('index.html')
@app.get('/match/<int:mid>')
def match_page(mid): return app.send_static_file('index.html')
@app.get('/sw.js')
def sw(): return send_from_directory('static','sw.js',mimetype='application/javascript')
@app.get('/api/matches')
def matches():
    from datetime import date,timedelta
    try: d=date.fromisoformat(request.args.get('date',datetime.now(ZoneInfo('Asia/Riyadh')).date().isoformat()))
    except ValueError: return jsonify(error='تاريخ غير صالح'),400
    result=provider('matches?dateFrom='+str(d-timedelta(days=1))+'&dateTo='+str(d+timedelta(days=1)))
    if isinstance(result,tuple): return result
    data=result.get_json(); items=[m for m in data.get('matches',[]) if datetime.fromisoformat(m['utcDate'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Riyadh')).date()==d]
    with metadata_db() as c:
        channels=dict(c.execute('SELECT match_id, channel FROM match_metadata'))
    for m in items:
        m['channel']=channels.get(m['id'],''); m['bein1']=is_bein1(m['channel']) and bool(os.getenv('BEIN_1_URL'))
    return jsonify(matches=items)
import sqlite3
from functools import wraps
from urllib.parse import urlsplit
DB=os.getenv('DATABASE_PATH','sources.db')
def db():
    c=sqlite3.connect(DB)
    c.execute('CREATE TABLE IF NOT EXISTS sources (id INTEGER PRIMARY KEY, name TEXT, url TEXT, type TEXT, mode TEXT, match_id TEXT)')
    return c

def admin(f):
    @wraps(f)
    def wrapped(*a,**kw):
        secret=os.getenv('ADMIN_PASSWORD','')
        if not secret or not hmac.compare_digest(request.headers.get('Authorization','').encode(),('Bearer '+secret).encode()):
            return jsonify(error='غير مصرح'),401
        return f(*a,**kw)
    return wrapped
@app.get('/api/sources')
def sources():
    with db() as c:
        c.row_factory=sqlite3.Row
        rows=[dict(r) for r in c.execute('SELECT * FROM sources')]
    return jsonify(rows)
@app.post('/api/sources')
@admin
def add_source():
    d=request.get_json(silent=True) or {}
    if not isinstance(d,dict): return jsonify(error='بيانات غير صالحة'),400
    name,url,typ,mode,mid=[str(d.get(k,'' )).strip() for k in ('name','url','type','mode','match_id')]
    try: u=urlsplit(url)
    except ValueError: return jsonify(error='رابط غير صالح'),400
    if not name or len(name)>120 or len(url)>2048 or u.scheme!='https' or not u.hostname or u.username or typ not in ('free','paid') or mode not in ('external','hls','mp4') or (typ=='paid' and mode!='external') or (mid and not mid.isdigit()): return jsonify(error='بيانات غير صالحة'),400
    with db() as c: c.execute('INSERT INTO sources(name,url,type,mode,match_id) VALUES(?,?,?,?,?)',(name,url,typ,mode,mid))
    return jsonify(ok=True),201
@app.delete('/api/sources/<int:id>')
@admin
def delete_source(id):
    with db() as c: c.execute('DELETE FROM sources WHERE id=?',(id,))
    return jsonify(ok=True)
from datetime import datetime
from zoneinfo import ZoneInfo
from time import monotonic
from threading import Lock
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session
import secrets
app.secret_key=os.getenv('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=bool(os.getenv('RENDER')),MAX_CONTENT_LENGTH=16384)
cache={}; lock=Lock()
def provider(path):
    token=os.getenv('FOOTBALL_DATA_TOKEN')
    if not token: return jsonify(error='مفتاح البيانات غير مضاف'),503
    with lock:
        now=monotonic()
        if path in cache and now-cache[path][0]<60: return jsonify(cache[path][1])
        try:
            req=urllib.request.Request('https://api.football-data.org/v4/'+path,headers={'X-Auth-Token':token})
            with urllib.request.urlopen(req,timeout=10) as r: data=json.load(r)
            if len(cache)>200: cache.clear()
            cache[path]=(now,data); return jsonify(data)
        except Exception: return jsonify(error='البيانات غير متاحة لدى المزود أو الباقة الحالية'),503
@app.get('/api/football/<kind>/<code>')
def football(kind,code):
    if kind=='match' and code.isdigit(): return provider('matches/'+code)
    if kind in ('standings','scorers') and code in ('PL','PD','BL1','SA','FL1','CL','PPL','DED','BSA','ELC'): return provider('competitions/'+code+'/'+kind)
    return jsonify(error='طلب غير صالح'),400

def usersdb():
    c=db(); c.execute('CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, password TEXT NOT NULL, plan TEXT DEFAULT "free")'); return c
@app.post('/api/account/<action>')
def account(action):
    if request.headers.get('Origin') and request.headers['Origin'].split('://')[-1]!=request.host: return jsonify(error='طلب غير مصرح'),403
    if action=='logout': session.clear(); return jsonify(ok=True)
    d=request.get_json(silent=True) or {}; email=str(d.get('email','')).strip().lower(); pw=str(d.get('password',''))
    if '@' not in email or len(email)>254 or not 10<=len(pw)<=128: return jsonify(error='تحقق من البريد وكلمة المرور (10 أحرف على الأقل)'),400
    with usersdb() as c:
        if action=='register':
            try: c.execute('INSERT INTO users(email,password) VALUES(?,?)',(email,generate_password_hash(pw)))
            except sqlite3.IntegrityError: return jsonify(error='تعذر التسجيل'),409
        elif action=='login':
            row=c.execute('SELECT password FROM users WHERE email=?',(email,)).fetchone()
            if not row or not check_password_hash(row[0],pw): return jsonify(error='بيانات الدخول غير صحيحة'),401
        else: return jsonify(error='طلب غير صالح'),400
    session.clear(); session['email']=email; return jsonify(ok=True)
@app.get('/api/account')
def me():
    with usersdb() as c: row=c.execute('SELECT email,plan FROM users WHERE email=?',(session.get('email',''),)).fetchone()
    return jsonify(email=row[0],plan=row[1]) if row else jsonify(email=None)
@app.get('/api/admin/users')
@admin
def users():
    with usersdb() as c: return jsonify([dict(email=r[0],plan=r[1]) for r in c.execute('SELECT email,plan FROM users LIMIT 500')])
@app.post('/api/admin/plan')
@admin
def plan():
    d=request.get_json(silent=True) or {}
    if d.get('plan') not in ('free','premium'): return jsonify(error='خطة غير صالحة'),400
    with usersdb() as c: c.execute('UPDATE users SET plan=? WHERE email=?',(d.get('plan'),d.get('email')))
    return jsonify(ok=True)
@app.after_request
def headers(r):
    r.headers['X-Content-Type-Options']='nosniff'; r.headers['X-Frame-Options']='DENY'; r.headers['Referrer-Policy']='strict-origin-when-cross-origin'
    if request.path.startswith('/api/'): r.headers['Cache-Control']='no-store'
    return r
def metadata_db():
    c=db(); c.execute('CREATE TABLE IF NOT EXISTS match_metadata (match_id INTEGER PRIMARY KEY, venue TEXT, channel TEXT, commentator TEXT)'); return c
@app.get('/api/match-info/<int:mid>')
def match_info(mid):
    with metadata_db() as c:
        c.row_factory=sqlite3.Row
        row=c.execute('SELECT * FROM match_metadata WHERE match_id=?',(mid,)).fetchone()
    data=dict(row) if row else {}
    data["bein1"]=is_bein1(data.get("channel")) and bool(os.getenv("BEIN_1_URL"))
    return jsonify(data)
@app.post('/api/match-info/<int:mid>')
@admin
def save_match_info(mid):
    d=request.get_json(silent=True)
    if not isinstance(d,dict): return jsonify(error='بيانات غير صالحة'),400
    values=[str(d.get(k,'')).strip() for k in ('venue','channel','commentator')]
    if any(len(v)>200 for v in values): return jsonify(error='النص طويل'),400
    with metadata_db() as c: c.execute('INSERT OR REPLACE INTO match_metadata VALUES(?,?,?,?)',(mid,*values))
    return jsonify(ok=True)
import re
from urllib.parse import urljoin

def is_bein1(channel):
    return bool(re.fullmatch(r'bein(?:sports?)?1(?:hd)?', re.sub(r'[^a-z0-9]', '', (channel or '').lower().replace('١','1'))))

@app.get('/api/bein1/<int:mid>')
def bein1(mid):
    with metadata_db() as c:
        row=c.execute('SELECT channel FROM match_metadata WHERE match_id=?',(mid,)).fetchone()
    if not row or not is_bein1(row[0]): return jsonify(error='القناة غير مرتبطة بالمباراة'),404
    url=os.getenv('BEIN_1_URL','').strip()
    if urlsplit(url).scheme!='https': return jsonify(error='مصدر البث غير مضبوط'),503
    try:
        if urlsplit(url).path.lower().endswith('.m3u'):
            with urllib.request.urlopen(url,timeout=8) as r:
                body=r.read(2_000_001).decode('utf-8-sig'); base=r.geturl()
            if len(body)>2_000_000: raise ValueError()
            selected=False; found=None
            for line in body.splitlines():
                line=line.strip()
                if line.startswith('#EXTINF:'):
                    selected=is_bein1(line.rsplit(',',1)[-1])
                elif line and not line.startswith('#'):
                    if selected: found=urljoin(base,line); break
                    selected=False
            if not found or urlsplit(found).scheme!='https': return jsonify(error='لم يتم العثور على قناة beIN SPORTS 1 في القائمة'),404
            url=found
        return jsonify(name='beIN SPORTS 1',mode='hls',url=url)
    except Exception: return jsonify(error='تعذر قراءة مصدر البث'),503

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT','8000')))
