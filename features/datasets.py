import os, uuid
import pandas as pd
from flask import Blueprint, render_template, request, session, redirect, flash, send_file
from common import *

bp = Blueprint("datasets", __name__, url_prefix="/datasets")
STATUS = pairs("Raw", "Cleaned", "Reviewed")

def projects_of(uid):
    return [("", "No project")] + [(p["id"], p["name"]) for p in all_("SELECT * FROM projects WHERE user_id=?", (uid,))]

def path(stored):
    return os.path.join(UPLOADS, stored)

@bp.route("/")
@login_required
def index():
    rows = search("datasets", "name", ["status", "project_id"])
    where = "" if is_admin() else " WHERE user_id=?"
    projects = all_("SELECT id,name FROM projects" + where, () if is_admin() else (session["user_id"],))
    return render_template("list.html", title="Datasets", base="/datasets", add=True, view=True, rows=rows,
        columns=["name", "rows", "cols", "missing", "duplicates", "status"],
        filters={"status": STATUS, "project_id": [(p["id"], p["name"]) for p in projects]})

@bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    choices = {"name": None, "project_id": projects_of(session["user_id"])}
    if request.method == "POST" and (d := read_form(choices)):
        file = request.files.get("file")
        if not file or not file.filename.lower().endswith(".csv"):
            flash("Choose a CSV file.", "error")
        else:
            stored = f"{uuid.uuid4()}.csv"
            file.save(path(stored))
            try:
                df = pd.read_csv(path(stored))
            except Exception:
                os.remove(path(stored))
                flash("That file could not be read as CSV.", "error")
            else:
                run("INSERT INTO datasets(user_id,project_id,name,stored,rows,cols,missing,duplicates,status) VALUES(?,?,?,?,?,?,?,?,'Raw')",
                    (session["user_id"], d["project_id"] or None, d["name"], stored, len(df), len(df.columns),
                     int(df.isnull().sum().sum()), int(df.duplicated().sum())))
                flash("Dataset analyzed and saved.", "success")
                return redirect("/datasets/")
    return render_template("form.html", title="Dataset", fields=choices, row={}, upload=True)

@bp.route("/<int:rid>/edit", methods=["GET", "POST"])
@login_required
def edit(rid):
    row = mine("datasets", rid)
    choices = {"name": None, "project_id": projects_of(row["user_id"]), "status": STATUS}
    if request.method == "POST" and (d := read_form(choices)):
        run("UPDATE datasets SET name=?,project_id=?,status=? WHERE id=?", (d["name"], d["project_id"] or None, d["status"], rid))
        flash("Dataset saved.", "success")
        return redirect("/datasets/")
    return render_template("form.html", title="Dataset", fields=choices, row=row)

@bp.route("/<int:rid>")
@login_required
def view(rid):
    row = mine("datasets", rid)
    preview, tips = "", []
    try:
        preview = pd.read_csv(path(row["stored"])).head(5).to_html(index=False, classes="table", border=0)
    except Exception:
        flash("The CSV file is missing or unreadable.", "error")
    if row["missing"]:
        tips.append("Fill or remove empty cells.")
    if row["duplicates"]:
        tips.append("Remove duplicate rows.")
    return render_template("report.html", d=row, preview=preview, tips=tips or ["No major issues found."])

@bp.post("/<int:rid>/clean")
@login_required
def clean(rid):
    row = mine("datasets", rid)
    try:
        df = pd.read_csv(path(row["stored"]))
        out = df.dropna().drop_duplicates()
        out.to_csv(path("cleaned_" + row["stored"]), index=False)
    except Exception:
        flash("Unable to clean this dataset.", "error")
        return redirect(f"/datasets/{rid}")
    run("INSERT INTO cleaning_logs(dataset_id,rows_removed) VALUES(?,?)", (rid, len(df) - len(out)))
    run("UPDATE datasets SET status='Cleaned' WHERE id=?", (rid,))
    return send_file(path("cleaned_" + row["stored"]), as_attachment=True, download_name="cleaned_dataset.csv")

@bp.post("/<int:rid>/delete")
@login_required
def delete(rid):
    row = mine("datasets", rid)
    run("DELETE FROM datasets WHERE id=?", (rid,))
    for name in (row["stored"], "cleaned_" + row["stored"]):
        if os.path.exists(path(name)):
            os.remove(path(name))
    flash("Dataset deleted.", "success")
    return redirect("/datasets/")
