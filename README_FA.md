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


