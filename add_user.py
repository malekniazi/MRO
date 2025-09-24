# -*- coding: utf-8 -*-
import json, os, getpass
from passlib.hash import bcrypt

USERS_PATH = os.path.join("secrets", "users.json")

def load_users():
    if not os.path.exists(USERS_PATH): return []
    with open(USERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users):
    os.makedirs("secrets", exist_ok=True)
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def main():
    users = load_users()
    print("➕ ایجاد/بروزرسانی کاربر")
    username = input("Username: ").strip()
    full_name = input("Full name: ").strip() or username
    role = (input("Role [admin/user]: ").strip().lower() or "user")
    disabled = False
    pwd = getpass.getpass("Password: ")
    pwd2 = getpass.getpass("Confirm: ")
    if pwd != pwd2:
        print("❌ Password mismatch"); return
    pwd_hash = bcrypt.hash(pwd)
    # upsert
    for u in users:
        if u["username"] == username:
            u.update({"full_name": full_name, "role": role, "pwd_hash": pwd_hash, "disabled": disabled})
            break
    else:
        users.append({"username": username, "full_name": full_name, "role": role,
                      "pwd_hash": pwd_hash, "disabled": disabled})
    save_users(users)
    print(f"✅ Saved: {username}")

if __name__ == "__main__":
    main()
