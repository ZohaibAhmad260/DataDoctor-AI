"""Run once on an empty database: python seed.py (uses Supabase if the env variables are set)"""
import pandas as pd
from werkzeug.security import generate_password_hash
from app import app
from common import *

NAMES = ["Admin", "Demo User", "Ali", "Sara", "Hamza", "Ayesha", "Bilal", "Fatima", "Usman", "Hina", "Omar", "Zara"]
TOPICS = ["Sales", "Students", "Inventory", "Orders", "Attendance", "Payroll", "Library", "Clinic", "Weather", "Survey", "Traffic", "Fees"]


def insert(sql, args):
    """Insert a row and return its id (works on both Postgres and SQLite)."""
    new_id = query(sql + " RETURNING id", args).fetchone()[0]
    if not PG_URL:
        db().commit()
    return new_id


with app.app_context():
    if all_("SELECT 1 FROM users"):
        raise SystemExit("Database already has data.")
    pw = generate_password_hash("Password123")
    ids = []
    for i, n in enumerate(NAMES):
        ids.append(insert("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                          (n, n.lower().replace(" ", "") + "@example.com", pw, "admin" if i == 0 else "user")))
    for i, t in enumerate(TOPICS):
        uid = ids[1] if i < 10 else ids[2]  # demo user owns 10 of each
        pid = insert("INSERT INTO projects(user_id,name,status,priority) VALUES(?,?,?,?)",
                     (uid, t + " analysis", ["Active", "Completed"][i % 2], ["Low", "Medium", "High"][i % 3]))
        records = [[j, f"{t} item {j}", 100 + i * j] for j in range(1, 9 + i)]
        records[2][2] = None
        records.append(records[0])
        df = pd.DataFrame(records, columns=["id", "label", "value"])
        stored = f"seed_{i}.csv"
        try:
            save_file(stored, df.to_csv(index=False).encode())
        except Exception as e:
            print(f"Could not upload {stored} (it may already exist): {e}")
        did = insert("INSERT INTO datasets(user_id,project_id,name,stored,rows,cols,missing,duplicates,status) VALUES(?,?,?,?,?,?,?,?,?)",
                     (uid, pid, t + " data", stored, len(df), 3, int(df.isnull().sum().sum()), int(df.duplicated().sum()), "Raw"))
        insert("INSERT INTO issues(user_id,dataset_id,title,severity,status) VALUES(?,?,?,?,?)",
               (uid, did, f"Empty value in {t.lower()} data", ["Low", "Medium", "High"][i % 3], ["Open", "Resolved"][i % 2]))
        out = df.dropna().drop_duplicates()
        insert("INSERT INTO cleaning_logs(dataset_id,rows_removed) VALUES(?,?)", (did, len(df) - len(out)))

print("Seeded. Logins: admin@example.com / demouser@example.com, password Password123")
