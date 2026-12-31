from flask import Blueprint, render_template, request, session, redirect, flash
from common import *

bp = Blueprint("projects", __name__, url_prefix="/projects")
CHOICES = {"name": None, "status": pairs("Active", "Completed"), "priority": pairs("Low", "Medium", "High")}

@bp.route("/")
@login_required
def index():
    return render_template("list.html", title="Projects", base="/projects", add=True,
        rows=search("projects", "name", ["status", "priority"]),
        columns=["name", "status", "priority"], filters={k: CHOICES[k] for k in ("status", "priority")})

@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:rid>/edit", methods=["GET", "POST"])
@login_required
def edit(rid=None):
    row = mine("projects", rid) if rid else {}
    if request.method == "POST" and (d := read_form(CHOICES)):
        if rid:
            run("UPDATE projects SET name=?,status=?,priority=? WHERE id=?", (*d.values(), rid))
        else:
            run("INSERT INTO projects(name,status,priority,user_id) VALUES(?,?,?,?)", (*d.values(), session["user_id"]))
        flash("Project saved.", "success")
        return redirect("/projects/")
    return render_template("form.html", title="Project", fields=CHOICES, row=row)

@bp.post("/<int:rid>/delete")
@login_required
def delete(rid):
    mine("projects", rid)
    run("DELETE FROM projects WHERE id=?", (rid,))
    flash("Project deleted.", "success")
    return redirect("/projects/")
