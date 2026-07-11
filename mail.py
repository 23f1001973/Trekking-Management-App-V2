import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# MailHog runs a fake local SMTP server that just captures emails
# instead of actually sending them anywhere — view them at
# http://127.0.0.1:8025 while MailHog is running. No real email
# account or password needed. See sources/Configuring-MailHog.pdf
# from the instructor's reference project for setup steps.
SMTP_SERVER_HOST = "localhost"
SMTP_SERVER_PORT = 1025
SENDER_ADDRESS = "trekking-app@donotreply.local"


def send_email(to_address, subject, html_message):
    msg = MIMEMultipart()
    msg['From'] = SENDER_ADDRESS
    msg['To'] = to_address
    msg['Subject'] = subject
    msg.attach(MIMEText(html_message, 'html'))

    with smtplib.SMTP(host=SMTP_SERVER_HOST, port=SMTP_SERVER_PORT) as s:
        s.send_message(msg)

    return True