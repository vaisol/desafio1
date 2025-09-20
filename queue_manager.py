"""
Queue Management System
=====================

Handles multi-resource queue management for healthcare facilities:
- Patient queue management with priority handling
- Resource allocation and scheduling
- Real-time queue updates
- Emergency case handling
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from collections import defaultdict

from core import (
    Patient, ExamRoom, MedicalDoctor, QueueMetrics,
    Notification, PriorityQueue, ServiceStatus,
    ServiceType, MDSpecialty, RoomType
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class QueueManager:
    """Main queue management system"""

    def __init__(self):
        self.patient_queue = PriorityQueue()
        self.completed_patients = []
        self.active_patients = {}  # patient_id -> current service info

        # Resource management
        self.exam_rooms: Dict[str, ExamRoom] = {}
        self.medical_doctors: Dict[str, MedicalDoctor] = {}

        # Statistics and metrics
        self.metrics = QueueMetrics()
        self.patient_history = []

        # Threading
        self._lock = threading.Lock()
        self._running = False
        self._monitor_thread = None

        # Callbacks for notifications
        self.notification_callbacks = []

    def add_exam_room(self, room: ExamRoom):
        """Add an exam room to the system"""
        with self._lock:
            self.exam_rooms[room.room_id] = room
            logger.info(f"Added exam room: {room.room_id}")

    def add_medical_doctor(self, doctor: MedicalDoctor):
        """Add a medical doctor to the system"""
        with self._lock:
            self.medical_doctors[doctor.md_id] = doctor
            logger.info(f"Added medical doctor: {doctor.md_id}")

    def add_patient(self, patient: Patient) -> bool:
        """Add patient to queue"""
        with self._lock:
            if patient.status != ServiceStatus.WAITING:
                logger.warning(f"Patient {patient.patient_id} is not in waiting status")
                return False

            self.patient_queue.push(patient)
            self.patient_history.append(patient)
            self._update_metrics()
            logger.info(f"Added patient {patient.patient_id} to queue")

            # Trigger notifications
            self._notify_position_update(patient.patient_id)
            return True

    def get_next_patient(self) -> Optional[Patient]:
        """Get next patient from queue without removing"""
        return self.patient_queue.peek()

    def assign_patient_to_resources(self, patient_id: Optional[str] = None) -> bool:
        """Assign patient to available resources"""
        with self._lock:
            # Get patient to serve
            if patient_id:
                # Find specific patient in queue
                target_patient = None
                for i, (_, _, patient) in enumerate(self.patient_queue._queue):
                    if patient.patient_id == patient_id:
                        target_patient = patient
                        # Remove from queue
                        self.patient_queue._queue.pop(i)
                        import heapq
                        heapq.heapify(self.patient_queue._queue)
                        break

                if not target_patient:
                    logger.warning(f"Patient {patient_id} not found in queue")
                    return False
            else:
                # Get next patient from queue
                target_patient = self.patient_queue.pop()
                if not target_patient:
                    logger.info("No patients in queue")
                    return False

            # Find available resources
            room, doctor = self._find_available_resources(target_patient)
            if not room or not doctor:
                # Put patient back in queue
                if not patient_id:  # Only if we popped from queue
                    self.patient_queue.push(target_patient)
                logger.warning(f"No available resources for patient {target_patient.patient_id}")
                return False

            # Assign resources
            room.is_occupied = True
            room.patient_id = target_patient.patient_id
            room.service_end_time = datetime.now() + timedelta(minutes=target_patient.estimated_duration)

            doctor.is_available = False
            doctor.current_patient = target_patient.patient_id
            doctor.service_end_time = datetime.now() + timedelta(minutes=target_patient.estimated_duration)
            doctor.patients_seen_today += 1

            # Update patient status
            target_patient.status = ServiceStatus.IN_SERVICE
            self.active_patients[target_patient.patient_id] = {
                'room_id': room.room_id,
                'doctor_id': doctor.md_id,
                'start_time': datetime.now(),
                'estimated_end': room.service_end_time
            }

            self._update_metrics()
            logger.info(f"Assigned patient {target_patient.patient_id} to room {room.room_id} and doctor {doctor.md_id}")

            # Send notifications
            self._notify_service_start(target_patient.patient_id, room.room_id, doctor.md_id)
            return True

    def _find_available_resources(self, patient: Patient) -> Tuple[Optional[ExamRoom], Optional[MedicalDoctor]]:
        """Find available resources for patient"""
        # Filter rooms by type compatibility
        compatible_rooms = []
        for room in self.exam_rooms.values():
            if not room.is_occupied and self._room_compatible_with_patient(room, patient):
                # Check if room maintenance is due
                if room.maintenance_due and room.maintenance_due <= datetime.now():
                    continue
                compatible_rooms.append(room)

        # Filter doctors by specialty and availability
        compatible_doctors = []
        for doctor in self.medical_doctors.values():
            if (doctor.is_available and
                doctor.specialty == patient.md_requirement and
                not doctor.is_on_break(datetime.now()) and
                doctor.patients_seen_today < doctor.max_patients_per_day):
                compatible_doctors.append(doctor)

        if not compatible_rooms or not compatible_doctors:
            return None, None

        # Simple resource allocation - could be optimized
        return compatible_rooms[0], compatible_doctors[0]

    def _room_compatible_with_patient(self, room: ExamRoom, patient: Patient) -> bool:
        """Check if room is compatible with patient requirements"""
        # Define room-patient compatibility matrix
        compatibility = {
            RoomType.STANDARD: [MDSpecialty.GENERAL, MDSpecialty.CARDIOLOGIST, MDSpecialty.ORTHOPEDIC],
            RoomType.CARDIAC: [MDSpecialty.CARDIOLOGIST],
            RoomType.PEDIATRIC: [MDSpecialty.PEDIATRIC],
            RoomType.SURGERY: [MDSpecialty.GENERAL, MDSpecialty.ORTHOPEDIC]
        }

        return patient.md_requirement in compatibility.get(room.room_type, [])

    def complete_service(self, patient_id: str) -> bool:
        """Complete service for patient and free resources"""
        with self._lock:
            if patient_id not in self.active_patients:
                logger.warning(f"Patient {patient_id} not found in active patients")
                return False

            service_info = self.active_patients[patient_id]
            room_id = service_info['room_id']
            doctor_id = service_info['doctor_id']

            # Free resources
            if room_id in self.exam_rooms:
                room = self.exam_rooms[room_id]
                room.is_occupied = False
                room.patient_id = None
                room.service_end_time = None

            if doctor_id in self.medical_doctors:
                doctor = self.medical_doctors[doctor_id]
                doctor.is_available = True
                doctor.current_patient = None
                doctor.service_end_time = None

            # Update patient status
            if patient_id in [p.patient_id for p in self.patient_history]:
                for patient in self.patient_history:
                    if patient.patient_id == patient_id:
                        patient.status = ServiceStatus.COMPLETED
                        break

            # Remove from active patients
            del self.active_patients[patient_id]
            self.completed_patients.append(patient_id)

            self._update_metrics()
            logger.info(f"Completed service for patient {patient_id}")

            # Send completion notification
            self._notify_service_complete(patient_id)
            return True

    def handle_emergency(self, patient: Patient) -> bool:
        """Handle emergency patient - highest priority"""
        patient.priority_level = 5
        patient.service_type = ServiceType.CRITICAL
        return self.add_patient(patient)

    def get_queue_status(self) -> Dict:
        """Get current queue status"""
        with self._lock:
            return {
                'queue_length': len(self.patient_queue),
                'active_patients': len(self.active_patients),
                'available_rooms': sum(1 for room in self.exam_rooms.values() if not room.is_occupied),
                'available_doctors': sum(1 for doctor in self.medical_doctors.values() if doctor.is_available),
                'metrics': self.metrics
            }

    def get_patient_position(self, patient_id: str) -> int:
        """Get patient's position in queue"""
        return self.patient_queue.get_position(patient_id)

    def _update_metrics(self):
        """Update queue performance metrics"""
        current_time = datetime.now()

        # Calculate waiting times
        waiting_patients = [p for p in self.patient_history if p.status == ServiceStatus.WAITING]
        if waiting_patients:
            wait_times = [(current_time - p.arrival_time).total_seconds() / 60 for p in waiting_patients]
            self.metrics.average_wait_time = sum(wait_times) / len(wait_times)
            self.metrics.longest_wait_time = max(wait_times)

        self.metrics.total_patients_waiting = len(self.patient_queue)
        self.metrics.timestamp = current_time

        # Resource utilization
        total_rooms = len(self.exam_rooms)
        occupied_rooms = sum(1 for room in self.exam_rooms.values() if room.is_occupied)
        self.metrics.resource_utilization['rooms'] = occupied_rooms / total_rooms if total_rooms > 0 else 0

        total_doctors = len(self.medical_doctors)
        occupied_doctors = sum(1 for doctor in self.medical_doctors.values() if not doctor.is_available)
        self.metrics.resource_utilization['doctors'] = occupied_doctors / total_doctors if total_doctors > 0 else 0

        # Service type distribution
        self.metrics.service_type_distribution = defaultdict(int)
        for patient in self.patient_history:
            if patient.status == ServiceStatus.WAITING:
                self.metrics.service_type_distribution[patient.service_type.value] += 1

    def start_monitoring(self):
        """Start background monitoring thread"""
        if self._running:
            return

        self._running = True
        self._monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("Started queue monitoring")

    def stop_monitoring(self):
        """Stop background monitoring"""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join()
        logger.info("Stopped queue monitoring")

    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self._running:
            try:
                # Check for completed services
                current_time = datetime.now()
                for patient_id, service_info in list(self.active_patients.items()):
                    if service_info['estimated_end'] <= current_time:
                        self.complete_service(patient_id)

                # Update metrics
                self._update_metrics()

                time.sleep(30)  # Update every 30 seconds

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(60)  # Wait longer on error

    # Notification system
    def add_notification_callback(self, callback):
        """Add callback for notifications"""
        self.notification_callbacks.append(callback)

    def _notify_position_update(self, patient_id: str):
        """Notify patient of position update"""
        position = self.get_patient_position(patient_id)
        notification = Notification(
            patient_id=patient_id,
            message=f"Your position in queue: {position}",
            notification_type="info",
            priority=2
        )
        self._send_notification(notification)

    def _notify_service_start(self, patient_id: str, room_id: str, doctor_id: str):
        """Notify patient that service is starting"""
        notification = Notification(
            patient_id=patient_id,
            message=f"Your service is starting in room {room_id} with Dr. {doctor_id}",
            notification_type="success",
            priority=5
        )
        self._send_notification(notification)

    def _notify_service_complete(self, patient_id: str):
        """Notify patient that service is complete"""
        notification = Notification(
            patient_id=patient_id,
            message="Your service has been completed. Thank you!",
            notification_type="success",
            priority=3
        )
        self._send_notification(notification)

    def _send_notification(self, notification: Notification):
        """Send notification to all callbacks"""
        for callback in self.notification_callbacks:
            try:
                callback(notification)
            except Exception as e:
                logger.error(f"Error sending notification: {e}")


# Utility functions for resource setup
def create_default_resources():
    """Create default exam rooms and doctors"""
    # Create exam rooms
    rooms = [
        ExamRoom("R001", room_type=RoomType.STANDARD),
        ExamRoom("R002", room_type=RoomType.STANDARD),
        ExamRoom("R003", room_type=RoomType.CARDIAC),
        ExamRoom("R004", room_type=RoomType.PEDIATRIC),
        ExamRoom("R005", room_type=RoomType.SURGERY),
    ]

    # Create doctors
    doctors = [
        MedicalDoctor("D001", "Dr. Smith", MDSpecialty.GENERAL, avg_consultation_time=25),
        MedicalDoctor("D002", "Dr. Johnson", MDSpecialty.CARDIOLOGIST, avg_consultation_time=35),
        MedicalDoctor("D003", "Dr. Williams", MDSpecialty.PEDIATRIC, avg_consultation_time=30),
        MedicalDoctor("D004", "Dr. Brown", MDSpecialty.ORTHOPEDIC, avg_consultation_time=40),
        MedicalDoctor("D005", "Dr. Davis", MDSpecialty.GENERAL, avg_consultation_time=28),
    ]

    return rooms, doctors
