"""Provision an account with a password entered at the terminal."""
import argparse
from getpass import getpass
from uuid import UUID, uuid4

from .passwords import hash_password
from .store import Role, connect_db


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=list(Role))
    parser.add_argument("email")
    parser.add_argument("display_name")
    parser.add_argument("--id", type=UUID, help="Existing ERP customer UUID, if applicable")
    args = parser.parse_args()
    email = args.email.strip().lower()
    name = args.display_name.strip()
    if not email or len(email) > 254 or "@" not in email or not name:
        parser.error("Enter a valid email and display name.")
    password = getpass("Password: ")
    if password != getpass("Confirm password: "):
        parser.error("Passwords do not match.")
    try:
        password_hash = hash_password(password)
    except ValueError as error:
        parser.error(str(error))
    account_id = args.id or uuid4()
    with connect_db() as db:
        db.execute(
            "INSERT INTO auth_accounts (id, email, display_name, role, password_hash) VALUES (%s, %s, %s, %s, %s)",
            (account_id, email, name, args.role, password_hash),
        )
    print(account_id)


if __name__ == "__main__":
    main()
