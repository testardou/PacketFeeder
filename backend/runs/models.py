
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.db import Base

MODES = ("realtime", "faster", "fastest")
STATUSES = ("pending", "running", "done", "failed", "stopped")

class Run(Base):
    __tablename__ = 'runs'
    __table_args__ = (
        CheckConstraint(
            f"mode IN {MODES}",      
            name="mode_valid",
        ),
        CheckConstraint(
            f"status IN {STATUSES}",      
            name="status_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    file: Mapped[str] = mapped_column(Text)
    iface: Mapped[str] = mapped_column(Text)
    sid: Mapped[str | None] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(Text)
    index: Mapped[int | None] = mapped_column(Integer)
    range: Mapped[str | None] = mapped_column(Text)
    rewrites: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    packet_count: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Text, server_default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)