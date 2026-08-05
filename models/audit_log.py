from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id")

    patient_id: Optional[int] = Field(default=None, foreign_key="patient.id")

    action: str

    ip_address: str

    timestamp: datetime = Field(default_factory=datetime.utcnow)