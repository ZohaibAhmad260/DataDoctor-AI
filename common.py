import os, sqlite3, secrets
from functools import wraps
from flask import g, session, redirect, url_for, abort, request, flash

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = "/tmp" if os.environ.get("VERCEL") else BASE
DB = os.path.join(DATA, "datadoctor_v2.db")
UPLOADS = os.path.join(DATA, "uploads")
os.makedirs(UPLOADS, exist_ok=True)

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def run(sql, args=()):
    cur = db().execute(sql, args)
    db().commit()
    return cur

def all_(sql, args=()):
    return db().execute(sql, args).fetchall()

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
    row = db().execute(f"SELECT * FROM {table} WHERE id=?", (rid,)).fetchone()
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
