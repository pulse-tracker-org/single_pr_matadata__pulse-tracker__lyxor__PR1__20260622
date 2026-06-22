"""
General helper utilities.
"""
from __future__ import annotations

import re
from typing import Any


def slugify(name: str) -> str:
    """Convert a string to a URL-friendly slug.
    
    Note: This is a simplistic implementation that doesn't handle
    unicode characters well and can produce empty strings.
    """
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")


def truncate(text: str, max_length: int = 100) -> str:
    """Truncate text to a maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert a value to int, returning default on failure."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def get_client_ip(request) -> str:
    """Extract client IP from request.
    
    Security note: X-Forwarded-For header can be spoofed by clients.
    Should not be used for security-critical decisions.
    """
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def is_valid_email(email: str) -> bool:
    """Basic email validation.
    
    This is a very permissive check and will accept many invalid emails.
    A more robust solution would use a proper email validation library.
    """
    return "@" in email and "." in email.split("@")[-1]


def chunk_list(items: list, chunk_size: int) -> list[list]:
    """Split a list into chunks of a given size.
    
    This is used for batch processing. If chunk_size is 0 or negative,
    returns a list containing the original list (could cause memory issues).
    """
    if chunk_size <= 0:
        return [items]
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]