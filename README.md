# DataDoctor AI
Data cleaning and analysis web app built with Flask.

**Live app:** [PASTE_YOUR_MAIN_VERCEL_LINK](https://data-doctor-hpdss0nae-zohaib-projects2.vercel.app/)

## Tech
- Hosting: Vercel
- Database and file storage: Supabase
- Local development: SQLite

## Run locally
```
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python seed.py
python app.py
```
Open http://127.0.0.1:5000

## Deploy
1. Run `schema_supabase.sql` in the Supabase SQL Editor.
2. Create a private storage bucket named `datasets`.
3. Import the repo into Vercel and add `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY` and `SECRET_KEY`.

## Demo logins
Password: `Password123`
- Admin: `admin@example.com`
- User: `demouser@example.com`

## Roles
- **User:** manages only their own projects, datasets and issues
- **Admin:** sees and manages all records, changes user roles

## Who did what
| Member | Core feature | Branch |
|---|---|---|
| Zohaib Ahmad | Projects (`features/projects.py`) | `feature/projects` |
| Chaudhry Bajwa | Datasets (`features/datasets.py`) | `feature/datasets` |
| Mohid | Issues (`features/issues.py`) | `feature/issues` |

Shared (auth, profile, dashboard, templates): Zohaib Ahmad, Chaudhry Bajwa, Mohid
