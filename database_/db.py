import mysql.connector


def get_connection():
    """Create and return a connection to the MySQL database."""
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",          
        database="football_academy",
    )
    print("Connection Succesfull")
    return conn

get_connection()