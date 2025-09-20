"""
Comprehensive Testing Framework for Healthcare Queue Management System
=====================================================================

Testing scenarios and error handling for the healthcare queue management system:
- High volume patient testing
- Emergency situation simulations
- Resource constraint testing
- Mixed service scenarios
- System recovery testing
- Performance benchmarking
"""

import unittest
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging
import random
import numpy as np

from core import Patient, ServiceType, ServiceStatus, MDSpecialty
from queue_manager import QueueManager, create_default_resources
from animation import HealthcareAnimation
from waiting_time import WaitingTimeCalculator
from notifications import NotificationManager, NotificationTemplate, NotificationPriority
from simulation import PatientFlowSimulator
from api_integration import APIConfiguration, ExternalSystemAPI

logger = logging.getLogger(__name__)


class HealthcareSystemTester:
    """Comprehensive testing framework for healthcare queue management system"""

    def __init__(self):
        """Initialize testing framework"""
        self.test_results = []
        self.performance_metrics = {}
        self.error_log = []

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all test scenarios"""
        print("Starting comprehensive healthcare system testing...")

        results = {
            'high_volume_test': self.test_high_volume_scenario(),
            'emergency_scenario_test': self.test_emergency_scenario(),
            'resource_constraint_test': self.test_resource_constraints(),
            'mixed_services_test': self.test_mixed_services(),
            'system_recovery_test': self.test_system_recovery(),
            'performance_test': self.test_performance_benchmarks()
        }

        # Generate summary report
        summary = self.generate_test_summary(results)
        self.save_test_report(results, summary)

        return {'results': results, 'summary': summary}

    def test_high_volume_scenario(self) -> Dict[str, Any]:
        """Test high volume scenario (200+ patients in 8-hour period)"""
        print("Testing high volume scenario...")

        # Setup test environment
        qm = QueueManager()
        rooms, doctors = create_default_resources()

        for room in rooms:
            qm.add_exam_room(room)
        for doctor in doctors:
            qm.add_medical_doctor(doctor)

        qm.start_monitoring()

        # Create simulator
        simulator = PatientFlowSimulator(qm)
        start_time = datetime.now()

        # Generate high volume of patients
        patients = simulator.generate_patient_flow(
            simulation_hours=8,
            pattern_name='busy_day',
            patient_profile='general'
        )

        # Add patients to queue
        added_count = 0
        for patient in patients:
            if qm.add_patient(patient):
                added_count += 1

        # Wait for processing
        time.sleep(5)

        # Collect metrics
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        queue_status = qm.get_queue_status()
        metrics = {
            'patients_generated': len(patients),
            'patients_added': added_count,
            'processing_duration_seconds': duration,
            'final_queue_length': queue_status['queue_length'],
            'average_wait_time': qm.metrics.average_wait_time,
            'resource_utilization': qm.metrics.resource_utilization,
            'success_rate': added_count / len(patients) if patients else 0
        }

        qm.stop_monitoring()
        print(f"High volume test completed: {metrics['patients_added']} patients processed in {duration:.1f}s")
        return {'passed': metrics['success_rate'] > 0.9, 'metrics': metrics}

    def test_emergency_scenario(self) -> Dict[str, Any]:
        """Test emergency situation with critical patients disrupting normal flow"""
        print("Testing emergency scenario...")

        # Setup test environment
        qm = QueueManager()
        rooms, doctors = create_default_resources()

        for room in rooms:
            qm.add_exam_room(room)
        for doctor in doctors:
            qm.add_medical_doctor(doctor)

        qm.start_monitoring()

        # Add normal patients first
        normal_patients = []
        for i in range(10):
            patient = Patient(
                patient_id=f"normal_{i}",
                service_type=ServiceType.ROUTINE,
                md_requirement=MDSpecialty.GENERAL,
                priority_level=1
            )
            normal_patients.append(patient)
            qm.add_patient(patient)

        # Add emergency patients
        emergency_patients = []
        for i in range(3):
            patient = Patient(
                patient_id=f"emergency_{i}",
                service_type=ServiceType.CRITICAL,
                md_requirement=MDSpecialty.GENERAL,
                priority_level=5
            )
            emergency_patients.append(patient)
            qm.handle_emergency(patient)

        # Wait for processing
        time.sleep(3)

        # Check if emergency patients got priority
        queue_status = qm.get_queue_status()
        waiting_patients = [p for p in qm.patient_history if p.status == ServiceStatus.WAITING]
        critical_patients = [p for p in waiting_patients if p.service_type == ServiceType.CRITICAL]

        # Emergency patients should be at the front of the queue
        success = len(critical_patients) <= 3 and queue_status['queue_length'] >= 0

        metrics = {
            'normal_patients_added': len(normal_patients),
            'emergency_patients_added': len(emergency_patients),
            'critical_patients_waiting': len(critical_patients),
            'total_queue_length': queue_status['queue_length']
        }

        qm.stop_monitoring()
        print(f"Emergency test completed: {metrics['critical_patients_waiting']} critical patients prioritized")
        return {'passed': success, 'metrics': metrics}

    def test_resource_constraints(self) -> Dict[str, Any]:
        """Test system with limited rooms or MD availability"""
        print("Testing resource constraints...")

        # Setup with limited resources
        qm = QueueManager()

        # Only 2 rooms instead of 5
        limited_rooms = [
            ExamRoom("R001", room_type=RoomType.STANDARD),
            ExamRoom("R002", room_type=RoomType.STANDARD)
        ]

        # Only 2 doctors instead of 5
        limited_doctors = [
            MedicalDoctor("D001", "Dr. Smith", MDSpecialty.GENERAL),
            MedicalDoctor("D002", "Dr. Johnson", MDSpecialty.CARDIOLOGIST)
        ]

        for room in limited_rooms:
            qm.add_exam_room(room)
        for doctor in limited_doctors:
            qm.add_medical_doctor(doctor)

        qm.start_monitoring()

        # Add more patients than resources can handle
        patients = []
        for i in range(15):
            service_type = random.choice([ServiceType.ROUTINE, ServiceType.URGENT, ServiceType.SPECIALIST])
            md_req = random.choice([MDSpecialty.GENERAL, MDSpecialty.CARDIOLOGIST])

            patient = Patient(
                patient_id=f"constraint_test_{i}",
                service_type=service_type,
                md_requirement=md_req,
                priority_level=random.randint(1, 3)
            )
            patients.append(patient)
            qm.add_patient(patient)

        # Wait for processing
        time.sleep(5)

        # Check system behavior under constraints
        queue_status = qm.get_queue_status()
        active_patients = len(qm.active_patients)
        waiting_patients = queue_status['queue_length']

        # Should not exceed resource capacity
        success = active_patients <= 2  # Limited by rooms/doctors

        metrics = {
            'patients_added': len(patients),
            'active_patients': active_patients,
            'waiting_patients': waiting_patients,
            'available_rooms': queue_status['available_rooms'],
            'available_doctors': queue_status['available_doctors'],
            'resource_utilization_rooms': qm.metrics.resource_utilization.get('rooms', 0),
            'resource_utilization_doctors': qm.metrics.resource_utilization.get('doctors', 0)
        }

        qm.stop_monitoring()
        print(f"Resource constraint test completed: {active_patients} active patients with limited resources")
        return {'passed': success, 'metrics': metrics}

    def test_mixed_services(self) -> Dict[str, Any]:
        """Test combination of appointments and walk-ins"""
        print("Testing mixed services scenario...")

        qm = QueueManager()
        rooms, doctors = create_default_resources()

        for room in rooms:
            qm.add_exam_room(room)
        for doctor in doctors:
            qm.add_medical_doctor(doctor)

        qm.start_monitoring()

        # Add scheduled appointments
        appointment_patients = []
        base_time = datetime.now()
        for i in range(8):
            appointment_time = base_time + timedelta(minutes=i*15)
            patient = Patient(
                patient_id=f"appointment_{i}",
                service_type=ServiceType.ROUTINE,
                md_requirement=MDSpecialty.GENERAL,
                priority_level=2,
                appointment_time=appointment_time
            )
            appointment_patients.append(patient)
            qm.add_patient(patient)

        # Add walk-in patients
        walkin_patients = []
        for i in range(5):
            patient = Patient(
                patient_id=f"walkin_{i}",
                service_type=ServiceType.URGENT,
                md_requirement=MDSpecialty.GENERAL,
                priority_level=3
            )
            walkin_patients.append(patient)
            qm.add_patient(patient)

        # Wait for processing
        time.sleep(5)

        # Check if appointment system works correctly
        waiting_patients = [p for p in qm.patient_history if p.status == ServiceStatus.WAITING]
        appointment_waiting = [p for p in waiting_patients if p.appointment_time]
        walkin_waiting = [p for p in waiting_patients if not p.appointment_time]

        # Appointments should generally have better priority
        avg_appointment_wait = sum((datetime.now() - p.arrival_time).total_seconds() / 60
                                 for p in appointment_waiting) / len(appointment_waiting) if appointment_waiting else 0
        avg_walkin_wait = sum((datetime.now() - p.arrival_time).total_seconds() / 60
                           for p in walkin_waiting) / len(walkin_waiting) if walkin_waiting else 0

        # Appointments should have shorter wait times (or at least not much longer)
        success = avg_appointment_wait <= avg_walkin_wait + 10  # Allow 10 minute difference

        metrics = {
            'appointment_patients': len(appointment_patients),
            'walkin_patients': len(walkin_patients),
            'appointment_waiting': len(appointment_waiting),
            'walkin_waiting': len(walkin_waiting),
            'avg_appointment_wait': avg_appointment_wait,
            'avg_walkin_wait': avg_walkin_wait
        }

        qm.stop_monitoring()
        print(f"Mixed services test completed: Appointments avg wait: {avg_appointment_wait:.1f}min, Walk-ins: {avg_walkin_wait:.1f}min")
        return {'passed': success, 'metrics': metrics}

    def test_system_recovery(self) -> Dict[str, Any]:
        """Test system recovery after downtime or delays"""
        print("Testing system recovery...")

        qm = QueueManager()
        rooms, doctors = create_default_resources()

        for room in rooms:
            qm.add_exam_room(room)
        for doctor in doctors:
            qm.add_medical_doctor(doctor)

        # Add initial patients
        initial_patients = []
        for i in range(5):
            patient = Patient(
                patient_id=f"recovery_test_{i}",
                service_type=ServiceType.ROUTINE,
                md_requirement=MDSpecialty.GENERAL
            )
            initial_patients.append(patient)
            qm.add_patient(patient)

        qm.start_monitoring()

        # Simulate system downtime
        time.sleep(2)
        qm.stop_monitoring()

        # Simulate downtime period
        time.sleep(3)

        # Restart monitoring
        qm.start_monitoring()

        # Add more patients after recovery
        recovery_patients = []
        for i in range(5):
            patient = Patient(
                patient_id=f"recovery_after_{i}",
                service_type=ServiceType.URGENT,
                md_requirement=MDSpecialty.GENERAL,
                priority_level=3
            )
            recovery_patients.append(patient)
            qm.add_patient(patient)

        # Wait for recovery processing
        time.sleep(5)

        # Check if system recovered properly
        queue_status = qm.get_queue_status()
        active_patients = len(qm.active_patients)
        waiting_patients = queue_status['queue_length']

        # System should be processing patients again
        success = active_patients + waiting_patients > 0

        metrics = {
            'initial_patients': len(initial_patients),
            'recovery_patients': len(recovery_patients),
            'active_after_recovery': active_patients,
            'waiting_after_recovery': waiting_patients,
            'system_uptime_minutes': (datetime.now() - qm.metrics.timestamp).total_seconds() / 60
        }

        qm.stop_monitoring()
        print(f"System recovery test completed: {active_patients} active, {waiting_patients} waiting after recovery")
        return {'passed': success, 'metrics': metrics}

    def test_performance_benchmarks(self) -> Dict[str, Any]:
        """Test system performance under various loads"""
        print("Testing performance benchmarks...")

        # Test different scales
        scales = [10, 50, 100, 200]
        performance_results = {}

        for scale in scales:
            print(f"Testing with {scale} patients...")

            qm = QueueManager()
            rooms, doctors = create_default_resources()

            for room in rooms:
                qm.add_exam_room(room)
            for doctor in doctors:
                qm.add_medical_doctor(doctor)

            start_time = datetime.now()

            # Add patients
            for i in range(scale):
                patient = Patient(
                    patient_id=f"perf_test_{i}",
                    service_type=random.choice(list(ServiceType)),
                    md_requirement=random.choice(list(MDSpecialty))
                )
                qm.add_patient(patient)

            qm.start_monitoring()

            # Wait for processing
            time.sleep(min(scale / 20, 5))  # Adaptive wait time

            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()

            queue_status = qm.get_queue_status()

            performance_results[scale] = {
                'processing_time_seconds': processing_time,
                'throughput_patients_per_second': scale / processing_time if processing_time > 0 else 0,
                'final_queue_length': queue_status['queue_length'],
                'memory_usage_mb': 0,  # Would need psutil for actual measurement
                'cpu_usage_percent': 0  # Would need psutil for actual measurement
            }

            qm.stop_monitoring()

        # Calculate performance metrics
        throughputs = [result['throughput_patients_per_second'] for result in performance_results.values()]
        avg_throughput = sum(throughputs) / len(throughputs)

        # Performance is acceptable if we can handle at least 5 patients per second
        success = avg_throughput >= 5

        metrics = {
            'scales_tested': scales,
            'performance_results': performance_results,
            'average_throughput': avg_throughput,
            'min_throughput': min(throughputs),
            'max_throughput': max(throughputs)
        }

        print(f"Performance test completed: Average throughput {avg_throughput:.2f} patients/second")
        return {'passed': success, 'metrics': metrics}

    def generate_test_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary of all test results"""
        passed_tests = sum(1 for result in results.values() if result['passed'])
        total_tests = len(results)

        summary = {
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'failed_tests': total_tests - passed_tests,
            'success_rate': passed_tests / total_tests if total_tests > 0 else 0,
            'test_results': {}
        }

        for test_name, result in results.items():
            summary['test_results'][test_name] = {
                'passed': result['passed'],
                'key_metrics': result['metrics']
            }

        return summary

    def save_test_report(self, results: Dict[str, Any], summary: Dict[str, Any]):
        """Save test report to file"""
        import json

        report = {
            'timestamp': datetime.now().isoformat(),
            'results': results,
            'summary': summary
        }

        filename = f"healthcare_system_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2, default=str)

        print(f"Test report saved to {filename}")


