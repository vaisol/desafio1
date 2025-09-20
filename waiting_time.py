"""
Waiting Time Calculation Algorithm
==================================

Advanced waiting time estimation system using Monte Carlo simulation
with confidence intervals for healthcare queue management.

Features:
- Monte Carlo simulation for time estimation
- Confidence intervals (80% confidence by default)
- Dynamic updates based on real-time changes
- Buffer time for unexpected delays
- Historical data trends integration
"""

import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
from dataclasses import dataclass
import logging

from core import Patient, ServiceStatus, ServiceType
from queue_manager import QueueManager

logger = logging.getLogger(__name__)


@dataclass
class WaitingTimeEstimate:
    """Waiting time estimate with confidence intervals"""
    estimated_time: float  # minutes
    confidence_lower: float  # minutes
    confidence_upper: float  # minutes
    confidence_level: float  # 0-1 (0.8 = 80% confidence)
    calculation_time: datetime
    factors_considered: List[str]


@dataclass
class ServiceTimeDistribution:
    """Statistical distribution of service times"""
    mean_time: float
    std_deviation: float
    min_time: float
    max_time: float
    sample_size: int
    distribution_type: str  # 'normal', 'lognormal', 'exponential'


class WaitingTimeCalculator:
    """Advanced waiting time calculation system"""

    def __init__(self, queue_manager: QueueManager, confidence_level: float = 0.8):
        """
        Initialize waiting time calculator

        Args:
            queue_manager: QueueManager instance
            confidence_level: Confidence level for estimates (0-1)
        """
        self.queue_manager = queue_manager
        self.confidence_level = confidence_level
        self.default_service_distributions = self._initialize_service_distributions()

        # Historical data storage
        self.service_history = []
        self.waiting_time_history = []

        # Monte Carlo simulation parameters
        self.simulation_iterations = 1000
        self.time_quantum = 5  # minutes (smallest time unit for simulation)

    def _initialize_service_distributions(self) -> Dict[str, ServiceTimeDistribution]:
        """Initialize default service time distributions based on service types"""
        return {
            ServiceType.ROUTINE.value: ServiceTimeDistribution(
                mean_time=25, std_deviation=8, min_time=10, max_time=60,
                sample_size=100, distribution_type='normal'
            ),
            ServiceType.URGENT.value: ServiceTimeDistribution(
                mean_time=35, std_deviation=12, min_time=15, max_time=90,
                sample_size=80, distribution_type='normal'
            ),
            ServiceType.SPECIALIST.value: ServiceTimeDistribution(
                mean_time=45, std_deviation=15, min_time=20, max_time=120,
                sample_size=60, distribution_type='normal'
            ),
            ServiceType.CRITICAL.value: ServiceTimeDistribution(
                mean_time=60, std_deviation=20, min_time=30, max_time=180,
                sample_size=40, distribution_type='normal'
            )
        }

    def calculate_waiting_time(self, patient: Patient, current_queue: List[Patient],
                             resources: Dict) -> WaitingTimeEstimate:
        """
        Calculate estimated waiting time using Monte Carlo simulation

        Args:
            patient: Patient to calculate waiting time for
            current_queue: Current waiting queue
            resources: Available resources

        Returns:
            WaitingTimeEstimate with confidence intervals
        """
        calculation_start = datetime.now()

        # Get patient's position in queue
        patient_position = self._find_patient_position(patient, current_queue)

        if patient_position == -1:
            return WaitingTimeEstimate(
                estimated_time=0, confidence_lower=0, confidence_upper=0,
                confidence_level=self.confidence_level,
                calculation_time=calculation_start,
                factors_considered=['Patient not in queue']
            )

        # Run Monte Carlo simulation
        simulation_results = self._run_monte_carlo_simulation(
            patient, current_queue, resources, patient_position
        )

        # Calculate statistics
        estimated_time = np.mean(simulation_results)
        std_dev = np.std(simulation_results)

        # Calculate confidence intervals
        confidence_margin = self._calculate_confidence_margin(std_dev, len(simulation_results))
        confidence_lower = max(0, estimated_time - confidence_margin)
        confidence_upper = estimated_time + confidence_margin

        # Apply buffer for unexpected delays
        buffer_multiplier = self._calculate_buffer_multiplier(patient, current_queue)
        estimated_time *= buffer_multiplier
        confidence_lower *= buffer_multiplier
        confidence_upper *= buffer_multiplier

        # Get factors considered
        factors = self._get_calculation_factors(patient, current_queue, resources)

        return WaitingTimeEstimate(
            estimated_time=estimated_time,
            confidence_lower=confidence_lower,
            confidence_upper=confidence_upper,
            confidence_level=self.confidence_level,
            calculation_time=calculation_start,
            factors_considered=factors
        )

    def _find_patient_position(self, patient: Patient, queue: List[Patient]) -> int:
        """Find patient's position in queue"""
        for i, queue_patient in enumerate(queue):
            if queue_patient.patient_id == patient.patient_id:
                return i
        return -1

    def _run_monte_carlo_simulation(self, patient: Patient, current_queue: List[Patient],
                                   resources: Dict, patient_position: int) -> List[float]:
        """
        Run Monte Carlo simulation to estimate waiting time

        This simulates multiple possible scenarios of how long it will take
        for the patient to reach the front of the queue and receive service.
        """
        waiting_times = []

        for _ in range(self.simulation_iterations):
            simulated_wait_time = self._simulate_single_scenario(
                patient, current_queue, resources, patient_position
            )
            waiting_times.append(simulated_wait_time)

        return waiting_times

    def _simulate_single_scenario(self, patient: Patient, current_queue: List[Patient],
                                 resources: Dict, patient_position: int) -> float:
        """Simulate a single scenario of waiting time"""

        # Get service time distribution for this patient
        service_dist = self._get_service_time_distribution(patient)

        # Simulate time for patients ahead in queue
        total_wait_time = 0
        available_resources = self._get_available_resources_snapshot(resources)

        # Process patients ahead in queue
        for i in range(patient_position):
            ahead_patient = current_queue[i]

            # Check if resources are available for this patient
            resource_available = self._check_resource_availability(
                ahead_patient, available_resources
            )

            if resource_available:
                # Assign resources and simulate service time
                service_time = self._sample_service_time(ahead_patient, service_dist)
                total_wait_time += service_time

                # Update resource availability
                self._update_resource_availability(available_resources, ahead_patient, False)
            else:
                # Patient has to wait for resources
                # This is a simplified model - in reality, this would be more complex
                service_time = self._sample_service_time(ahead_patient, service_dist)
                total_wait_time += service_time * 1.5  # Penalty for resource unavailability

        return total_wait_time

    def _get_service_time_distribution(self, patient: Patient) -> ServiceTimeDistribution:
        """Get service time distribution for patient type"""
        service_key = patient.service_type.value
        return self.default_service_distributions.get(
            service_key,
            self.default_service_distributions[ServiceType.ROUTINE.value]
        )

    def _sample_service_time(self, patient: Patient, service_dist: ServiceTimeDistribution) -> float:
        """Sample a service time from the distribution"""
        if service_dist.distribution_type == 'normal':
            # Use truncated normal distribution
            while True:
                service_time = np.random.normal(service_dist.mean_time, service_dist.std_deviation)
                if service_dist.min_time <= service_time <= service_dist.max_time:
                    break
            return service_time
        elif service_dist.distribution_type == 'lognormal':
            # Log-normal distribution (good for service times)
            mu = np.log(service_dist.mean_time**2 / np.sqrt(service_dist.mean_time**2 + service_dist.std_deviation**2))
            sigma = np.sqrt(np.log(1 + (service_dist.std_deviation/service_dist.mean_time)**2))
            return np.random.lognormal(mu, sigma)
        else:
            # Default to normal
            return max(service_dist.min_time,
                      min(service_dist.max_time,
                          np.random.normal(service_dist.mean_time, service_dist.std_deviation)))

    def _get_available_resources_snapshot(self, resources: Dict) -> Dict:
        """Get snapshot of available resources for simulation"""
        return {
            'rooms': resources.get('available_rooms', 5),
            'doctors': resources.get('available_doctors', 3),
            'room_types': resources.get('room_types', {}),
            'doctor_specialties': resources.get('doctor_specialties', {})
        }

    def _check_resource_availability(self, patient: Patient, resources: Dict) -> bool:
        """Check if resources are available for patient"""
        # Simplified resource availability check
        return (resources['rooms'] > 0 and
                resources['doctors'] > 0 and
                resources['room_types'].get(str(patient.md_requirement), 0) > 0)

    def _update_resource_availability(self, resources: Dict, patient: Patient, available: bool):
        """Update resource availability after assignment"""
        if available:
            resources['rooms'] -= 1
            resources['doctors'] -= 1
            if str(patient.md_requirement) in resources['room_types']:
                resources['room_types'][str(patient.md_requirement)] -= 1
        else:
            resources['rooms'] += 1
            resources['doctors'] += 1
            if str(patient.md_requirement) in resources['room_types']:
                resources['room_types'][str(patient.md_requirement)] += 1

    def _calculate_confidence_margin(self, std_dev: float, sample_size: int) -> float:
        """Calculate confidence interval margin"""
        # Use t-distribution for small samples, normal for large samples
        if sample_size < 30:
            # t-critical value for 80% confidence, n-1 degrees of freedom
            t_critical = 1.28  # Approximation for most sample sizes
        else:
            # z-critical value for 80% confidence
            t_critical = 1.28

        standard_error = std_dev / np.sqrt(sample_size)
        return t_critical * standard_error

    def _calculate_buffer_multiplier(self, patient: Patient, current_queue: List[Patient]) -> float:
        """Calculate buffer multiplier for unexpected delays"""
        base_buffer = 1.0

        # Increase buffer for urgent patients (less predictable)
        if patient.service_type in [ServiceType.URGENT, ServiceType.CRITICAL]:
            base_buffer += 0.2

        # Increase buffer if queue is long (more variability)
        if len(current_queue) > 10:
            base_buffer += 0.1

        # Increase buffer during peak hours (assume 8-10 AM, 2-4 PM)
        current_hour = datetime.now().hour
        if (8 <= current_hour <= 10) or (14 <= current_hour <= 16):
            base_buffer += 0.15

        # Increase buffer for specialist services
        if patient.service_type == ServiceType.SPECIALIST:
            base_buffer += 0.1

        return min(base_buffer, 2.0)  # Cap at 2x normal time

    def _get_calculation_factors(self, patient: Patient, current_queue: List[Patient],
                               resources: Dict) -> List[str]:
        """Get list of factors considered in calculation"""
        factors = []

        # Queue factors
        factors.append(f"Queue position: {self._find_patient_position(patient, current_queue) + 1}")
        factors.append(f"Queue length: {len(current_queue)}")
        factors.append(f"Patient priority: {patient.priority_level}")

        # Service factors
        factors.append(f"Service type: {patient.service_type.value}")
        factors.append(f"Required specialty: {patient.md_requirement.value}")

        # Resource factors
        factors.append(f"Available rooms: {resources.get('available_rooms', 'unknown')}")
        factors.append(f"Available doctors: {resources.get('available_doctors', 'unknown')}")

        # Time factors
        current_hour = datetime.now().hour
        if 8 <= current_hour <= 10:
            factors.append("Peak hours (8-10 AM)")
        elif 14 <= current_hour <= 16:
            factors.append("Peak hours (2-4 PM)")

        # Historical factors
        avg_wait_time = self.queue_manager.metrics.average_wait_time
        if avg_wait_time > 0:
            factors.append(f"Historical avg wait: {avg_wait_time:.1f}min")

        return factors

    def update_service_distributions(self, service_history: List[Dict]):
        """Update service time distributions based on historical data"""
        for service_data in service_history:
            service_type = service_data.get('service_type')
            actual_duration = service_data.get('actual_duration')

            if service_type and actual_duration and service_type in self.default_service_distributions:
                dist = self.default_service_distributions[service_type]

                # Update running statistics
                dist.sample_size += 1
                old_mean = dist.mean_time

                # Update mean
                dist.mean_time = (old_mean * (dist.sample_size - 1) + actual_duration) / dist.sample_size

                # Update variance (simplified)
                if dist.sample_size > 1:
                    variance = ((dist.sample_size - 2) * (dist.std_deviation ** 2) +
                              (actual_duration - old_mean) * (actual_duration - dist.mean_time)) / (dist.sample_size - 1)
                    dist.std_deviation = np.sqrt(max(variance, 1))  # Minimum variance of 1

    def get_waiting_time_prediction(self, patient_id: str) -> Optional[WaitingTimeEstimate]:
        """Get waiting time prediction for specific patient"""
        # Find patient in queue
        for patient in self.queue_manager.patient_history:
            if patient.patient_id == patient_id and patient.status == ServiceStatus.WAITING:
                # Get current queue status
                queue_status = self.queue_manager.get_queue_status()
                current_queue = [p for p in self.queue_manager.patient_history
                               if p.status == ServiceStatus.WAITING]

                return self.calculate_waiting_time(patient, current_queue, queue_status)

        return None

    def get_queue_waiting_times(self) -> Dict[str, WaitingTimeEstimate]:
        """Get waiting time estimates for all patients in queue"""
        current_queue = [p for p in self.queue_manager.patient_history
                        if p.status == ServiceStatus.WAITING]

        queue_status = self.queue_manager.get_queue_status()
        waiting_times = {}

        for patient in current_queue:
            estimate = self.calculate_waiting_time(patient, current_queue, queue_status)
            waiting_times[patient.patient_id] = estimate

        return waiting_times


