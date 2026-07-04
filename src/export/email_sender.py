"""
Email sending module for meeting follow-ups.

Uses smtplib and email.mime to send follow-up emails via Gmail SMTP.
"""

import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings


def send_followup_email(
    recipients: list[str],
    subject: str,
    body: str,
    html_body: str = None,
) -> bool:
    """
    Send a follow-up email to meeting attendees via SMTP.

    Uses Gmail SMTP credentials from settings. Supports plain text
    and optional HTML body.

    Args:
        recipients: List of recipient email addresses.
        subject: Email subject line.
        body: Plain text email body.
        html_body: Optional HTML version of the email body.

    Returns:
        bool: True if the email was sent successfully.

    Raises:
        RuntimeError: If SMTP credentials are missing or sending fails.
    """
    if not settings.smtp_user or not settings.smtp_password:
        raise RuntimeError(
            "SMTP credentials not configured. "
            "Set SMTP_USER and SMTP_PASSWORD in your .env file."
        )

    if not recipients:
        raise ValueError("At least one recipient email address is required.")

    # Create message
    msg = MIMEMultipart("alternative")
    msg["From"] = settings.smtp_user
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject

    # Attach plain text body
    msg.attach(MIMEText(body, "plain"))

    # Attach HTML body if provided
    if html_body:
        msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(
                settings.smtp_user,
                recipients,
                msg.as_string(),
            )
        print(f"Email sent successfully to {', '.join(recipients)}")
        return True

    except smtplib.SMTPAuthenticationError:
        raise RuntimeError(
            "SMTP authentication failed. Check your email and app password. "
            "If using Gmail, generate an App Password at "
            "https://myaccount.google.com/apppasswords"
        )
    except smtplib.SMTPException as e:
        raise RuntimeError(f"Failed to send email: {str(e)}") from e
    except Exception as e:
        raise RuntimeError(f"Email sending error: {str(e)}") from e


def format_followup_body(summary: str, action_items: list[dict]) -> str:
    """
    Format a plain text follow-up email body from summary and action items.

    Args:
        summary: The meeting summary text.
        action_items: List of action item dicts.

    Returns:
        str: Formatted email body text.
    """
    lines = []
    lines.append("Hi team,")
    lines.append("")
    lines.append(f"Here's a summary of our recent meeting:")
    lines.append("")
    lines.append(summary)
    lines.append("")
    lines.append("Action Items:")
    lines.append("")

    for item in action_items:
        task = item.get("task", "—")
        owner = item.get("owner", "unassigned")
        deadline = item.get("deadline", "not specified")
        lines.append(f"  • {owner} — {task} — {deadline}")

    lines.append("")
    lines.append("Please review and confirm your assigned items.")
    lines.append("")
    lines.append("Best regards,")
    lines.append("Meeting Summarizer")

    return "\n".join(lines)
