from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class Job:
    title: str
    company_name: str
    location: str
    url: str
    created_at: int
    remote: bool = False
    tags: List[str] = field(default_factory=list)
    description: str = ""

    @property
    def post_date(self) -> str:
        """Return the timestamp in a readable YYYY-MM-DD format"""
        return datetime.fromtimestamp(self.created_at).strftime("%Y-%m-%d")