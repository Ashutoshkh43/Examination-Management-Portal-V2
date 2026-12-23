import smtplib
from email.message import EmailMessage
from flask import current_app


def send_email(recipient, subject, body):
    message = EmailMessage()

    message['Subject'] = subject
    message['From'] = current_app.config['MAIL_DEFAULT_SENDER']
    message['To'] = recipient
    message.set_content(body)

    with smtplib.SMTP(
        current_app.config['MAIL_SERVER'],
        current_app.config['MAIL_PORT']
    ) as smtp:
        smtp.send_message(message)

    return True
