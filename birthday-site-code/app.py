import os
import sqlite3
from datetime import date, datetime

from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, g 

load_dotenv()

app = Flask(__name__)
secret = os.getenv("APP_SECRET_KEY")
if not secret:
    if os.getenv("FLASK_ENV") == "production":
        raise RuntimeError("APP_SECRET_KEY must be set in production")
    secret = "dev_secret_key"
app.secret_key = secret
DATABASE =  "birthdays.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS birthdays (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            birth_date TEXT NOT NULL,
            note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.commit()


def login_required():
    return session.get("logged_in") is True


def calculate_birthday_info(birth_date_str):
    today = date.today()
    birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()

    birthday_this_year = date(today.year, birth_date.month, birth_date.day)

    if birthday_this_year < today:
        next_birthday = date(today.year + 1, birth_date.month, birth_date.day)
    else:
        next_birthday = birthday_this_year

    days_left = (next_birthday - today).days
    age = next_birthday.year - birth_date.year

    return days_left, age


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        admin_username = os.getenv("ADMIN_USERNAME")
        admin_password = os.getenv("ADMIN_PASSWORD")

        if username == admin_username and password == admin_password:
            session["logged_in"] = True
            return redirect(url_for("main"))

        return render_template("login.html", error="Неверный логин или пароль")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/main")
def main():
    if not login_required():
        return redirect(url_for("login"))

    db = get_db()
    rows = db.execute("SELECT * FROM birthdays").fetchall()

    birthdays = []
    for row in rows:
        days_left, age = calculate_birthday_info(row["birth_date"])
        birthdays.append({
            "id": row["id"],
            "name": row["name"],
            "birth_date": row["birth_date"],
            "note": row["note"],
            "days_left": days_left,
            "age": age
        })

    birthdays.sort(key=lambda x: x["days_left"])

    return render_template("main.html", birthdays=birthdays)


@app.route("/add", methods=["GET", "POST"])
def add():
    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name")
        birth_date = request.form.get("birth_date")
        note = request.form.get("note")

        db = get_db()
        db.execute(
            "INSERT INTO birthdays (name, birth_date, note) VALUES (?, ?, ?)",
            (name, birth_date, note)
        )
        db.commit()

        return redirect(url_for("main"))

    return render_template("add.html")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    if not login_required():
        return redirect(url_for("login"))

    db = get_db()
    person = db.execute("SELECT * FROM birthdays WHERE id = ?", (id,)).fetchone()

    if person is None:
        return redirect(url_for("main"))

    if request.method == "POST":
        name = request.form.get("name")
        birth_date = request.form.get("birth_date")
        note = request.form.get("note")

        db.execute(
            "UPDATE birthdays SET name = ?, birth_date = ?, note = ? WHERE id = ?",
            (name, birth_date, note, id)
        )
        db.commit()

        return redirect(url_for("main"))

    return render_template("edit.html", person=person)


@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    if not login_required():
        return redirect(url_for("login"))

    db = get_db()
    db.execute("DELETE FROM birthdays WHERE id = ?", (id,))
    db.commit()

    return redirect(url_for("main"))


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)