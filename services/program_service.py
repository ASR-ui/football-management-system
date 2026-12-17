from database_.db import get_connection
from utils.validation import get_int, get_float
from models.program import Program


def add_program():
    """Add a new program (age group)."""
    conn = get_connection()
    cursor = conn.cursor()
    program_name = input("Enter program name (e.g. U10): ")
    duration = get_int("Enter duration in months: ", 1, 120)
    fees = get_float("Enter fees: ")
    p = Program(program_name, duration, fees)
    query = "insert into programs(program_name,duration,fees) values(%s,%s,%s)"
    cursor.execute(query, (p.program_name, p.duration, p.fees))
    conn.commit()
    print("Program added successfully!")
    conn.close()


def view_program():
    """Show all programs."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("select * from programs")
    for row in cursor.fetchall():
        print(row)
    conn.close()


def search_program():
    """Search a program by name."""
    conn = get_connection()
    cursor = conn.cursor()
    name = input("Enter program name to search: ")
    cursor.execute("select * from programs where program_name=%s", (name,))
    row = cursor.fetchone()
    if row:
        print(row)
    else:
        print("Program not found")
    conn.close()


def update_program():
    """Change the fees of a program."""
    conn = get_connection()
    cursor = conn.cursor()
    program_id = get_int("Enter program id: ")
    cursor.execute("select * from programs where program_id=%s", (program_id,))
    if not cursor.fetchone():
        print("Program id doesnt exist in table")
        conn.close()
        return
    fees = get_float("Enter new fees: ")
    cursor.execute("update programs set fees=%s where program_id=%s", (fees, program_id))
    conn.commit()
    print("Program updated!")
    conn.close()


def delete_program():
    """Delete a program by id."""
    conn = get_connection()
    cursor = conn.cursor()
    program_id = get_int("Enter program id to delete: ")
    try:
        cursor.execute("delete from programs where program_id=%s", (program_id,))
        conn.commit()
        print("Program deleted!")
    except Exception:
        print("Cannot delete: batches or players are using this program.")
    conn.close()