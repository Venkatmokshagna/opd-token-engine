from enum import Enum, IntEnum
from typing import List, Optional
from datetime import datetime, time
from pydantic import BaseModel, Field
import uuid

class TokenSource(IntEnum):
    # Lower value = Higher Priority
    EMERGENCY = 0
    PAID_PRIORITY = 1
    FOLLOW_UP = 2
    ONLINE = 3
    WALK_IN = 3  # Same priority as Online

class TokenStatus(str, Enum):
    BOOKED = "BOOKED"
    WAITLISTED = "WAITLISTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class Patient(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    phone: Optional[str] = None

class Token(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient: Patient
    source: TokenSource
    slot_id: str
    status: TokenStatus
    created_at: datetime = Field(default_factory=datetime.now)
    estimated_time: Optional[datetime] = None
    
    # helper for sorting in heap
    def __lt__(self, other):
        # Primary sort: Priority (Source)
        if self.source != other.source:
            return self.source < other.source
        # Secondary sort: Creation time (FCFS within same priority)
        return self.created_at < other.created_at

class Slot(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    doctor_id: str
    start_time: time
    end_time: time
    base_capacity: int = 10
    elastic_capacity: int = 12 # Hard limit + Buffer for emergencies
    current_tokens: List[Token] = []
    waitlist: List[Token] = []
    is_delayed: bool = False
    
    @property
    def is_full_standard(self) -> bool:
        return len(self.current_tokens) >= self.base_capacity

    @property
    def is_absolutely_full(self) -> bool:
        return len(self.current_tokens) >= self.elastic_capacity

class Doctor(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    specialization: str
    slots: List[Slot] = []
