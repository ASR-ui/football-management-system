from database_.db import get_connection
from utils.validation import get_int, get_float
from models.fee import Fee


def add_fee_record():
    """Add a fee record by hand (normally created when the player is added)."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    cursor.execute("select * from players where player_id=%s", (player_id,))
    if not cursor.fetchone():
        print("Player id doesnt exist in table")
        conn.close()
        return
    cursor.execute("select * from fees where player_id=%s", (player_id,))
    if cursor.fetchone():
        print("This player already has a fee record (it is created when the player is added)")
        conn.close()
        return
    total_fee = get_float("Enter total fee: ")
    paid_amount = get_float("Enter paid amount: ")
    pending_amount = total_fee - paid_amount
    f = Fee(player_id, total_fee, paid_amount, pending_amount)
    query = "insert into fees(player_id,total_fee,paid_amount,pending_amount) values(%s,%s,%s,%s)"
    cursor.execute(query, (f.player_id, f.total_fee, f.paid_amount, f.pending_amount))
    conn.commit()
    print("Fee record added!")
    conn.close()


def view_fees():
    """Show fees of all players."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""select players.player_id, player_name, total_fee, paid_amount, pending_amount
                      from fees join players on fees.player_id = players.player_id""")
    print("ID, Player, Total, Paid, Pending")
    for row in cursor.fetchall():
        print(row)
    conn.close()


def pay_fee():
    """Player pays some fee: add to paid amount and reduce pending amount."""
    conn = get_connection()
    cursor = conn.cursor()
    player_id = get_int("Enter player id: ")
    cursor.execute("select total_fee, paid_amount, pending_amount from fees where player_id=%s", (player_id,))
    row = cursor.fetchone()
    if row is None:
        print("No fee record for this player.")
        conn.close()
        return
    total_fee = float(row[0])
    old_paid = float(row[1])
    old_pending = float(row[2])
    print("Pending amount is", old_pending)
    amount = get_float("Enter amount paying now: ", 0.01)
    if amount > old_pending:
        print("Amount is more than pending fee!")
        conn.close()
        return
    paid_amount = old_paid + amount
    pending_amount = total_fee - paid_amount
    cursor.execute("update fees set paid_amount=%s, pending_amount=%s where player_id=%s",
                   (paid_amount, pending_amount, player_id))
    conn.commit()
    print("Payment done! Pending fee now:", pending_amount)
    conn.close()


def view_pending_fees():
    """Show players who still have to pay."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""select player_name, mobile, pending_amount
                      from fees join players on fees.player_id = players.player_id
                      where pending_amount > 0""")
    print("Player, Mobile, Pending")
    for row in cursor.fetchall():
        print(row)
    conn.close()
