from database_.db import get_connection
from utils.validation import get_int, get_date, get_choice
from models.batch import Batch


def add_batch():
    """Add a new batch (training group)."""
    conn = get_connection()
    cursor = conn.cursor()
    batch_name = input("Enter batch name: ")
    timing = get_choice("Enter timing (Morning/Evening): ", ["Morning", "Evening"])
    start_date = get_date("Enter start date (YYYY-MM-DD): ")
    program_id = get_int("Enter program id: ")
    cursor.execute("select * from programs where program_id=%s", (program_id,))
    if not cursor.fetchone():
        print("Program id doesnt exist in table")
        conn.close()
        return
    coach_id = get_int("Enter coach id: ")
    cursor.execute("select * from coaches where coach_id=%s", (coach_id,))
    if not cursor.fetchone():
        print("Coach id doesnt exist in table")
        conn.close()
        return
    b = Batch(batch_name, timing, start_date, program_id, coach_id)
    query = "insert into batches(batch_name,timing,start_date,program_id,coach_id) values(%s,%s,%s,%s,%s)"
    cursor.execute(query, (b.batch_name, b.timing, b.start_date, b.program_id, b.coach_id))
    conn.commit()
    print("Batch added successfully!")
    conn.close()


def view_batch():
    """Show all batches with program and coach names (JOIN)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""select batch_id, batch_name, timing, program_name, coach_name
                      from batches
                      join programs on programs.program_id = batches.program_id
                      join coaches on coaches.coach_id = batches.coach_id""")
    print("ID, Batch, Timing, Program, Coach")
    for row in cursor.fetchall():
        print(row)
    conn.close()


def search_batch():
    """Search a batch by name."""
    conn = get_connection()
    cursor = conn.cursor()
    name = input("Enter batch name to search: ")
    cursor.execute("select * from batches where batch_name=%s", (name,))
    row = cursor.fetchone()
    if row:
        print(row)
    else:
        print("Batch not found")
    conn.close()


def delete_batch():
    """Delete a batch by id."""
    conn = get_connection()
    cursor = conn.cursor()
    batch_id = get_int("Enter batch id to delete: ")
    try:
        cursor.execute("delete from batches where batch_id=%s", (batch_id,))
        conn.commit()
        print("Batch deleted!")
    except Exception:
        print("Cannot delete: players are in this batch.")
    conn.close()
