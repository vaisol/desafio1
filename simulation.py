"""
Patient Flow Simulation and Service Duration Modeling
=====================================================

Realistic simulation system for healthcare patient flow:
- Patient arrival pattern modeling
- Service duration distributions
- Seasonal and daily variations
- Emergency case probabilities
- No-show rate modeling
- Peak hour simulations
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
import random
import logging
import threading
import time
from dataclasses import dataclass, field
import json

from core import Patient, ServiceType, MDSpecialty, ServiceStatus
from queue_manager import QueueManager
from notifications import NotificationManager, NotificationTemplate, NotificationPriority
logger = logging.getLogger(__name__)

@dataclass
class PatientProfile:
    """Patient demographic and behavior profile"""
    age_group: str  # 'child', 'adult', 'elderly'
    service_type_distribution: Dict[ServiceType, float]
    no_show_probability: float
    appointment_compliance: float  # 0-1, how likely to arrive on time
    preferred_times: List[int]  # preferred hours [9, 10, 14]


@dataclass
class ArrivalPattern:
    """Patient arrival pattern configuration"""
    name: str
    time_distribution: str  # 'normal', 'exponential', 'custom'
    mean_arrival_rate: float  # patients per hour
    std_deviation: float = 0.0
    peak_hours: List[Dict[str, float]] = field(default_factory=list)  # [{'start': 8, 'end': 10, 'multiplier': 2.0}]
    seasonal_factors: Dict[str, float] = field(default_factory=dict)  # {'summer': 1.2, 'winter': 0.8}


@dataclass
class ServiceDurationModel:
    """Service duration modeling configuration"""
    service_type: ServiceType
    distribution_type: str  # 'normal', 'lognormal', 'exponential', 'custom'
    mean_duration: float  # minutes
    std_deviation: float
    min_duration: float = 5
    max_duration: float = 180
    complexity_factors: Dict[str, float] = field(default_factory=dict)  # {'experienced_md': 0.9, 'new_patient': 1.2}


class PatientArrivalSimulator:
    """Independent patient arrival simulator that runs separately from the main application"""

    def __init__(self, queue_manager: QueueManager, notification_manager: Optional[NotificationManager] = None):
        """
        Initialize patient arrival simulator

        Args:
            queue_manager: QueueManager instance for adding patients
            notification_manager: Optional notification manager
        """
        self.queue_manager = queue_manager
        self.notification_manager = notification_manager

        # Simulation state
        self.running = False
        self.simulator_thread = None
        self.patients_added = 0
        self.total_wait_time = 0

        # Patient generation parameters
        self.arrival_interval = 2.0  # seconds between patient arrivals
        self.patient_profiles = self._initialize_patient_profiles()

        logger.info("PatientArrivalSimulator initialized")

    def _initialize_patient_profiles(self) -> Dict[str, PatientProfile]:
        """Initialize different patient demographic profiles"""
        return {
            'general': PatientProfile(
                age_group='adult',
                service_type_distribution={
                    ServiceType.ROUTINE: 0.6,
                    ServiceType.URGENT: 0.25,
                    ServiceType.SPECIALIST: 0.1,
                    ServiceType.CRITICAL: 0.05
                },
                no_show_probability=0.15,
                appointment_compliance=0.85,
                preferred_times=[9, 10, 14, 15, 16]
            ),
            'pediatric': PatientProfile(
                age_group='child',
                service_type_distribution={
                    ServiceType.ROUTINE: 0.7,
                    ServiceType.URGENT: 0.2,
                    ServiceType.SPECIALIST: 0.08,
                    ServiceType.CRITICAL: 0.02
                },
                no_show_probability=0.2,
                appointment_compliance=0.7,
                preferred_times=[9, 10, 15, 16]
            ),
            'geriatric': PatientProfile(
                age_group='elderly',
                service_type_distribution={
                    ServiceType.ROUTINE: 0.5,
                    ServiceType.URGENT: 0.3,
                    ServiceType.SPECIALIST: 0.18,
                    ServiceType.CRITICAL: 0.02
                },
                no_show_probability=0.25,
                appointment_compliance=0.75,
                preferred_times=[8, 9, 10, 14]
            )
        }

    def _generate_patient(self) -> Patient:
        """Generate a single patient with realistic characteristics"""
        # Choose random profile
        profile = random.choice(list(self.patient_profiles.values()))

        # Determine service type based on distribution
        service_type = random.choices(
            list(profile.service_type_distribution.keys()),
            weights=list(profile.service_type_distribution.values())
        )[0]

        # Determine specialty based on service type
        specialty_weights = {
            ServiceType.ROUTINE: {MDSpecialty.GENERAL: 0.8, MDSpecialty.CARDIOLOGIST: 0.1, MDSpecialty.PEDIATRIC: 0.1},
            ServiceType.URGENT: {MDSpecialty.GENERAL: 0.6, MDSpecialty.CARDIOLOGIST: 0.2, MDSpecialty.ORTHOPEDIC: 0.2},
            ServiceType.SPECIALIST: {MDSpecialty.CARDIOLOGIST: 0.3, MDSpecialty.PEDIATRIC: 0.3, MDSpecialty.ORTHOPEDIC: 0.2, MDSpecialty.DERMATOLOGY: 0.2},
            ServiceType.CRITICAL: {MDSpecialty.GENERAL: 0.5, MDSpecialty.CARDIOLOGIST: 0.3, MDSpecialty.ORTHOPEDIC: 0.2}
        }

        md_requirement = random.choices(
            list(specialty_weights[service_type].keys()),
            weights=list(specialty_weights[service_type].values())
        )[0]

        # Calculate priority level
        priority_level = 1
        if service_type == ServiceType.URGENT:
            priority_level = random.choices([3, 4, 5], weights=[0.4, 0.4, 0.2])[0]
        elif service_type == ServiceType.CRITICAL:
            priority_level = 5
        elif service_type == ServiceType.SPECIALIST:
            priority_level = random.choices([2, 3], weights=[0.7, 0.3])[0]

        # Generate estimated duration (4 seconds = 4 minutes for demo)
        estimated_duration = 4  # 4 minutes for demo

        patient = Patient(
            arrival_time=datetime.now(),
            service_type=service_type,
            estimated_duration=estimated_duration,
            priority_level=priority_level,
            md_requirement=md_requirement,
            status=ServiceStatus.WAITING
        )

        return patient

    def start_simulation(self, duration_minutes: int = 60):
        """
        Start patient arrival simulation

        Args:
            duration_minutes: How long to run simulation (default 60 minutes)
        """
        if self.running:
            logger.warning("Patient arrival simulation already running")
            return

        self.running = True
        self.patients_added = 0
        self.total_wait_time = 0

        def simulation_worker():
            logger.info(f"Starting patient arrival simulation for {duration_minutes} minutes")
            start_time = datetime.now()

            while (datetime.now() - start_time).total_seconds() / 60 < duration_minutes and self.running:
                try:
                    # Generate patient
                    patient = self._generate_patient()

                    # Add to queue
                    success = self.queue_manager.add_patient(patient)

                    if success:
                        self.patients_added += 1
                        logger.info(f"🆕 Patient {patient.patient_id} arrived - {patient.service_type.value} - Priority {patient.priority_level}")

                        # Get queue position for logging
                        position = self.queue_manager.get_patient_position(patient.patient_id)
                        logger.info(f"   📍 Queue position: {position}")

                        # Calculate and log wait time estimate
                        queue_status = self.queue_manager.get_queue_status()
                        estimated_wait = queue_status['metrics'].average_wait_time
                        logger.info(f"   ⏱️  Estimated wait time: {estimated_wait:.1f} minutes")

                        # Send notification if manager available
                        if self.notification_manager:
                            from notifications import notify_position_update
                            notify_position_update(self.notification_manager, patient, position, estimated_wait)

                        # Force GUI update by triggering queue manager update
                        self.queue_manager._update_metrics()
                        logger.debug(f"   🔄 GUI update triggered for patient {patient.patient_id}")

                    else:
                        logger.warning(f"❌ Failed to add patient {patient.patient_id}")

                except Exception as e:
                    logger.error(f"Error in patient arrival simulation: {e}")
                    import traceback
                    logger.debug(f"Traceback: {traceback.format_exc()}")

                # Wait for next patient arrival
                logger.debug(f"Sleeping for {self.arrival_interval} seconds before next patient")
                time.sleep(self.arrival_interval)

            logger.info(f"Patient arrival simulation completed. Added {self.patients_added} patients.")

        self.simulator_thread = threading.Thread(target=simulation_worker, daemon=True)
        self.simulator_thread.start()
        logger.info("Patient arrival simulation thread started")

    def stop_simulation(self):
        """Stop the patient arrival simulation"""
        logger.info("Stopping patient arrival simulation...")
        self.running = False
        if self.simulator_thread:
            self.simulator_thread.join(timeout=5)
        logger.info("Patient arrival simulation stopped")

    def get_simulation_stats(self) -> Dict[str, Any]:
        """Get current simulation statistics"""
        queue_status = self.queue_manager.get_queue_status()
        return {
            'simulation_running': self.running,
            'patients_added': self.patients_added,
            'current_queue_length': queue_status['queue_length'],
            'average_wait_time': queue_status['metrics'].average_wait_time,
            'total_wait_time': self.total_wait_time,
            'patients_per_minute': self.patients_added / max(1, (datetime.now() - datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds() / 60)
        }


class PatientFlowSimulator:
    """Comprehensive patient flow simulation system"""

    def __init__(self, queue_manager: QueueManager, notification_manager: Optional[NotificationManager] = None):
        """
        Initialize patient flow simulator

        Args:
            queue_manager: QueueManager instance for adding simulated patients
            notification_manager: Optional notification manager for sending alerts
        """
        self.queue_manager = queue_manager
        self.notification_manager = notification_manager

        # Simulation state
        self.simulation_running = False
        self.simulation_thread = None
        self.simulation_speed = 1.0  # 1.0 = real time, 2.0 = 2x faster

        # Patient generation parameters
        self.patient_profiles = self._initialize_patient_profiles()
        self.arrival_patterns = self._initialize_arrival_patterns()
        self.service_models = self._initialize_service_models()

        # Historical data for modeling
        self.arrival_history = []
        self.service_history = []

        # Simulation parameters
        self.random_seed = 42
        self.current_date = datetime.now().date()

    def _initialize_patient_profiles(self) -> Dict[str, PatientProfile]:
        """Initialize different patient demographic profiles"""
        return {
            'general': PatientProfile(
                age_group='adult',
                service_type_distribution={
                    ServiceType.ROUTINE: 0.6,
                    ServiceType.URGENT: 0.25,
                    ServiceType.SPECIALIST: 0.1,
                    ServiceType.CRITICAL: 0.05
                },
                no_show_probability=0.15,
                appointment_compliance=0.85,
                preferred_times=[9, 10, 14, 15, 16]
            ),
            'pediatric': PatientProfile(
                age_group='child',
                service_type_distribution={
                    ServiceType.ROUTINE: 0.7,
                    ServiceType.URGENT: 0.2,
                    ServiceType.SPECIALIST: 0.08,
                    ServiceType.CRITICAL: 0.02
                },
                no_show_probability=0.2,
                appointment_compliance=0.7,
                preferred_times=[9, 10, 15, 16]
            ),
            'geriatric': PatientProfile(
                age_group='elderly',
                service_type_distribution={
                    ServiceType.ROUTINE: 0.5,
                    ServiceType.URGENT: 0.3,
                    ServiceType.SPECIALIST: 0.18,
                    ServiceType.CRITICAL: 0.02
                },
                no_show_probability=0.25,
                appointment_compliance=0.75,
                preferred_times=[8, 9, 10, 14]
            )
        }

    def _initialize_arrival_patterns(self) -> Dict[str, ArrivalPattern]:
        """Initialize different arrival patterns for various scenarios"""
        return {
            'normal_day': ArrivalPattern(
                name='Normal Business Day',
                time_distribution='normal',
                mean_arrival_rate=8.0,  # 8 patients per hour
                std_deviation=2.0,
                peak_hours=[
                    {'start': 8, 'end': 10, 'multiplier': 1.5},
                    {'start': 14, 'end': 16, 'multiplier': 1.3}
                ],
                seasonal_factors={'spring': 1.0, 'summer': 0.9, 'fall': 1.0, 'winter': 1.1}
            ),
            'busy_day': ArrivalPattern(
                name='Busy Day',
                time_distribution='normal',
                mean_arrival_rate=12.0,
                std_deviation=3.0,
                peak_hours=[
                    {'start': 8, 'end': 11, 'multiplier': 2.0},
                    {'start': 13, 'end': 17, 'multiplier': 1.8}
                ],
                seasonal_factors={'spring': 1.0, 'summer': 1.2, 'fall': 1.0, 'winter': 0.8}
            ),
            'emergency_scenario': ArrivalPattern(
                name='Emergency Situation',
                time_distribution='exponential',
                mean_arrival_rate=15.0,
                peak_hours=[
                    {'start': 9, 'end': 12, 'multiplier': 2.5},
                    {'start': 15, 'end': 18, 'multiplier': 2.0}
                ]
            )
        }

    def _initialize_service_models(self) -> Dict[ServiceType, ServiceDurationModel]:
        """Initialize service duration models for different service types"""
        return {
            ServiceType.ROUTINE: ServiceDurationModel(
                service_type=ServiceType.ROUTINE,
                distribution_type='normal',
                mean_duration=25,
                std_deviation=8,
                min_duration=10,
                max_duration=60,
                complexity_factors={
                    'new_patient': 1.3,
                    'experienced_md': 0.85,
                    'follow_up': 0.7,
                    'complex_case': 1.5
                }
            ),
            ServiceType.URGENT: ServiceDurationModel(
                service_type=ServiceType.URGENT,
                distribution_type='normal',
                mean_duration=35,
                std_deviation=12,
                min_duration=15,
                max_duration=90,
                complexity_factors={
                    'trauma': 1.8,
                    'experienced_md': 0.8,
                    'acute_condition': 1.4
                }
            ),
            ServiceType.SPECIALIST: ServiceDurationModel(
                service_type=ServiceType.SPECIALIST,
                distribution_type='lognormal',
                mean_duration=45,
                std_deviation=15,
                min_duration=20,
                max_duration=120,
                complexity_factors={
                    'specialist_required': 1.0,
                    'experienced_md': 0.75,
                    'complex_diagnosis': 1.6,
                    'consultation': 0.8
                }
            ),
            ServiceType.CRITICAL: ServiceDurationModel(
                service_type=ServiceType.CRITICAL,
                distribution_type='exponential',
                mean_duration=60,
                std_deviation=20,
                min_duration=30,
                max_duration=180,
                complexity_factors={
                    'life_threatening': 2.0,
                    'immediate_care': 1.5,
                    'emergency_team': 1.2
                }
            )
        }

    def generate_patient_flow(self, simulation_hours: int = 8, pattern_name: str = 'normal_day',
                             patient_profile: str = 'general', callback: Optional[Callable] = None) -> List[Patient]:
        """
        Generate realistic patient flow simulation

        Args:
            simulation_hours: Number of hours to simulate
            pattern_name: Arrival pattern to use
            patient_profile: Patient demographic profile to use
            callback: Optional callback function for each generated patient

        Returns:
            List of generated patients
        """
        random.seed(self.random_seed)
        np.random.seed(self.random_seed)

        pattern = self.arrival_patterns.get(pattern_name, self.arrival_patterns['normal_day'])
        profile = self.patient_profiles.get(patient_profile, self.patient_profiles['general'])

        generated_patients = []
        current_time = datetime.now()

        for hour in range(simulation_hours):
            # Calculate arrival rate for this hour
            arrival_rate = self._calculate_hourly_arrival_rate(pattern, current_time + timedelta(hours=hour))

            # Generate patients for this hour
            num_patients = np.random.poisson(arrival_rate)

            for _ in range(num_patients):
                patient = self._generate_single_patient(profile, current_time + timedelta(hours=hour))
                generated_patients.append(patient)

                if callback:
                    callback(patient)

                # Record arrival
                self.arrival_history.append({
                    'patient_id': patient.patient_id,
                    'arrival_time': patient.arrival_time,
                    'service_type': patient.service_type.value,
                    'priority': patient.priority_level
                })

        return generated_patients

    def _calculate_hourly_arrival_rate(self, pattern: ArrivalPattern, current_time: datetime) -> float:
        """Calculate arrival rate for a specific hour"""
        base_rate = pattern.mean_arrival_rate

        # Apply peak hour multiplier
        current_hour = current_time.hour
        for peak in pattern.peak_hours:
            if peak['start'] <= current_hour < peak['end']:
                base_rate *= peak['multiplier']
                break

        # Apply seasonal factor
        season = self._get_season(current_time.month)
        if season in pattern.seasonal_factors:
            base_rate *= pattern.seasonal_factors[season]

        return base_rate

    def _get_season(self, month: int) -> str:
        """Get season based on month"""
        if month in [12, 1, 2]:
            return 'winter'
        elif month in [3, 4, 5]:
            return 'spring'
        elif month in [6, 7, 8]:
            return 'summer'
        else:
            return 'fall'

    def _generate_single_patient(self, profile: PatientProfile, arrival_time: datetime) -> Patient:
        """Generate a single patient based on profile"""
        # Determine service type based on distribution
        service_type = random.choices(
            list(profile.service_type_distribution.keys()),
            weights=list(profile.service_type_distribution.values())
        )[0]

        # Determine specialty based on service type
        specialty_weights = {
            ServiceType.ROUTINE: {MDSpecialty.GENERAL: 0.8, MDSpecialty.CARDIOLOGIST: 0.1, MDSpecialty.PEDIATRIC: 0.1},
            ServiceType.URGENT: {MDSpecialty.GENERAL: 0.6, MDSpecialty.CARDIOLOGIST: 0.2, MDSpecialty.ORTHOPEDIC: 0.2},
            ServiceType.SPECIALIST: {MDSpecialty.CARDIOLOGIST: 0.3, MDSpecialty.PEDIATRIC: 0.3, MDSpecialty.ORTHOPEDIC: 0.2, MDSpecialty.DERMATOLOGY: 0.2},
            ServiceType.CRITICAL: {MDSpecialty.GENERAL: 0.5, MDSpecialty.CARDIOLOGIST: 0.3, MDSpecialty.ORTHOPEDIC: 0.2}
        }

        md_requirement = random.choices(
            list(specialty_weights[service_type].keys()),
            weights=list(specialty_weights[service_type].values())
        )[0]

        # Calculate priority level
        priority_level = 1
        if service_type == ServiceType.URGENT:
            priority_level = random.choices([3, 4, 5], weights=[0.4, 0.4, 0.2])[0]
        elif service_type == ServiceType.CRITICAL:
            priority_level = 5
        elif service_type == ServiceType.SPECIALIST:
            priority_level = random.choices([2, 3], weights=[0.7, 0.3])[0]

        # Generate service duration
        estimated_duration = self._generate_service_duration(service_type)

        patient = Patient(
            arrival_time=arrival_time,
            service_type=service_type,
            estimated_duration=estimated_duration,
            priority_level=priority_level,
            md_requirement=md_requirement,
            status=ServiceStatus.WAITING
        )

        return patient

    def _generate_service_duration(self, service_type: ServiceType) -> int:
        """Generate service duration based on service type model"""
        model = self.service_models.get(service_type)
        if not model:
            return 30  # Default duration

        duration = 0

        if model.distribution_type == 'normal':
            duration = np.random.normal(model.mean_duration, model.std_deviation)
        elif model.distribution_type == 'lognormal':
            # Log-normal distribution parameters
            mu = np.log(model.mean_duration**2 / np.sqrt(model.mean_duration**2 + model.std_deviation**2))
            sigma = np.sqrt(np.log(1 + (model.std_deviation/model.mean_duration)**2))
            duration = np.random.lognormal(mu, sigma)
        elif model.distribution_type == 'exponential':
            duration = np.random.exponential(model.mean_duration)
        else:
            duration = model.mean_duration

        # Apply complexity factors
        complexity_multiplier = 1.0
        for factor, multiplier in model.complexity_factors.items():
            if random.random() < 0.3:  # 30% chance of complexity factor
                complexity_multiplier *= multiplier

        duration *= complexity_multiplier

        # Clamp to min/max bounds
        duration = max(model.min_duration, min(model.max_duration, duration))

        return int(duration)

    def model_service_times(self, historical_data: List[Dict] = None) -> Dict[ServiceType, Dict[str, float]]:
        """
        Model service times based on historical data or generate synthetic data

        Args:
            historical_data: Optional historical service time data

        Returns:
            Dictionary with service time statistics for each service type
        """
        if historical_data:
            return self._analyze_historical_service_times(historical_data)
        else:
            return self._generate_synthetic_service_times()

    def _analyze_historical_service_times(self, historical_data: List[Dict]) -> Dict[ServiceType, Dict[str, float]]:
        """Analyze historical service time data"""
        service_stats = {}

        for service_type in ServiceType:
            type_data = [d for d in historical_data if d.get('service_type') == service_type.value]

            if type_data:
                durations = [d['actual_duration'] for d in type_data if 'actual_duration' in d]

                if durations:
                    service_stats[service_type] = {
                        'mean': np.mean(durations),
                        'median': np.median(durations),
                        'std': np.std(durations),
                        'min': np.min(durations),
                        'max': np.max(durations),
                        'count': len(durations)
                    }

        return service_stats

    def _generate_synthetic_service_times(self) -> Dict[ServiceType, Dict[str, float]]:
        """Generate synthetic service time statistics"""
        synthetic_data = []

        # Generate synthetic historical data
        for _ in range(1000):
            service_type = random.choice(list(ServiceType))
            model = self.service_models.get(service_type, self.service_models[ServiceType.ROUTINE])

            # Generate duration using the model
            duration = self._generate_service_duration(service_type)

            synthetic_data.append({
                'service_type': service_type.value,
                'actual_duration': duration,
                'patient_id': f'synthetic_{_}'
            })

        return self._analyze_historical_service_times(synthetic_data)

    def start_realistic_simulation(self, duration_hours: int = 4, pattern_name: str = 'normal_day',
                                  patients_per_hour: int = 10, real_time: bool = False):
        """
        Start a realistic simulation with patient generation and queue management

        Args:
            duration_hours: How long to run simulation
            pattern_name: Arrival pattern to use
            patients_per_hour: Average patients per hour
            real_time: If True, run in real time; if False, run as fast as possible
        """
        if self.simulation_running:
            logger.warning("Simulation already running")
            return

        self.simulation_running = True

        def simulation_worker():
            logger.info(f"Starting realistic simulation for {duration_hours} hours")

            start_time = datetime.now()
            patients_generated = 0

            while (datetime.now() - start_time).total_seconds() / 3600 < duration_hours and self.simulation_running:

                # Generate patients based on pattern
                current_hour = datetime.now().hour
                pattern = self.arrival_patterns.get(pattern_name, self.arrival_patterns['normal_day'])

                # Calculate arrival rate for current hour
                arrival_rate = self._calculate_hourly_arrival_rate(pattern, datetime.now())
                actual_rate = arrival_rate / (3600 / self.queue_manager.update_interval)  # Adjust for update frequency

                if random.random() < actual_rate:
                    # Generate a patient
                    profile = random.choice(list(self.patient_profiles.values()))
                    patient = self._generate_single_patient(profile, datetime.now())

                    # Add to queue
                    success = self.queue_manager.add_patient(patient)
                    if success:
                        patients_generated += 1
                        logger.info(f"Generated patient {patient.patient_id} (Total: {patients_generated})")

                        # Send notification if manager available
                        if self.notification_manager:
                            from notifications import notify_position_update
                            position = self.queue_manager.get_patient_position(patient.patient_id)
                            if position > 0:
                                notify_position_update(self.notification_manager, patient, position, 0)

                # Wait based on real_time setting
                if real_time:
                    time.sleep(1 / self.simulation_speed)
                else:
                    time.sleep(0.1)  # Small delay for fast simulation

            logger.info(f"Simulation completed. Generated {patients_generated} patients")

        self.simulation_thread = threading.Thread(target=simulation_worker, daemon=True)
        self.simulation_thread.start()

    def stop_simulation(self):
        """Stop the current simulation"""
        self.simulation_running = False
        if self.simulation_thread:
            self.simulation_thread.join(timeout=5)
        logger.info("Simulation stopped")

    def get_simulation_stats(self) -> Dict[str, Any]:
        """Get current simulation statistics"""
        return {
            'simulation_running': self.simulation_running,
            'patients_arrived': len(self.arrival_history),
            'services_completed': len([p for p in self.queue_manager.patient_history
                                     if p.status == ServiceStatus.COMPLETED]),
            'current_queue_length': len(self.queue_manager.patient_queue),
            'average_wait_time': self.queue_manager.metrics.average_wait_time,
            'peak_hours_active': self._is_peak_hour()
        }

    def _is_peak_hour(self) -> bool:
        """Check if current time is peak hour"""
        current_hour = datetime.now().hour
        return (8 <= current_hour <= 10) or (14 <= current_hour <= 16)

    def export_simulation_data(self, filename: str):
        """Export simulation data to JSON file"""
        data = {
            'arrival_history': self.arrival_history,
            'service_history': self.service_history,
            'simulation_stats': self.get_simulation_stats(),
            'export_time': datetime.now().isoformat()
        }

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)

        logger.info(f"Simulation data exported to {filename}")


def generate_patient_flow() -> List[Patient]:
    """
    Convenience function to generate patient flow

    Returns:
        List of generated patients for testing
    """
    simulator = PatientFlowSimulator(None)
    return simulator.generate_patient_flow(simulation_hours=2, pattern_name='normal_day')


def model_service_times() -> Dict[ServiceType, Dict[str, float]]:
    """
    Convenience function to model service times

    Returns:
        Dictionary with service time statistics
    """
    simulator = PatientFlowSimulator(None)
    return simulator.model_service_times()


if __name__ == "__main__":
    # Test the simulation system
    from queue_manager import create_default_resources

    # Create queue manager
    qm = QueueManager()
    rooms, doctors = create_default_resources()

    for room in rooms:
        qm.add_exam_room(room)
    for doctor in doctors:
        qm.add_medical_doctor(doctor)

    qm.start_monitoring()

    # Create simulator
    simulator = PatientFlowSimulator(qm)

    # Start simulation
    print("Starting patient flow simulation...")
    simulator.start_realistic_simulation(duration_hours=1, real_time=False)

    # Wait for some patients to be generated
    import time
    time.sleep(10)

    # Get stats
    stats = simulator.get_simulation_stats()
    print(f"Simulation stats: {stats}")

    # Stop simulation
    simulator.stop_simulation()
    qm.stop_monitoring()

    print("Simulation test completed")
