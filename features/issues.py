from flask import Blueprint, render_template, request, session, redirect, flash
from common import *

bp = Blueprint("issues", __name__, url_prefix="/issues")
SEVERITY, STATUS = pairs("Low", "Medium", "High"), pairs("Open", "Resolved")

@bp.route("/")
@login_required
def index():
    return render_template("list.html", title="Issues", base="/issues", add=True,
        rows=search("issues", "title", ["severity", "status"]),
        columns=["title", "severity", "status"], filters={"severity": SEVERITY, "status": STATUS})

@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:rid>/edit", methods=["GET", "POST"])
@login_required
def edit(rid=None):
    row = mine("issues", rid) if rid else {}
    # a record stays with its owner, even when an admin edits it
    if rid:
        owned = all_("SELECT * FROM datasets WHERE user_id=?", (row["user_id"],))
    else:
        owned = all_("SELECT * FROM datasets WHERE user_id=?", (session["user_id"],))
    choices = {"title": None, "dataset_id": [(d["id"], d["name"]) for d in owned], "severity": SEVERITY, "status": STATUS}
    if request.method == "POST" and (d := read_form(choices)):
        if rid:
            run("UPDATE issues SET title=?,dataset_id=?,severity=?,status=? WHERE id=?", (*d.values(), rid))
        else:
            run("INSERT INTO issues(title,dataset_id,severity,status,user_id) VALUES(?,?,?,?,?)", (*d.values(), session["user_id"]))
        flash("Issue saved.", "success")
        return redirect("/issues/")
    return render_template("form.html", title="Issue", fields=choices, row=row)

@bp.post("/<int:rid>/delete")
@login_required
def delete(rid):
    mine("issues", rid)
    run("DELETE FROM issues WHERE id=?", (rid,))
    flash("Issue deleted.", "success")
    return redirect("/issues/")
