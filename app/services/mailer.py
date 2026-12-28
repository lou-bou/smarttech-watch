"""Envoi d'e-mails. Sans serveur SMTP configuré, chaque message est écrit dans
data/outbox au format .eml : la diffusion reste démontrable sans compte de messagerie."""
import os
import re
import smtplib
from datetime import datetime
from email.message import EmailMessage

from flask import current_app


def send_mail(to, subject, text, html=None, attachments=()):
    config = current_app.config
    message = EmailMessage()
    message["From"], message["To"] = config["MAIL_FROM"], to
    message["Subject"] = re.sub(r"[\r\n]+", " ", subject)
    message.set_content(text)
    if html:
        message.add_alternative(html, subtype="html")
    for name, data in attachments:
        message.add_attachment(data, maintype="application", subtype="pdf", filename=name)

    # Les adresses de démonstration (.example) n'existent pas : on ne les envoie jamais au serveur
    if config["SMTP_HOST"] and not to.lower().endswith(".example"):
        with smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=30) as smtp:
            smtp.starttls()
            if config["SMTP_USER"]:
                smtp.login(config["SMTP_USER"], config["SMTP_PASSWORD"])
            smtp.send_message(message)
        return "smtp"

    os.makedirs(config["OUTBOX_DIR"], exist_ok=True)
    name = f"{datetime.now():%Y%m%d-%H%M%S-%f}_{re.sub(r'[^a-z0-9]+', '-', to.lower())}.eml"
    with open(os.path.join(config["OUTBOX_DIR"], name), "wb") as f:
        f.write(bytes(message))
    return "outbox"
