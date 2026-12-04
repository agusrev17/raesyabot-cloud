import uuid
from datetime import datetime, timezone

from sqlalchemy import Integer, String, DateTime, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from ..core.db import Base


def _now():
    return datetime.now(timezone.utc)


class Bot(Base):
    __tablename__ = "bots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    token_encrypted: Mapped[str] = mapped_column(String, nullable=False)
    owner_telegram_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    runtime: Mapped[str] = mapped_column(String(16), nullable=False)
    project_path: Mapped[str] = mapped_column(String, nullable=False)
    start_command: Mapped[str] = mapped_column(String(200), nullable=False)
    container_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="stopped")  # deploying|running|stopped|crashed|error
    desired_running: Mapped[int] = mapped_column(Integer, default=0)
    deps_installed: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(String(600), nullable=True)
    restart_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
