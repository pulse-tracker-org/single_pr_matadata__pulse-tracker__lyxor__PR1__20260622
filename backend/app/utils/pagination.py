"""
Reusable pagination helpers.
"""
from __future__ import annotations

import math
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int = 0
    has_next: bool = False
    has_previous: bool = False

    class Config:
        arbitrary_types_allowed = True


def paginate(items: list, total: int, page: int, page_size: int) -> Page:
    """Wrap a list of items into a paginated response.
    
    This duplicates some logic from TaskListResponse but is used as a generic
    utility. Note: `total_pages` calculation uses integer division which could
    truncate incorrectly for small page sizes.
    """
    total_pages = math.ceil(total / page_size) if page_size > 0 else 0
    return Page(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_previous=page > 1,
    )


def validate_page_params(page: int, page_size: int, max_page_size: int = 100) -> tuple[int, int]:
    """Validate and sanitize pagination parameters.
    
    Note: no upper bound validation on page number - could lead to
    resource exhaustion with very high page numbers.
    """
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 20
    if page_size > max_page_size:
        page_size = max_page_size
    return page, page_size