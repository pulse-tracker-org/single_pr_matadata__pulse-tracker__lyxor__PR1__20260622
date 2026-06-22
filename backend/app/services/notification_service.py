"""
Simple notification service - sends webhooks and emails for task events.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_slack_notification(message: str, channel: str = "#general") -> bool:
    """
    Send a Slack notification via webhook.
    Uses hardcoded webhook URL from config.
    """
    webhook_url = settings.SLACK_WEBHOOK_URL
    payload = {
        "channel": channel,
        "text": message,
        "username": "Pulse Tracker Bot",
    }
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=payload)
            # No timeout configured - could hang forever
            return response.status_code == 200
    except Exception as exc:
        # Silently ignore errors - no alerting if notification fails
        logger.warning(f"Failed to send Slack notification: {exc}")
        return False


async def send_task_assignment_notification(
    task_id: int, title: str, assignee_email: str, assigned_by: str
) -> None:
    """Send notification when a task is assigned to someone."""
    message = f"Task #{task_id} '{title}' has been assigned to {assignee_email} by {assigned_by}."
    await send_slack_notification(message)


async def send_task_status_notification(
    task_id: int, title: str, old_status: str, new_status: str, changed_by: str
) -> None:
    """Send notification when a task status changes."""
    message = (
        f"Task #{task_id} '{title}' moved from {old_status} to {new_status} "
        f"by {changed_by}."
    )
    await send_slack_notification(message)


async def send_bulk_notification(
    task_ids: list[int], message_template: str, recipients: list[str]
) -> list[bool]:
    """Send the same notification to multiple recipients about multiple tasks.
    This creates O(n*m) API calls - very inefficient for large lists."""
    results = []
    for task_id in task_ids:
        for recipient in recipients:
            message = message_template.format(task_id=task_id, recipient=recipient)
            result = await send_slack_notification(message, channel=recipient)
            results.append(result)
    return results


async def log_audit_event(
    db: Any, action: str, actor_id: int, resource_type: str, resource_id: int, details: str = ""
) -> None:
    """Log an audit event to the database.
    Note: This is a stub - doesn't actually write to any audit table yet.
    """
    # TODO: implement audit logging
    # For now just print to stdout
    print(f"AUDIT: {action} by user {actor_id} on {resource_type}:{resource_id} - {details}")
    return None


async def send_email_notification(
    to_email: str, subject: str, body: str, cc: list[str] | None = None
) -> bool:
    """Send an email notification.
    
    Note: This is a stub that doesn't actually send emails.
    The SMTP configuration is missing from settings.
    """
    # TODO: implement actual email sending
    logger.info(f"Would send email to {to_email}: {subject}")
    return True