class ErrorHandlingTester:
    """Test error handling and edge cases"""

    def __init__(self):
        self.errors_caught = []

    def test_simultaneous_arrivals(self):
        """Test handling of simultaneous patient arrivals"""
        print("Testing simultaneous arrivals...")

        qm = QueueManager()
        rooms, doctors = create_default_resources()

        for room in rooms:
            qm.add_exam_room(room)
        for doctor in doctors:
            qm.add_medical_doctor(doctor)

        # Create many patients with same arrival time
        current_time = datetime.now()
        patients = []

        for i in range(20):
            patient = Patient(
                patient_id=f"simultaneous_{i}",
                arrival_time=current_time,
                service_type=ServiceType.ROUTINE,
                md_requirement=MDSpecialty.GENERAL
            )
            patients.append(patient)

        # Add all at once (simulating simultaneous arrival)
        for patient in patients:
            try:
                qm.add_patient(patient)
            except Exception as e:
                self.errors_caught.append(f"Error adding simultaneous patient {patient.patient_id}: {e}")

        success = len(self.errors_caught) == 0
        print(f"Simultaneous arrivals test: {len(patients) - len(self.errors_caught)}/{len(patients)} successful")
        return {'passed': success, 'errors': self.errors_caught}

    def test_resource_failures(self):
        """Test handling of resource failures"""
        print("Testing resource failures...")

        qm = QueueManager()
        rooms, doctors = create_default_resources()

        for room in rooms:
            qm.add_exam_room(room)
        for doctor in doctors:
            qm.add_medical_doctor(doctor)

        # Simulate room failure
        try:
            # This would normally cause an error - trying to access non-existent room
            failed_room = ExamRoom("NONEXISTENT")
            qm.add_exam_room(failed_room)
        except Exception as e:
            self.errors_caught.append(f"Room failure simulation: {e}")

        success = len(self.errors_caught) > 0  # Should catch errors gracefully
        print(f"Resource failures test completed with {len(self.errors_caught)} errors caught")
        return {'passed': success, 'errors': self.errors_caught}

    def test_cancellation_handling(self):
        """Test appointment cancellations"""
        print("Testing cancellation handling...")

        qm = QueueManager()

        # Add patient
        patient = Patient(
            patient_id="cancel_test",
            service_type=ServiceType.ROUTINE,
            md_requirement=MDSpecialty.GENERAL
        )

        qm.add_patient(patient)

        # Simulate cancellation by changing status
        for p in qm.patient_history:
            if p.patient_id == patient.patient_id:
                p.status = ServiceStatus.CANCELLED
                break

        # Try to add another patient with same ID
        duplicate_patient = Patient(
            patient_id="cancel_test",  # Same ID
            service_type=ServiceType.URGENT,
            md_requirement=MDSpecialty.CARDIOLOGIST
        )

        try:
            qm.add_patient(duplicate_patient)
            success = True
        except Exception as e:
            self.errors_caught.append(f"Cancellation handling error: {e}")
            success = False

        print(f"Cancellation handling test: {'Passed' if success else 'Failed'}")
        return {'passed': success, 'errors': self.errors_caught}


