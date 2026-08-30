from datetime import datetime
from typing import Any

from pydantic import BaseModel


class LedgerEvent(BaseModel):
    trace_id: str
    event_type: str
    payload: dict[str, Any]
    previous_hash: str | None
    event_hash: str
    created_at: datetime


class LedgerReplay(BaseModel):
    trace_id: str
    events: list[LedgerEvent]
