from database_.db import get_connection
from utils.validation import get_int, get_date, get_choice
from models.attendance import Attendance


def mark_attendance():
    """Mark attendance of one player for one day."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    cursor.execute("select * from players where player_id=%s", (player_id,))
    if not cursor.fetchone():
        print("Player id doesnt exist in table")
        conn.close()
        return
    batch_id = get_int("Enter batch id: ")
    cursor.execute("select *from batches where batch_id=%s",(batch_id,))
    if not cursor.fetchone():
        print("batch id doesnt exist in table")
        conn.close()
        return
    attendance_date = get_date("Enter date (YYYY-MM-DD): ")
    status = get_choice("Present / Absent ? ", ["Present", "Absent"])
    a = Attendance(player_id, batch_id, attendance_date, status)
    query = "insert into attendance(player_id,batch_id,attendance_date,status) values(%s,%s,%s,%s)"
    cursor.execute(query, (a.player_id, a.batch_id, a.attendance_date, a.status))
    conn.commit()
    print("Attendance marked!")
    conn.close()


def view_attendance():
    """Show all attendance records."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""select attendance_id, player_name, batch_name, attendance_date, status
                      from attendance
                      join players on players.player_id = attendance.player_id
                      join batches on batches.batch_id = attendance.batch_id""")
    print("ID, Player, Batch, Date, Status")
    for row in cursor.fetchall():
        print(row)
    conn.close()


def search_attendance():
    """Show attendance of one player."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    cursor.execute("select attendance_id, attendance_date, status from attendance where player_id=%s", (player_id,))
    for row in cursor.fetchall():
        print(row)
    conn.close()


def update_attendance():
    """Change the status of one attendance record."""
    conn = get_connection()
    cursor = conn.cursor()
    attendance_id = get_int("Enter attendance id: ")
    status = get_choice("Enter new status (Present/Absent): ", ["Present", "Absent"])
    cursor.execute("update attendance set status=%s where attendance_id=%s", (status, attendance_id))
    conn.commit()
    print("Attendance updated!")
    conn.close()


def delete_attendance():
    """Delete one attendance record."""
    conn = get_connection()
    cursor = conn.cursor()
    attendance_id = get_int("Enter attendance id to delete: ")
    cursor.execute("delete from attendance where attendance_id=%s", (attendance_id,))
    conn.commit()
    print("Attendance deleted!")
    conn.close()


def total_present_players():
    """Count how many players were present in a batch on a day."""
    conn = get_connection()
    cursor = conn.cursor()
    batch_id = get_int("Enter batch id: ")
    attendance_date = get_date("Enter date (YYYY-MM-DD): ")
    cursor.execute("select count(*) from attendance where batch_id=%s and attendance_date=%s and status='Present'",
                   (batch_id, attendance_date))
    print("Total present players:", cursor.fetchone()[0])
    conn.close()


def attendance_percentage():
    """Show attendance percentage of one player."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    cursor.execute("select count(*) from attendance where player_id=%s", (player_id,))
    total = cursor.fetchone()[0]
    cursor.execute("select count(*) from attendance where player_id=%s and status='Present'", (player_id,))
    present = cursor.fetchone()[0]
    if total == 0:
        print("No attendance records yet.")
    else:
        print("Present", present, "out of", total, "days =", round(present * 100 / total, 1), "%")
    conn.close()
