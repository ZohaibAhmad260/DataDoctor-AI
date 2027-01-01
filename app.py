import os, importlib, secrets, sqlite3
from datetime import timedelta
from flask import Flask, g, render_template, request, session, redirect, url_for, flash, abort
from werkzeug.security import generate_password_hash as hash_pw, check_password_hash
from common import *

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-before-deployment")
app.permanent_session_lifetime = timedelta(days=7)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024  # Vercel rejects requests over 4.5 MB

if not PG_URL:  # Supabase tables are created once with schema_supabase.sql
    with sqlite3.connect(DB) as conn, open(os.path.join(BASE, "schema.sql")) as f:
        conn.executescript(f.read())

@app.teardown_appcontext
def close(_):
    if "db" in g:
        g.db.close()

def csrf():
    return session.setdefault("csrf", secrets.token_hex(16))
app.jinja_env.globals["csrf"] = csrf

@app.before_request
def guard():
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400)
    if "user_id" in session:  # role changes apply immediately
        user = query("SELECT name, role FROM users WHERE id=?", (session["user_id"],)).fetchone()
        if user:
            session["user_name"], session["role"] = user["name"], user["role"]
        else:
            session.clear()

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(name) < 2 or "@" not in email or len(password) < 8:
            flash("Enter a name, a valid email and a password of 8+ characters.", "error")
        else:
            try:
                run("INSERT INTO users(name,email,password) VALUES(?,?,?)", (name, email, hash_pw(password)))
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except IntegrityError:
                flash("This email is already registered.", "error")
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))
    if request.method == "POST":
        user = query("SELECT * FROM users WHERE email=?", (request.form.get("email", "").strip().lower(),)).fetchone()
        if user and check_password_hash(user["password"], request.form.get("password", "")):
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            return redirect(url_for("home"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def home():
    where = "" if is_admin() else " WHERE user_id=?"
    args = () if is_admin() else (session["user_id"],)
    one = lambda sql: query(sql + where, args).fetchone()[0]
    stats = {
        "Projects": one("SELECT COUNT(*) FROM projects"),
        "Datasets": one("SELECT COUNT(*) FROM datasets"),
        "Issues": one("SELECT COUNT(*) FROM issues"),
        "Missing values": one("SELECT COALESCE(SUM(missing),0) FROM datasets"),
        "Duplicate rows": one("SELECT COALESCE(SUM(duplicates),0) FROM datasets"),
    }
    if is_admin():
        stats["Users"] = query("SELECT COUNT(*) FROM users").fetchone()[0]
    recent = all_(f"SELECT * FROM datasets{where} ORDER BY id DESC LIMIT 5", args)
    return render_template("dashboard.html", stats=stats, recent=recent)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    uid = session["user_id"]
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        if len(name) < 2 or "@" not in email:
            flash("Enter a name and a valid email.", "error")
        else:
            try:
                run("UPDATE users SET name=?, email=? WHERE id=?", (name, email, uid))
                flash("Profile saved.", "success")
                return redirect(url_for("profile"))
            except IntegrityError:
                flash("That email is already used.", "error")
    user = query("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return render_template("profile.html", user=user)

@app.route("/users", methods=["GET", "POST"])
@login_required
def users():
    if not is_admin():
        abort(403)
    if request.method == "POST":
        uid, role = request.form.get("id", type=int), request.form.get("role")
        if uid == session["user_id"] or role not in ("user", "admin"):
            flash("That role change is not allowed.", "error")
        else:
            run("UPDATE users SET role=? WHERE id=?", (role, uid))
            flash("Role updated.", "success")
        return redirect(url_for("users"))
    return render_template("users.html", users=all_("SELECT * FROM users ORDER BY id"))

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
def error(e):
    return render_template("error.html", e=e), e.code

# each feature is one file, so each member can add theirs in their own branch
for name in ("projects", "datasets", "issues"):
    if os.path.exists(os.path.join(BASE, "features", name + ".py")):
        app.register_blueprint(importlib.import_module("features." + name).bp)

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
