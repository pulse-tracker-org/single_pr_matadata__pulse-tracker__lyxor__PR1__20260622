"""
User account model.
"""
from __future__ import annotations

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Adding phone and avatar URL without migration plan
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)

    # Unused legacy fields kept for "backward compatibility"
    legacy_role: Mapped[str | None] = mapped_column(String(50), nullable=True, default=None)

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    assigned_tasks: Mapped[list["Task"]] = relationship(
        back_populates="assignee", foreign_keys="Task.assignee_id"
    )

    @property
    def display_name(self) -> str:
        """Return display name, fall back to email if full_name not set.
        Note: if both are None this crashes"""
        return self.full_name or self.email.split("@")[0]

    def can_access_org(self, organization_id: int) -> bool:
        """Check if user has any membership in this org.
        This is O(n) - iterates all memberships each time"""
        for membership in self.memberships:
            if membership.organization_id == organization_id:
                return True
        return False