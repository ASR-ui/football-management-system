import hashlib
from database_.db import get_connection
from utils.validation import get_int
from models.user import User


def hash_password(password):
    """Turn a password into a SHA-256 hash, so the real password is never stored."""
    return hashlib.sha256(password.encode()).hexdigest()


def create_default_users():
    """On the very first run, create one owner and one staff account."""
    conn = get_connection()
    cursor = conn.cursor()
    # safe to run even if schema.sql was not run again after adding users
    cursor.execute("""create table if not exists users(
                          user_id int primary key auto_increment,
                          username varchar(50) unique not null,
                          password varchar(64) not null,
                          role varchar(10) not null)""")
    cursor.execute("select count(*) from users")
    if cursor.fetchone()[0] == 0:
        owner = User("owner", hash_password("owner123"), "owner")
        staff = User("staff", hash_password("staff123"), "staff")
        query = "insert into users(username,password,role) values(%s,%s,%s)"
        cursor.execute(query, (owner.username, owner.password, owner.role))
        cursor.execute(query, (staff.username, staff.password, staff.role))
        conn.commit()
        print("First run: default accounts created -> owner/owner123 and staff/staff123")
        print("Please change these by adding your own staff accounts.")
    conn.close()


def login():
    """Ask for username and password (3 tries). Returns (username, role) or (None, None)."""
    for attempt in range(3):
        username = input("Username: ").strip()
        password = input("Password: ")
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("select role from users where username=%s and password=%s",
                       (username, hash_password(password)))
        row = cursor.fetchone()
        conn.close()
        if row:
            print("Welcome", username, "- logged in as", row[0].upper())
            return username, row[0]
        print("Wrong username or password. Attempts left:", 2 - attempt)
    return None, None


def add_staff():
    """Owner creates a new staff account."""
    conn = get_connection()
    cursor = conn.cursor()
    username = input("Enter new staff username: ").strip()
    if username == "":
        print("Username cannot be empty")
        conn.close()
        return
    cursor.execute("select * from users where username=%s", (username,))
    if cursor.fetchone():
        print("Username already exists")
        conn.close()
        return
    password = input("Enter password (min 6 characters): ")
    if len(password) < 6:
        print("Password is too short")
        conn.close()
        return
    u = User(username, hash_password(password), "staff")
    cursor.execute("insert into users(username,password,role) values(%s,%s,%s)",
                   (u.username, u.password, u.role))
    conn.commit()
    print("Staff account created!")
    conn.close()


def view_users():
    """Show all accounts (the password is never shown)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("select user_id, username, role from users")
    print("ID, Username, Role")
    for row in cursor.fetchall():
        print(row)
    conn.close()


def delete_staff():
    """Owner deletes a staff account. Owner accounts cannot be deleted."""
    conn = get_connection()
    cursor = conn.cursor()
    user_id = get_int("Enter staff user id to delete: ")
    cursor.execute("delete from users where user_id=%s and role='staff'", (user_id,))
    conn.commit()
    if cursor.rowcount == 0:
        print("No staff account with that id (owner accounts cannot be deleted)")
    else:
        print("Staff account deleted!")
    conn.close()
