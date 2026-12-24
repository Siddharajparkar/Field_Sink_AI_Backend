"""Notification shapes. Kinds are the in-app events from tasks 117 and 341."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Kind = Literal["ticket_done", "approval_needed", "escalation",
               "ticket_created", "ticket_resolved", "job_assigned", "job_done",
               "review.requested", "job_on_hold", "job_resumed", "ticket_reopened"]  # 341 adds job_done and the three before it; review.requested comes from request-review


class Notification(BaseModel):
    notification_id: str
    user_id: str
    kind: Kind
    text: str
    payload: dict = Field(default_factory=dict)
    read: bool = False
    created_at: datetime


class NotificationCreate(BaseModel):
    user_id: str
    kind: Kind
    text: str
    payload: dict = Field(default_factory=dict)
