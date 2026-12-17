from database_.db import get_connection
from utils.validation import get_int, get_date
from models.coach import Coach


def add_coach():
    """Add a new coach."""
    conn = get_connection()
    cursor = conn.cursor()
    coach_name = input("Enter coach name: ")
    mobile = input("Enter mobile number: ")
    if len(mobile) != 10 or not mobile.isdigit():
        print("Mobile number should be 10 digits only")
        conn.close()
        return
    email = input("Enter email: ")
    if "@" not in email or "." not in email:
        print("Invalid email address")
        conn.close()
        return
    specialization = input("Enter specialization (e.g. Goalkeeping): ")
    joining_date = get_date("Enter joining date (YYYY-MM-DD): ")
    c = Coach(coach_name, mobile, email, specialization, joining_date)
    query = "insert into coaches(coach_name,mobile,email,specialization,joining_date) values(%s,%s,%s,%s,%s)"
    cursor.execute(query, (c.coach_name, c.mobile, c.email, c.specialization, c.joining_date))
    conn.commit()
    print("Coach added successfully!")
    conn.close()


def view_coach():
    """Show all coaches."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("select * from coaches")
    for row in cursor.fetchall():
        print(row)
    conn.close()


def search_coach():
    """Search coaches by name."""
    conn = get_connection()
    cursor = conn.cursor()
    name = input("Enter coach name to search: ")
    cursor.execute("select * from coaches where coach_name like %s", ("%" + name + "%",))
    rows = cursor.fetchall()
    if len(rows) == 0:
        print("Coach not found")
    for row in rows:
        print(row)
    conn.close()


def delete_coach():
    """Delete a coach by id."""
    conn = get_connection()
    cursor = conn.cursor()
    coach_id = get_int("Enter coach id to delete: ")
    try:
        cursor.execute("delete from coaches where coach_id=%s", (coach_id,))
        conn.commit()
        print("Coach deleted!")
    except Exception:
        print("Cannot delete: this coach is assigned to a batch.")
    conn.close()
