# DataDoctor AI
Data cleaning and analysis web app (Flask + SQLite).

## Run
    python -m venv venv
    venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
    pip install -r requirements.txt
    python seed.py
    python app.py
Open http://127.0.0.1:5000

Demo logins (password `Password123`): `admin@example.com`, `demouser@example.com`

## Roles
- user: manages only their own projects, datasets and issues
- admin: sees and manages all records, changes user roles

## Who did what
| Member | Core feature | Branch |
|---|---|---|
| [Name 1] | Projects (`features/projects.py`) | feature/projects |
| [Name 2] | Datasets (`features/datasets.py`) | feature/datasets |
| [Name 3] | Issues (`features/issues.py`) | feature/issues |

Shared (auth, profile, dashboard, templates): [names]
