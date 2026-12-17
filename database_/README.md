# Football Academy Management System (Beginner version, with Owner / Staff login)

Same style as the IMS project: Python + MySQL, console menu.

## How to run
1. Install MySQL and Python 3.10+ (needed for `match` / `case`).
2. `pip install mysql-connector-python`
3. Open MySQL and run `database_/schema.sql` (creates the database and tables, including the new `users` table).
   If you already had the database, running it again is safe - existing data is kept.
4. In `database_/db.py` change the password if yours is not `root`.
5. `python main.py`

## Login
On the first run two accounts are created automatically:

| Username | Password   | Role  |
|----------|------------|-------|
| owner    | owner123   | owner |
| staff    | staff123   | staff |

The owner can create more staff accounts from **Users (staff accounts)** in the menu.
Passwords are typed in normal view (so they are visible on screen) and stored as SHA-256 hashes. After 3 wrong attempts the program closes.

## Who can do what

| Module     | Owner                                   | Staff                                              |
|------------|-----------------------------------------|----------------------------------------------------|
| Players    | all (add, search, view, update, delete) | all                                                |
| Fees       | all (add record, view, pay, pending)    | all                                                |
| Programs   | all                                     | add, view only                                     |
| Batches    | all                                     | add, view only                                     |
| Attendance | all                                     | mark, view, search, update (no delete, no total present, no percentage) |
| Coaches    | all                                     | no access                                          |
| Users      | add / view / delete staff accounts      | no access                                          |

The whole permission table is in one place: the `MENUS` list at the top of `main.py`.
Each option has the roles allowed to use it, e.g. `("Delete attendance", delete_attendance, OWNER)`.
To change what staff can do, change `OWNER` to `BOTH` (or the other way round) on that line.

## Folder structure
- `main.py`        - login, permission table and menus
- `database_/`     - `db.py` connection + `schema.sql` tables
- `models/`        - one class per table (just holds the data), including `user.py`
- `services/`      - the functions; `auth_service.py` handles login and staff accounts

## Use in this order
Program -> Coach -> Batch -> Player -> Attendance / Fees
(When a player is added, his fee record is created automatically from the program fees.)

## Input validation (ValueError and TypeError)
All typed values are checked by small helper functions in `utils/validation.py`.
They keep asking until the value is valid, so wrong input never crashes the program.

| Helper | Checks | Handles |
|---|---|---|
| `get_int(prompt, min, max)` | whole number in range (ids, duration) | `ValueError` for text / decimals / empty, `TypeError` |
| `get_float(prompt, min, max)` | amount in range (fees, payments); rejects nan / inf | `ValueError`, `TypeError` |
| `get_date(prompt)` | real calendar date `YYYY-MM-DD` (rejects 2026-02-30) | `ValueError`, `TypeError` |
| `get_choice(prompt, options)` | one of a fixed list (position, timing, Present/Absent) | invalid text |

As a safety net, `run_menu()` in `main.py` also catches `ValueError`, `TypeError` and MySQL errors
from any function, prints a message and returns to the menu instead of closing the program.
