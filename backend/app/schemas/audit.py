from datetime import datetime
from typing import Any, Optional

from app.schemas.common import ORMModel


class AuditLogOut(ORMModel):
    id: str
    actor_id: Optional[str] = None
    actor_email: Optional[str] = None
    action: str
    entity_type: str
    entity_id: str
    old_values: Optional[dict[str, Any]] = None
    new_values: Optional[dict[str, Any]] = None
    ip_address: Optional[str] = None
    timestamp: datetime
