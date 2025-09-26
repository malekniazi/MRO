# ساخت محیط مجازی با Python 3.12
py -3.12 -m venv .venv

# فعال‌سازی محیط مجازی
.\.venv\Scripts\Activate.ps1

# به‌روزرسانی ابزار نصب
python -m pip install --upgrade pip setuptools wheel

# نصب NumPy به‌صورت باینری (برای جلوگیری از بیلد از سورس)
pip install --only-binary=:all: numpy==1.26.4

# نصب باقی وابستگی‌ها
pip install -r requirements-win-py312.txt

python -m streamlit run app.py



git add .
git commit -m "Add mysql-connector-python to requirements"
git push




دستورالعمل کوتاه تولید کاربر (برای قرار دادن در پروژه)
# ایجاد کاربر جدید (Admin یا User)

1. اجرای اسکریپت ساخت کاربر:
   ```bash
   python add_user.py <username>


سپس نام کامل (Full name)، نقش (admin/user) و پسورد را وارد کنید.

فایل secrets/users.json باز کنید.
هش ساخته شده (pwd_hash) را پیدا کنید.

مقدار هش را به صورت دستی در .streamlit/secrets.toml کپی کنید:

[[users]]
username = "USERNAME"
full_name = "FULL NAME"
role = "admin"   # یا "user"
pwd_hash = "$2b$12$...."   # هش از فایل users.json
disabled = false