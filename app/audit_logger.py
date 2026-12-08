"""Audit logging module for AI governance events."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Required governance event types
EVENT_USER_REQUEST_RECEIVED = "USER_REQUEST_RECEIVED"
EVENT_PII_MASKED = "PII_MASKED"
EVENT_HUMAN_REVIEW_REQUESTED = "HUMAN_REVIEW_REQUESTED"
EVENT_AI_RESPONSE_GENERATED = "AI_RESPONSE_GENERATED"
EVENT_GOVERNANCE_CONTROL_TRIGGERED = "GOVERNANCE_CONTROL_TRIGGERED"

# Keys that must never be persisted in audit logs
SENSITIVE_KEYS = {
    "password",
    "api_key",
    "apikey",
    "token",
    "secret",
    "authorization",
    "raw_message",
    "raw_input",
    "email",
    "phone",
}


def _sanitize_details(details: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Remove sensitive keys such as passwords, API keys, tokens, or raw PII."""
    if not details:
        return {}
    sanitized: Dict[str, Any] = {}
    for key, value in details.items():
        if key.lower() in SENSITIVE_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_details(value)
        else:
            sanitized[key] = value
    return sanitized


class AuditLogger:
    """Structured JSON-Lines audit logger for AI governance events."""

    def __init__(self, log_file: str = "logs/audit.log") -> None:
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_event(
        self,
        event_type: str,
        request_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Record a governance event with a UTC timestamp."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "request_id": request_id,
            "details": _sanitize_details(details),
        }
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + os.linesep)
        return entry

    def read_events(self) -> List[Dict[str, Any]]:
        """Read all recorded audit events from the log file."""
        if not self.log_file.exists():
            return []
        events: List[Dict[str, Any]] = []
        with self.log_file.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    events.append(json.loads(line))
        return events
