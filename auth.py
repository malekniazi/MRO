# -*- coding: utf-8 -*-
import os, json, time
import streamlit as st
from passlib.hash import bcrypt
def _load_users_from_secrets():
    try:
        sec = st.secrets.get("users", None)
        if sec:
            return list(sec)  # اگر [[users]] در secrets.toml باشه
        js = st.secrets.get("USERS_JSON", "")
        if js:
            return json.loads(js)
    except Exception:
        pass
    return []

USERS_PATH = os.path.join("secrets", "users.json")

# --------- Core user store helpers ---------
def _load_users():
    users = _load_users_from_secrets()
    if users:
        return users
    if not os.path.exists(USERS_PATH):
        return []
    with open(USERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

    
def _load_users_from_secrets():
    try:
        sec = st.secrets.get("users", None)
        if sec:
            return list(sec)          # [[users]] در secrets.toml
        js = st.secrets.get("USERS_JSON", "")
        if js:
            return json.loads(js)     # JSON رشته‌ای
    except Exception:
        pass
    return []

def _secrets_mode():
    try:
        return bool(st.secrets.get("users") or st.secrets.get("USERS_JSON"))
    except Exception:
        return False



def _save_users(users: list[dict]):
    os.makedirs("secrets", exist_ok=True)
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

# --------- Auth (login/logout/state) ---------
def _verify(username: str, password: str):
    username = (username or "").strip()
    password = (password or "")
    for u in _load_users():
        if u.get("username","") == username and not u.get("disabled", False):
            try:
                if bcrypt.verify(password, u.get("pwd_hash","")):
                    return {
                        "username": u["username"],
                        "full_name": u.get("full_name", u["username"]),
                        "role": u.get("role","user"),
                    }
            except Exception:
                pass
    return None

def current_user():
    return st.session_state.get("auth_user")

def login_block(title="ورود به سامانه"):
    st.markdown(f"### {title}")
    with st.form("login_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        username = c1.text_input("نام کاربری")
        password = c2.text_input("رمز عبور", type="password")
        remember = st.checkbox("مرا به خاطر بسپار (تا بستن تب)")
        ok = st.form_submit_button("ورود")
    if ok:
        user = _verify(username, password)
        if user:
            st.session_state["auth_user"] = user
            st.session_state["auth_time"] = int(time.time())
            if remember:
                # نشست ساده تا وقتی تب مرورگر باز است
                pass
            st.success(f"خوش آمدید، {user['full_name']} 👋")
            st.rerun()
        else:
            st.error("نام کاربری یا رمز عبور نادرست است.")

def logout_button():
    if st.session_state.get("auth_user"):
        if st.button("خروج"):
            st.session_state.pop("auth_user", None)
            st.session_state.pop("auth_time", None)
            st.rerun()

# --------- Admin APIs (create/update/list) ---------
def create_or_update_user(username: str, full_name: str, role: str, password: str|None, disabled: bool=False):
    username = (username or "").strip()
    if not username:
        raise ValueError("نام کاربری خالی است.")
    role = (role or "user").strip().lower()
    if role not in ("admin", "user"):
        role = "user"

    users = _load_users()
    # update if exists
    for u in users:
        if u.get("username") == username:
            u["full_name"] = full_name or username
            u["role"] = role
            u["disabled"] = bool(disabled)
            if password:
                u["pwd_hash"] = bcrypt.hash(password)
            _save_users(users)
            return u

    # create new
    if not password:
        raise ValueError("برای کاربر جدید، رمز لازم است.")
    users.append({
        "username": username,
        "full_name": full_name or username,
        "role": role,
        "pwd_hash": bcrypt.hash(password),
        "disabled": bool(disabled),
    })
    _save_users(users)
    return {"username": username, "full_name": full_name or username, "role": role, "disabled": bool(disabled)}

def list_users_redacted():
    return [
        {"username": u.get("username",""),
         "full_name": u.get("full_name",""),
         "role": u.get("role","user"),
         "disabled": bool(u.get("disabled", False))}
        for u in _load_users()
    ]

# --------- Admin panel (Streamlit UI) ---------
def admin_user_panel():
    st.markdown("#### 👤 مدیریت کاربران (ادمین)")

    with st.form("admin_create_user_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        username  = c1.text_input("نام کاربری (الزامی)")
        full_name = c2.text_input("نام و نام خانوادگی")
        role      = c3.selectbox("نقش", ["user", "admin"], index=0)

        c4, c5, c6 = st.columns(3)
        password  = c4.text_input("رمز عبور (برای کاربر جدید الزامی)", type="password")
        disable   = c5.toggle("غیرفعال شود؟", value=False)
        submit    = c6.form_submit_button("ذخیره کاربر")

    if submit:
        try:
            u = create_or_update_user(username, full_name, role, password if password else None, disabled=disable)
            st.success(f"✅ ذخیره شد: {u['username']} ({u['role']})")
        except Exception as e:
            st.error(f"❌ {e}")

    users = list_users_redacted()
    if users:
        import pandas as pd
        st.markdown("##### کاربران موجود")
        st.dataframe(pd.DataFrame(users), use_container_width=True)
    else:
        st.info("هنوز کاربری ثبت نشده است.")
