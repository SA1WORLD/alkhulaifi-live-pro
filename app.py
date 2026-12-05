import os,json,hmac,urllib.request
from flask import Flask,request,jsonify,send_from_directory
app=Flask(__name__,static_folder='static',static_url_path='/static')
@app.get('/')
def home(): return app.send_static_file('index.html')
@app.get('/sw.js')
def sw(): return send_from_directory('static','sw.js',mimetype='application/javascript')
@app.get('/api/matches')
def matches():
    token=os.getenv('FOOTBALL_DATA_TOKEN')
    if not token: return jsonify(matches=[],notice='لم يتم ربط مزود بيانات المباريات بعد')
    from datetime import date,timedelta
    d=request.args.get('date',date.today().isoformat())
    try:
        date.fromisoformat(d)
        req=urllib.request.Request('https://api.football-data.org/v4/matches?dateFrom='+d+'&dateTo='+d,headers={'X-Auth-Token':token})
        with urllib.request.urlopen(req,timeout=12) as r: data=json.load(r)
        return jsonify(matches=data.get('matches',[]))
    except Exception: return jsonify(matches=[],notice='تعذر الاتصال بمزود البيانات'),503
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
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT','8000')))
