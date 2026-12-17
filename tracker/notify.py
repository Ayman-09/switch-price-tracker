"""Telegram and email delivery. Credentials come from environment variables."""
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import requests


def telegram(text: str) -> None:
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not (token and chat_id):
        print("[telegram skipped: no TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID]\n" + text)
        return
    # Telegram caps a message at 4096 characters
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > 3900:
            chunks.append(current)
            current = ""
        current += line + "\n"
    chunks.append(current)
    for chunk in chunks:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": chunk, "parse_mode": "HTML",
                  "disable_web_page_preview": "true"},
            timeout=30,
        )
        r.raise_for_status()


def email(subject: str, html: str, text: str) -> None:
    host = (os.environ.get("SMTP_HOST") or "smtp.gmail.com").strip()
    port = int((os.environ.get("SMTP_PORT") or "465").strip())
    user = (os.environ.get("SMTP_USER") or "").strip()
    password = (os.environ.get("SMTP_PASSWORD") or "").replace(" ", "").strip()
    to = (os.environ.get("EMAIL_TO") or "").strip() or user
    if not (user and password):
        print(f"[email skipped: no SMTP_USER / SMTP_PASSWORD]\n{subject}\n{text}")
        return
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.attach(MIMEText(text, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    # Safe hints for debugging (never prints the values themselves).
    print(f"[email] host={host} port={port} user_has_at={'@' in user} user_len={len(user)} "
          f"user_ascii={user.isascii()} pw_len={len(password)} pw_ascii={password.isascii()} "
          f"to_count={len(to.split(','))}")
    if "@" not in user:
        raise ValueError("SMTP_USER must be the full Gmail address, like name@gmail.com")
    recipients = [a.strip() for a in to.split(",") if a.strip()]
    try:
        _send(host, port, user, password, recipients, msg)
    except smtplib.SMTPServerDisconnected:
        if port != 465:
            raise
        print("[email] port 465 closed the connection, retrying with STARTTLS on 587")
        _send(host, 587, user, password, recipients, msg)


def _send(host, port, user, password, recipients, msg):
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=60) as s:
            s.login(user, password)
            s.sendmail(user, recipients, msg.as_string())
    else:
        with smtplib.SMTP(host, port, timeout=60) as s:
            s.starttls()
            s.login(user, password)
            s.sendmail(user, recipients, msg.as_string())
