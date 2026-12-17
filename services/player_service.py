from database_.db import get_connection
from utils.validation import get_int, get_date, get_choice
from models.player import Player


def add_player():
    """Add a new player and create his fee record automatically."""
    conn = get_connection()
    cursor = conn.cursor()
    player_name = input("Enter player name: ")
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
    address = input("Enter address: ")
    position = get_choice("Enter position (GK/DEF/MID/FWD): ", ["GK", "DEF", "MID", "FWD"])
    admission_date = get_date("Enter admission date (YYYY-MM-DD): ")
    program_id = get_int("Enter program id: ")
    cursor.execute("select * from programs where program_id=%s", (program_id,))
    if not cursor.fetchone():
        print("Program id doesnt exist in table")
        conn.close()
        return
    batch_id = get_int("Enter batch id: ")
    cursor.execute("select * from batches where batch_id=%s", (batch_id,))
    if not cursor.fetchone():
        print("Batch id doesnt exist in table")
        conn.close()
        return
    p = Player(player_name, mobile, email, address, position, admission_date, program_id, batch_id)
    query = """insert into players(player_name,mobile,email,address,position,admission_date,program_id,batch_id)
               values(%s,%s,%s,%s,%s,%s,%s,%s)"""
    cursor.execute(query, (p.player_name, p.mobile, p.email, p.address, p.position,
                           p.admission_date, p.program_id, p.batch_id))
    new_id = cursor.lastrowid

    cursor.execute("select fees from programs where program_id=%s", (program_id,))
    total_fee = cursor.fetchone()[0]
    cursor.execute("insert into fees(player_id,total_fee,paid_amount,pending_amount) values(%s,%s,0,%s)",
                   (new_id, total_fee, total_fee))
    conn.commit()
    print("Player added successfully! Player id =", new_id)
    conn.close()


def view_player():
    """Show all players with program and batch names (JOIN)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""select player_id, player_name, mobile, position, program_name, batch_name
                      from players
                      join programs on programs.program_id = players.program_id
                      join batches on batches.batch_id = players.batch_id""")
    print("ID, Name, Mobile, Position, Program, Batch")
    for row in cursor.fetchall():
        print(row)
    conn.close()
    

def search_player():
    """Search a player by id."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    cursor.execute("select * from players where player_id=%s", (player_id,))
    row = cursor.fetchone()
    if row:
        print(row)
    else:
        print("Player not found")
    conn.close()


def update_player():
    """Change the mobile number of a player."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    mobile = input("Enter new mobile number: ")
    if len(mobile) != 10 or not mobile.isdigit():
        print("Mobile number should be 10 digits only")
        conn.close()
        return
    cursor.execute("update players set mobile=%s where player_id=%s", (mobile, player_id))
    conn.commit()
    print("Player updated!")
    conn.close()


def delete_player():
    """Delete a player (and his attendance and fee records first)."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id to delete: ")
    cursor.execute("delete from attendance where player_id=%s", (player_id,))
    cursor.execute("delete from fees where player_id=%s", (player_id,))
    cursor.execute("delete from players where player_id=%s", (player_id,))
    conn.commit()
    print("Player deleted!")
    conn.close()
