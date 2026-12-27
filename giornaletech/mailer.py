"""Invio della email via SMTP (Gmail e simili)."""

from __future__ import annotations

import logging
import smtplib
from email.mime.text import MIMEText
from email.utils import make_msgid

from . import config

log = logging.getLogger(__name__)


class EmailNotConfigured(RuntimeError):
    pass


def send_html(subject: str, html_body: str) -> None:
    """Invia la email HTML. Solleva EmailNotConfigured se le credenziali sono placeholder."""
    if not config.email_configured():
        raise EmailNotConfigured(
            "credenziali SMTP placeholder: compila il file .env (vedi .env.example) per abilitare l'invio"
        )

    message = MIMEText(html_body, "html", "utf-8")
    message["Subject"] = subject
    message["From"] = config.SMTP_USER
    message["To"] = config.EMAIL_TO
    message["Message-ID"] = make_msgid()

    if config.SMTP_PORT == 465:
        # TLS implicito (SMTPS)
        with smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as server:
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(message)
    else:
        # STARTTLS (porta tipica 587)
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(message)

    log.info("email '%s' inviata a %s", subject, config.EMAIL_TO)
