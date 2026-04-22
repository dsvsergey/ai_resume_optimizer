from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class JobEntity:
    id: str
    user_id: str
    job_text: str
    job_text_hash: str
    company_name: str | None = None
    requirements: dict | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
