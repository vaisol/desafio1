"""
Healthcare Queue Management System with Real-Time Animation
======================================================

A comprehensive system for managing patient queues in healthcare facilities
with real-time visualization and resource management.

Core Components:
- Multi-resource queue management
- Real-time queue visualization
- Patient notification system
- Resource allocation optimization
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Dict, Optional, Tuple
import uuid


class ServiceType(Enum):
    ROUTINE = "routine"
    URGENT = "urgent"
    SPECIALIST = "specialist"
    CRITICAL = "critical"


class ServiceStatus(Enum):
    WAITING = "waiting"
    IN_SERVICE = "in_service"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MDSpecialty(Enum):
    GENERAL = "general"
    CARDIOLOGIST = "cardiologist"
    PEDIATRIC = "pediatric"
    ORTHOPEDIC = "orthopedic"
    DERMATOLOGY = "dermatology"


class RoomType(Enum):
    STANDARD = "standard"
    CARDIAC = "cardiac"
    PEDIATRIC = "pediatric"
    SURGERY = "surgery"


@dataclass
class Patient:
    """Patient data structure for queue management"""
    patient_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    arrival_time: datetime = field(default_factory=datetime.now)
    service_type: ServiceType = ServiceType.ROUTINE
    estimated_duration: int = 30  # minutes
    priority_level: int = 1  # 1-5 (5 being highest)
    md_requirement: MDSpecialty = MDSpecialty.GENERAL
    status: ServiceStatus = ServiceStatus.WAITING
    appointment_time: Optional[datetime] = None
    contact_info: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if self.appointment_time and self.appointment_time < datetime.now():
            # Patient is late for appointment
            self.priority_level = min(5, self.priority_level + 1)


@dataclass
class ExamRoom:
    """Exam room resource management"""
    room_id: str
    is_occupied: bool = False
    patient_id: Optional[str] = None
    service_end_time: Optional[datetime] = None
    room_type: RoomType = RoomType.STANDARD
    capacity: int = 1
    equipment: List[str] = field(default_factory=list)
    maintenance_due: Optional[datetime] = None


@dataclass
class MedicalDoctor:
    """Medical doctor resource management"""
    md_id: str
    name: str = ""
    specialty: MDSpecialty = MDSpecialty.GENERAL
    is_available: bool = True
    current_patient: Optional[str] = None
    avg_consultation_time: int = 30  # minutes
    service_end_time: Optional[datetime] = None
    experience_years: int = 5
    max_patients_per_day: int = 20
    patients_seen_today: int = 0
    break_start: Optional[datetime] = None
    break_duration: int = 30  # minutes

    def is_on_break(self, current_time: datetime) -> bool:
        """Check if doctor is currently on break"""
        if not self.break_start:
            return False
        break_end = self.break_start + timedelta(minutes=self.break_duration)
        return self.break_start <= current_time <= break_end


@dataclass
class QueueMetrics:
    """Real-time queue performance metrics"""
    total_patients_waiting: int = 0
    average_wait_time: float = 0.0
    longest_wait_time: float = 0.0
    patients_per_hour: float = 0.0
    resource_utilization: Dict[str, float] = field(default_factory=dict)
    service_type_distribution: Dict[str, int] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class Notification:
    """Patient notification data structure"""
    notification_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    patient_id: str = ""
    message: str = ""
    notification_type: str = "info"  # info, warning, urgent, success
    timestamp: datetime = field(default_factory=datetime.now)
    is_read: bool = False
    priority: int = 1  # 1-5


class PriorityQueue:
    """Custom priority queue for patient management"""

    def __init__(self):
        self._queue = []
        self._index = 0

    def push(self, patient: Patient):
        """Add patient to priority queue"""
        # Priority score: (priority_level * 100) + (5 - hours_waiting) + appointment_bonus
        hours_waiting = (datetime.now() - patient.arrival_time).total_seconds() / 3600
        appointment_bonus = 50 if patient.appointment_time else 0

        priority_score = (
            patient.priority_level * 100 +
            (5 - min(hours_waiting, 5)) * 10 +
            appointment_bonus
        )

        import heapq
        heapq.heappush(self._queue, (-priority_score, self._index, patient))
        self._index += 1

    def pop(self) -> Optional[Patient]:
        """Remove and return highest priority patient"""
        if not self._queue:
            return None
        import heapq
        _, _, patient = heapq.heappop(self._queue)
        return patient

    def peek(self) -> Optional[Patient]:
        """View highest priority patient without removing"""
        if not self._queue:
            return None
        import heapq
        _, _, patient = self._queue[0]
        return patient

    def remove(self, patient_id: str) -> bool:
        """Remove specific patient from queue"""
        for i, (_, _, patient) in enumerate(self._queue):
            if patient.patient_id == patient_id:
                self._queue.pop(i)
                import heapq
                heapq.heapify(self._queue)
                return True
        return False

    def __len__(self) -> int:
        return len(self._queue)

    def get_position(self, patient_id: str) -> int:
        """Get patient's position in queue (1-based)"""
        for i, (_, _, patient) in enumerate(self._queue):
            if patient.patient_id == patient_id:
                return i + 1
        return -1