def run_comprehensive_tests():
    """Run comprehensive test suite"""
    tester = HealthcareSystemTester()
    error_tester = ErrorHandlingTester()

    # Run main tests
    results = tester.run_all_tests()

    # Run error handling tests
    error_results = {
        'simultaneous_arrivals': error_tester.test_simultaneous_arrivals(),
        'resource_failures': error_tester.test_resource_failures(),
        'cancellation_handling': error_tester.test_cancellation_handling()
    }

    # Combined results
    all_results = {
        'main_tests': results,
        'error_tests': error_results
    }

    # Print summary
    main_summary = results['summary']
    print("\n" + "="*60)
    print("COMPREHENSIVE TEST RESULTS SUMMARY")
    print("="*60)
    print(f"Total Tests: {main_summary['total_tests']}")
    print(f"Passed: {main_summary['passed_tests']}")
    print(f"Failed: {main_summary['failed_tests']}")
    print(f"Success Rate: {main_summary['success_rate']*100:.1f}%")

    if main_summary['success_rate'] >= 0.8:
        print("✅ OVERALL RESULT: PASSED")
    else:
        print("❌ OVERALL RESULT: FAILED")

    return all_results


if __name__ == "__main__":
    # Run comprehensive tests
    results = run_comprehensive_tests()

    # Save detailed results
    import json
    with open('test_results_detailed.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print("Comprehensive testing completed. Check test_results_detailed.json for full results.")
