"""Run once on a fresh database: python seed.py"""
import pandas as pd, os
from werkzeug.security import generate_password_hash
from app import app
from common import *

NAMES = ["Admin", "Demo User", "Ali", "Sara", "Hamza", "Ayesha", "Bilal", "Fatima", "Usman", "Hina", "Omar", "Zara"]
TOPICS = ["Sales", "Students", "Inventory", "Orders", "Attendance", "Payroll", "Library", "Clinic", "Weather", "Survey", "Traffic", "Fees"]

with app.app_context():
    if all_("SELECT 1 FROM users"):
        raise SystemExit("Database already has data.")
    pw = generate_password_hash("Password123")
    for i, n in enumerate(NAMES):
        run("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
            (n, n.lower().replace(" ", "") + "@example.com", pw, "admin" if i == 0 else "user"))
    for i, t in enumerate(TOPICS):
        uid = 2 if i < 10 else 3  # demo user owns 10 of each
        pid = run("INSERT INTO projects(user_id,name,status,priority) VALUES(?,?,?,?)",
            (uid, t + " analysis", ["Active", "Completed"][i % 2], ["Low", "Medium", "High"][i % 3])).lastrowid
        records = [[j, f"{t} item {j}", 100 + i * j] for j in range(1, 9 + i)]
        records[2][2] = None
        records.append(records[0])
        df = pd.DataFrame(records, columns=["id", "label", "value"])
        stored = f"seed_{i}.csv"
        df.to_csv(os.path.join(UPLOADS, stored), index=False)
        did = run("INSERT INTO datasets(user_id,project_id,name,stored,rows,cols,missing,duplicates,status) VALUES(?,?,?,?,?,?,?,?,?)",
            (uid, pid, t + " data", stored, len(df), 3, int(df.isnull().sum().sum()), int(df.duplicated().sum()), "Raw")).lastrowid
        run("INSERT INTO issues(user_id,dataset_id,title,severity,status) VALUES(?,?,?,?,?)",
            (uid, did, f"Empty value in {t.lower()} data", ["Low", "Medium", "High"][i % 3], ["Open", "Resolved"][i % 2]))
        out = df.dropna().drop_duplicates()
        run("INSERT INTO cleaning_logs(dataset_id,rows_removed) VALUES(?,?)", (did, len(df) - len(out)))
print("Seeded. Logins: admin@example.com / demouser@example.com, password Password123")
