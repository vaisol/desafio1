"""
Brazilian Healthcare Queue Management - Core Data Structures
==========================================================

Updated model with Brazilian healthcare exams and improved queue distribution.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Dict, Optional, Set
import uuid


class ExamType(Enum):
    """Brazilian healthcare exams with Portuguese names"""
    EXAMES_LABORATORIAIS = "exames_laboratoriais"  # 10 min
    AUDIOMETRIA = "audiometria"  # 8 min
    CONSULTA_OCUPACIONAL = "consulta_ocupacional"  # 15 min
    CONSULTA_OFTALMOLOGICA = "consulta_oftalmologica"  # 15 min
    ELETROCARDIOGRAMA = "eletrocardiograma"  # 8 min
    ELETROENCEFALOGRAMA = "eletroencefalograma"  # 20 min
    ESPIROMETRIA = "espirometria"  # 10 min
    RX = "rx"  # 8 min
    TESTE_ERGOMETRICO = "teste_ergometrico"  # 25 min
    TVI_ACUIDADE_VISUAL = "tvi_acuidade_visual"  # 6 min


# Exam durations in minutes
EXAM_DURATIONS = {
    ExamType.EXAMES_LABORATORIAIS: 10,
    ExamType.AUDIOMETRIA: 8,
    ExamType.CONSULTA_OCUPACIONAL: 15,
    ExamType.CONSULTA_OFTALMOLOGICA: 15,
    ExamType.ELETROCARDIOGRAMA: 8,
    ExamType.ELETROENCEFALOGRAMA: 20,
    ExamType.ESPIROMETRIA: 10,
    ExamType.RX: 8,
    ExamType.TESTE_ERGOMETRICO: 25,
    ExamType.TVI_ACUIDADE_VISUAL: 6
}

# Exam display names in Portuguese
EXAM_NAMES = {
    ExamType.EXAMES_LABORATORIAIS: "Exames Laboratoriais",
    ExamType.AUDIOMETRIA: "Audiometria",
    ExamType.CONSULTA_OCUPACIONAL: "Consulta Ocupacional",
    ExamType.CONSULTA_OFTALMOLOGICA: "Consulta Oftalmológica",
    ExamType.ELETROCARDIOGRAMA: "Eletrocardiograma",
    ExamType.ELETROENCEFALOGRAMA: "Eletroencefalograma",
    ExamType.ESPIROMETRIA: "Espirometria",
    ExamType.RX: "RX",
    ExamType.TESTE_ERGOMETRICO: "Teste Ergométrico",
    ExamType.TVI_ACUIDADE_VISUAL: "TVI - Teste de Acuidade Visual"
}


class ClientCategory(Enum):
    """Client categories with priority ranking"""
    # Highest priority
    PCD = ("PCD", 5)
    IDOSO = ("Idoso", 5)
    # High priority
    DEMISSIONAL = ("Demissional", 4)
    # Medium priority
    PERIODICO = ("Periódico", 3)
    MUDANCA_FUNCAO = ("Mudança de Função", 3)
    RETORNO_TRABALHO = ("Retorno ao Trabalho", 3)
    # Low priority
    ADMISSIONAL = ("Admissional", 2)

    def __init__(self, description, priority):
        self.description = description
        self.priority = priority

class ServiceStatus(Enum):
    WAITING = "waiting"
    IN_SERVICE = "in_service"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class StaffType(Enum):
    NURSE = "nurse"
    MD = "md"
    TECHNICIAN = "technician"


class PrerequisiteType(Enum):
    NONE = "none"
    FASTING = "fasting"
    URINE_SAMPLE = "urine_ready"
    STOOL_SAMPLE = "stool_ready"
    AUDIOMETRIA_COMPLETED = "audiometria_completed"
    ACUIDADE_VISUAL_COMPLETED = "acuidade_visual_completed"


@dataclass
class Prerequisite:
    """Patient exam prerequisite"""
    type: PrerequisiteType
    required: bool = True
    completed: bool = False
    notes: str = ""


@dataclass
class Patient:
    """Patient with Brazilian healthcare exam"""
    patient_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    arrival_time: datetime = field(default_factory=datetime.now)
    exam_type: ExamType = ExamType.CONSULTA_OCUPACIONAL
    category: ClientCategory = ClientCategory.ADMISSIONAL
    status: ServiceStatus = ServiceStatus.WAITING
    appointment_time: Optional[datetime] = None
    prerequisites: List[Prerequisite] = field(default_factory=list)
    completed_exams: Set[ExamType] = field(default_factory=set)
    assigned_room: Optional[str] = None

    @property
    def priority_level(self) -> int:
        """Get priority level from category"""
        return self.category.priority

    @property
    def estimated_duration(self) -> int:
        """Get exam duration in minutes"""
        return EXAM_DURATIONS.get(self.exam_type, 15)
    
    @property
    def exam_name(self) -> str:
        """Get Portuguese exam name"""
        return EXAM_NAMES.get(self.exam_type, self.exam_type.value)
    
    def has_completed_prerequisites(self) -> bool:
        """Check if all required prerequisites are completed"""
        return all(p.completed for p in self.prerequisites if p.required)
    
    def get_missing_prerequisites(self) -> List[Prerequisite]:
        """Get list of missing prerequisites"""
        return [p for p in self.prerequisites if p.required and not p.completed]


@dataclass
class Staff:
    """Healthcare staff"""
    staff_id: str
    name: str
    staff_type: StaffType
    is_available: bool = True
    current_patient: Optional[str] = None
    service_end_time: Optional[datetime] = None
    specialties: List[ExamType] = field(default_factory=list)


@dataclass
class ExamRoom:
    """Exam room for specific procedures"""
    room_id: str
    exam_types: List[ExamType]
    is_occupied: bool = False
    assigned_staff: Optional[Staff] = None
    current_patient: Optional[str] = None
    service_end_time: Optional[datetime] = None
    equipment: List[str] = field(default_factory=list)
    
    def can_serve_patient(self, patient: Patient) -> bool:
        """Check if room can serve the patient"""
        if self.is_occupied or not self.assigned_staff:
            return False
        
        if not self.assigned_staff.is_available:
            return False
            
        return patient.exam_type in self.exam_types


@dataclass
class ExamQueue:
    """Queue for specific exam types"""
    queue_id: str
    exam_types: List[ExamType]
    patients: List[Patient] = field(default_factory=list)
    max_capacity: int = 50
    first_patient_service_start: Optional[datetime] = None
    
    def add_patient(self, patient: Patient) -> bool:
        """Add patient to queue"""
        if len(self.patients) >= self.max_capacity:
            return False
        
        if patient.exam_type not in self.exam_types:
            return False
        
        # Check if queue was empty (new first patient)
        was_empty = len(self.patients) == 0
        
        # Insert based on priority and arrival time
        inserted = False
        for i, existing_patient in enumerate(self.patients):
            if (patient.priority_level > existing_patient.priority_level or
                (patient.priority_level == existing_patient.priority_level and
                 patient.arrival_time < existing_patient.arrival_time)):
                self.patients.insert(i, patient)
                inserted = True
                # If inserted at position 0, start service countdown
                if i == 0:
                    self.first_patient_service_start = datetime.now()
                break
        
        if not inserted:
            self.patients.append(patient)
            # If this is the first patient, start service countdown
            if was_empty:
                self.first_patient_service_start = datetime.now()
        
        return True

    def get_next_patient(self) -> Optional[Patient]:
        """Get next patient who has completed prerequisites"""
        for patient in self.patients:
            if patient.has_completed_prerequisites():
                return patient
        return None
    

    
    def get_estimated_wait_time(self) -> float:
        """Calculate estimated wait time for last patient in queue"""
        if not self.patients:
            return 0.0
        
        # Return wait time of last patient (sum of all durations)
        return sum(patient.estimated_duration for patient in self.patients)
    
    def get_individual_wait_time(self, target_patient_id: str) -> float:
        """Calculate waiting time = sum of all previous patients' durations + my duration"""
        wait_time = 0.0
        
        for patient in self.patients:
            wait_time += patient.estimated_duration
            if patient.patient_id == target_patient_id:
                return wait_time
        
        return 0.0
    
    def start_first_patient_service(self):
        """Mark that the first patient's service has started"""
        if self.patients:
            self.first_patient_service_start = datetime.now()
    
    def remove_patient(self, patient_id: str) -> bool:
        """Remove patient from queue"""
        for i, patient in enumerate(self.patients):
            if patient.patient_id == patient_id:
                # If removing first patient, reset service start time
                if i == 0:
                    self.first_patient_service_start = None
                    # If there are more patients, start service for new first patient
                    if len(self.patients) > 1:
                        self.first_patient_service_start = datetime.now()
                
                self.patients.pop(i)
                return True
        return False





def create_sample_patient(exam_type: ExamType, category: ClientCategory = ClientCategory.ADMISSIONAL) -> Patient:
    """Create sample patient with realistic prerequisites"""
    patient = Patient(exam_type=exam_type, category=category)
    
    # Add prerequisites based on exam type
    if exam_type == ExamType.EXAMES_LABORATORIAIS:
        patient.prerequisites = [
            Prerequisite(PrerequisiteType.FASTING, required=True)
        ]
    elif exam_type == ExamType.TESTE_ERGOMETRICO:
        patient.prerequisites = [
            Prerequisite(PrerequisiteType.FASTING, required=False)
        ]
    else:
        patient.prerequisites = [
            Prerequisite(PrerequisiteType.NONE)
        ]
    
    return patient