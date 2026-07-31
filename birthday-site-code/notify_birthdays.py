import os
import sqlite3
import requests

from datetime import date, datetime
from dotenv import load_dotenv
from html import escape

load_dotenv()

DATABASE = "birthdays.db"

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def get_today_birthdays():
    today = date.today()
    today_month_day = today.strftime("%m-%d")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        """
        SELECT id, name, birth_date, note
        FROM birthdays
        WHERE substr(birth_date, 6, 5) = ?
        """,
        (today_month_day,)
    ).fetchall()

    conn.close()
    return rows


def calculate_age(birth_date_str):
    today = date.today()
    birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()

    age = today.year - birth_date.year

    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1

    return age


def format_birth_date(birth_date_str):
    try:
        birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()
        return birth_date.strftime("%d.%m.%Y")
    except (ValueError, TypeError):
        return birth_date_str


def age_word(age):
    if 11 <= age % 100 <= 14:
        return "лет"

    last_digit = age % 10

    if last_digit == 1:
        return "год"

    if 2 <= last_digit <= 4:
        return "года"

    return "лет"


def send_telegram_message(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise RuntimeError("Не указан TELEGRAM_BOT_TOKEN или TELEGRAM_CHAT_ID в .env")

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    response = requests.post(
        url,
        data={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML"
        },
        timeout=15
    )

    response.raise_for_status()


def main():
    birthdays = get_today_birthdays()

    if not birthdays:
        return

    lines = [
        "🎂 <b>Сегодня особенный день!</b>",
        "",
        "Не забудь поздравить человека, у которого сегодня день рождения 💜",
        ""
    ]

    for person in birthdays:
        name = escape(person["name"])
        birth_date = escape(format_birth_date(person["birth_date"]))
        age = calculate_age(person["birth_date"])

        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👤 <b>ФИО:</b> {name}")
        lines.append(f"📅 <b>День рождения:</b> {birth_date}")
        lines.append(f"🎉 <b>Исполняется:</b> {age} {age_word(age)}")

        if person["note"]:
            note = escape(person["note"])
            lines.append(f"📝 <b>Дополнительно:</b> {note}")

        lines.append("")

    lines.append("🎁 Самое время написать тёплые слова и порадовать человека.")

    message = "\n".join(lines)
    send_telegram_message(message)


if __name__ == "__main__":
    main()