def calculate_waiting_time(patient: Patient, current_queue: List[Patient],
                          resources: Dict) -> WaitingTimeEstimate:
    """
    Convenience function for calculating waiting time

    This is the main function that should be called from the queue manager
    """
    calculator = WaitingTimeCalculator(queue_manager=None)  # Simplified for standalone use
    return calculator.calculate_waiting_time(patient, current_queue, resources)


if __name__ == "__main__":
    # Test the waiting time calculator
    from core import Patient, ServiceType, MDSpecialty
    from queue_manager import QueueManager, create_default_resources

    # Create test setup
    qm = QueueManager()
    rooms, doctors = create_default_resources()

    for room in rooms:
        qm.add_exam_room(room)
    for doctor in doctors:
        qm.add_medical_doctor(doctor)

    # Create test patient
    patient = Patient(
        service_type=ServiceType.URGENT,
        md_requirement=MDSpecialty.CARDIOLOGIST,
        priority_level=4
    )

    # Add some patients to queue
    test_patients = [
        Patient(service_type=ServiceType.ROUTINE, md_requirement=MDSpecialty.GENERAL),
        Patient(service_type=ServiceType.ROUTINE, md_requirement=MDSpecialty.GENERAL),
        patient,  # Our target patient
    ]

    for p in test_patients:
        qm.add_patient(p)

    # Calculate waiting time
    calculator = WaitingTimeCalculator(qm)
    queue_status = qm.get_queue_status()
    current_queue = [p for p in qm.patient_history if p.status == ServiceStatus.WAITING]

    estimate = calculator.calculate_waiting_time(patient, current_queue, queue_status)

    print("Waiting Time Estimate:")
    print(f"Estimated time: {estimate.estimated_time:.1f} minutes")
    print(f"Confidence interval: {estimate.confidence_lower:.1f} - {estimate.confidence_upper:.1f} minutes")
    print(f"Confidence level: {estimate.confidence_level*100}%")
    print("Factors considered:")
    for factor in estimate.factors_considered:
        print(f"  - {factor}")
