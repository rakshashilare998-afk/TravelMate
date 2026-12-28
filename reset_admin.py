
import sqlite3
from werkzeug.security import generate_password_hash
from getpass import getpass

conn = sqlite3.connect("travelmate.db")

email = input("Enter your admin email: ").strip().lower()
new_password = getpass("Enter your new password: ")
confirm_password = getpass("Confirm your new password: ")

if len(new_password) < 8:
    print("Password must contain at least 8 characters.")

elif new_password != confirm_password:
    print("Passwords do not match.")

else:
    hashed_password = generate_password_hash(new_password)

    cursor = conn.execute("""
        UPDATE admins
        SET password = ?
        WHERE LOWER(email) = ?
    """, (hashed_password, email))

    conn.commit()

    if cursor.rowcount > 0:
        print("Admin password reset successfully!")
    else:
        print("Admin email not found.")

conn.close()
