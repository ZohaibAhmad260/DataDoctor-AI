import os, sqlite3, secrets
import requests, psycopg2
from psycopg2.extras import DictCursor
from functools import wraps
from flask import g, session, redirect, url_for, abort, request, flash

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = "/tmp" if os.environ.get("VERCEL") else BASE
DB = os.path.join(DATA, "datadoctor_v2.db")
UPLOADS = os.path.join(DATA, "uploads")
os.makedirs(UPLOADS, exist_ok=True)

# Supabase is used when these are set; otherwise SQLite and a local folder (for local work)
PG_URL = os.environ.get("DATABASE_URL")
SB_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SB_KEY = os.environ.get("SUPABASE_KEY", "").strip()
BUCKET = "datasets"
IntegrityError = (sqlite3.IntegrityError, psycopg2.IntegrityError)

def db():
    if "db" not in g:
        if PG_URL:
            g.db = psycopg2.connect(PG_URL, cursor_factory=DictCursor)
            g.db.autocommit = True
        else:
            g.db = sqlite3.connect(DB)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def query(sql, args=()):
    if PG_URL:
        cur = db().cursor()
        cur.execute(sql.replace("?", "%s").replace(" LIKE ", " ILIKE "), args)
        return cur
    return db().execute(sql, args)

def run(sql, args=()):
    cur = query(sql, args)
    if not PG_URL:
        db().commit()
    return cur

def all_(sql, args=()):
    return query(sql, args).fetchall()

def storage(method, name, **kw):
    headers = {"apikey": SB_KEY, "Authorization": f"Bearer {SB_KEY}", **kw.pop("headers", {})}
    r = requests.request(method, f"{SB_URL}/storage/v1/object/{BUCKET}/{name}", headers=headers, timeout=20, **kw)
    r.raise_for_status()
    return r

def save_file(name, data):
    if SB_URL:
        storage("POST", name, data=data, headers={"Content-Type": "text/csv"})
    else:
        with open(os.path.join(UPLOADS, name), "wb") as f:
            f.write(data)

def load_file(name):
    if SB_URL:
        return storage("GET", name).content
    with open(os.path.join(UPLOADS, name), "rb") as f:
        return f.read()

def delete_file(name):
    if SB_URL:
        storage("DELETE", name)
    elif os.path.exists(os.path.join(UPLOADS, name)):
        os.remove(os.path.join(UPLOADS, name))

def is_admin():
    return session.get("role") == "admin"

def login_required(view):
    @wraps(view)
    def wrapped(*a, **k):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*a, **k)
    return wrapped

def mine(table, rid):
    """Return a row only if this user may access it."""
    row = query(f"SELECT * FROM {table} WHERE id=?", (rid,)).fetchone()
    if row is None:
        abort(404)
    if not is_admin() and row["user_id"] != session["user_id"]:
        abort(403)
    return row

def search(table, column, filters):
    where, args = [], []
    if not is_admin():
        where.append("user_id=?"); args.append(session["user_id"])
    q = request.args.get("q", "").strip()
    if q:
        where.append(f"{column} LIKE ?"); args.append(f"%{q}%")
    for name in filters:
        value = request.args.get(name, "")
        if value:
            where.append(f"{name}=?"); args.append(value)
    clause = " WHERE " + " AND ".join(where) if where else ""
    return all_(f"SELECT * FROM {table}{clause} ORDER BY id DESC", args)

def read_form(choices):
    """Validate: first field is the name/title, the rest must be allowed choices."""
    data = {k: request.form.get(k, "").strip() for k in choices}
    for key, allowed in choices.items():
        if allowed is None:
            if not 2 <= len(data[key]) <= 100:
                flash(f"{key.title()} must be 2 to 100 characters.", "error"); return None
        elif data[key] not in [str(v) for v, _ in allowed]:
            flash(f"Choose a valid {key.replace('_id', '')}.", "error"); return None
    return data

def pairs(*values):
    return [(v, v) for v in values]
