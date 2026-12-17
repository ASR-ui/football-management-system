# FAMS web: the page connected to your MySQL backend

`server.py` and `static/index.html` were added to your project. Your console files (`main.py`, `services/`, `models/`,
`utils/`, `database_/`) are not changed, and the console app and the web page use the same `football_academy` database
and the same accounts (SHA-256 password hashes).

## How the connection works
`static/index.html` (the page)  ->  `/api/...` requests  ->  `server.py` (Flask)  ->  MySQL (`database_/schema.sql` tables)

- The page never talks to MySQL directly. Every button calls an `/api/...` address on `server.py`.
- `server.py` checks the owner/staff permissions, the validation rules and the delete rules again, then runs the SQL.
- The tables, columns and rules are the ones in your `database_/schema.sql` and `services/*.py`.

## Run it on your computer
1. Install Python 3.10+ and MySQL, and start MySQL.
2. `pip install -r requirements.txt`
3. If your MySQL password is not `root`, set `FAMS_DB_PASSWORD` (same value as in `database_/db.py`).
   Windows PowerShell: `$env:FAMS_DB_PASSWORD="your-password"`   Mac/Linux: `export FAMS_DB_PASSWORD=your-password`
4. From this folder run: `python server.py`
5. Open http://127.0.0.1:5000 and log in with `owner` / `owner123` (or `staff` / `staff123`), then change the passwords
   with the Password button.

The first start creates the database and tables if they are missing, so you do not have to run `schema.sql` by hand.

## Put it online later
See `DEPLOY.md`.

## Files added
- `server.py`      the web backend (all `/api/...` routes)
- `static/index.html`  the page
- `requirements.txt`   `pip install -r requirements.txt`
- `DEPLOY.md`, `WEB.md`, `.gitignore`
