from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ResumeEntity:
    id: str
    user_id: str
    title: str
    original_text: str | None = None
    file_url: str | None = None
    file_hash: str | None = None
    parsed_data: dict | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
