"""Модели данных"""
from dataclasses import dataclass, field
from typing import Optional, List

@dataclass
class UserSession:
    user_id: str
    email: str
    full_name: str
    role: str
    class_name: Optional[str] = None
    subject_id: Optional[str] = None
    parent_id: Optional[str] = None
    avatar_url: Optional[str] = None
    phone: Optional[str] = None
    metadata: dict = field(default_factory=dict)

class AppState:
    def __init__(self):
        self.current_user: Optional[UserSession] = None
        self.saved_accounts: List[dict] = []
        self.page = None
    def set_user(self, user: UserSession): self.current_user = user
    def clear(self): self.current_user = None

app_state = AppState()
