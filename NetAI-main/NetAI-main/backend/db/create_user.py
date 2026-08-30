"""Create an auth user in Supabase and print the BACKEND_USER_ID you must add
to backend/.env so case/review foreign keys resolve (cases.user_id ->
auth.users(id)).  Run:  python -m db.create_user <email> <password>
"""
import sys

from db import repo
from db.supabase_client import sb


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python -m db.create_user <email> <password>")
    if not repo.REAL_SUPABASE:
        sys.exit("REAL_SUPABASE is off — set SUPABASE_URL + SUPABASE_SERVICE_KEY in .env first")
    user = sb.auth.admin.create_user({"email": sys.argv[1], "password": sys.argv[2]})
    uid = user.user.id
    print("created auth user:")
    print(f"  email:     {sys.argv[1]}")
    print(f"  BACKEND_USER_ID={uid}")
    print("add that line to backend/.env")


if __name__ == "__main__":
    main()