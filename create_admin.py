import sqlite3
from werkzeug.security import generate_password_hash
from getpass import getpass

conn = sqlite3.connect("travelmate.db")

name = input("Enter admin name: ").strip()
email = input("Enter admin email: ").strip().lower()
password = getpass("Create admin password: ")
confirm_password = getpass("Confirm admin password: ")

if not name or not email or len(password) < 8:
    print("Enter valid details. Password must have at least 8 characters.")

elif password != confirm_password:
    print("Passwords do not match.")

else:
    try:
        hashed_password = generate_password_hash(password)

        conn.execute("""
            INSERT INTO admins (name, email, password)
            VALUES (?, ?, ?)
        """, (name, email, hashed_password))

        conn.commit()
        print("Admin account created successfully!")

    except sqlite3.IntegrityError:
        print("An admin account with this email already exists.")

conn.close()