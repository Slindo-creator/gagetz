import os
import bcrypt
import psycopg
from getpass import getpass
from dotenv import load_dotenv

load_dotenv(".env")

email = input("Enter your registered email: ").strip().lower()
password = getpass("Enter your password: ")

with psycopg.connect(os.getenv("DATABASE_URL")) as db:
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT password_hash FROM users WHERE email = %s",
            (email,)
        )
        user = cursor.fetchone()

if not user:
    print("Account not found in PostgreSQL.")
else:
    stored_hash = user[0].encode("utf-8")
    print("Account found in PostgreSQL.")

    if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
        print("Password verification: SUCCESS")
    else:
        print("Password verification: FAILED")
