"""
Healthcare Queue Management System - Main Application
=====================================================

Comprehensive healthcare facility queue management system with real-time
animation, patient notifications, and resource optimization.

This application integrates all components:
- Queue management with priority handling
- Real-time animation and visualization
- Patient notification system
- Waiting time prediction with Monte Carlo simulation
- Patient flow simulation
- External API integration
- Comprehensive testing framework

Usage:
    python main.py [mode]

Modes:
    demo - Run demo with sample data
    simulation - Run full simulation
    test - Run comprehensive tests
    interactive - Start interactive mode
"""

import sys
import time
import threading
import argparse
import logging
from datetime import datetime
from typing import Dict, Any, List

# Import all system components
from core import Patient, ServiceType, ServiceStatus, MDSpecialty
from queue_manager import QueueManager, create_default_resources
from animation import HealthcareAnimation
from waiting_time import WaitingTimeCalculator
from notifications import NotificationManager, NotificationPreferences, NotificationChannel
from simulation import PatientFlowSimulator, PatientArrivalSimulator
from api_integration import APIConfiguration, ExternalSystemAPI
from testing_framework import HealthcareSystemTester, run_comprehensive_tests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HealthcareQueueApplication:
    """Main healthcare queue management application"""

    def __init__(self, mode: str = 'demo'):
        """
        Initialize the healthcare queue application

        Args:
            mode: Application mode ('demo', 'simulation', 'test', 'interactive')
        """
        self.mode = mode
        self.running = False

        # Initialize core components
        self.queue_manager = QueueManager()
        self.notification_manager = NotificationManager()
        self.patient_simulator = PatientArrivalSimulator(self.queue_manager, self.notification_manager)

        # Animation (optional, only in demo/interactive mode)
        self.animation = None

        # API integration (optional)
        self.api_integrator = None

        logger.info(f"Healthcare Queue Application initialized in {mode} mode")

    def setup_resources(self):
        """Setup default healthcare resources"""
        logger.info("Setting up healthcare resources...")

        # Create default resources
        rooms, doctors = create_default_resources()

        # Add resources to queue manager
        for room in rooms:
            self.queue_manager.add_exam_room(room)

        for doctor in doctors:
            self.queue_manager.add_medical_doctor(doctor)

        logger.info(f"Added {len(rooms)} exam rooms and {len(doctors)} medical doctors")

    def setup_notifications(self):
        """Setup notification system"""
        logger.info("Setting up notification system...")

        # Start notification processing
        self.notification_manager.start_processing()

        # Add notification callback to queue manager
        def handle_notification(notification):
            logger.info(f"Notification: {notification.message}")

        self.queue_manager.add_notification_callback(handle_notification)
        logger.info("Notification system ready")

    def setup_api_integration(self):
        """Setup external API integration (optional)"""
        try:
            # Create API configuration
            api_config = APIConfiguration(
                base_url="https://api.example-healthcare.com",
                api_key="demo-key",
                sync_interval=300
            )

            # Create integrator
            self.api_integrator = ExternalSystemAPI(self.queue_manager, api_config)

            logger.info("API integration configured (demo mode)")
        except Exception as e:
            logger.warning(f"API integration setup failed: {e}")

    def start_monitoring(self):
        """Start queue monitoring"""
        logger.info("Starting queue monitoring...")
        self.queue_manager.start_monitoring()

    def stop_monitoring(self):
        """Stop queue monitoring"""
        logger.info("Stopping queue monitoring...")
        self.queue_manager.stop_monitoring()
        self.notification_manager.stop_processing()

    def run_realistic_demo(self):
        """Run realistic demonstration with gradual patient arrivals"""
        logger.info("Starting realistic healthcare queue demonstration...")

        try:
            # Setup systems
            self.setup_resources()
            self.setup_notifications()
            self.start_monitoring()

            # Start animation with faster updates (0.5s) for smooth visualization
            self.animation = HealthcareAnimation(self.queue_manager, update_interval=500)

            # Create realistic patient flow
            logger.info("Starting realistic patient flow simulation...")

            # Define realistic appointment schedule for a morning clinic
            appointment_schedule = self._generate_realistic_appointment_schedule()

            total_patients = len(appointment_schedule)
            logger.info(f"Scheduling {total_patients} appointments throughout the day")

            # Process appointments gradually
            for i, (appointment_time, patient_data) in enumerate(appointment_schedule):
                # Wait 2 seconds between patient arrivals
                time.sleep(2)

                service_type, specialty, priority, appointment_time_str = patient_data

                # Create patient with appointment time
                patient = Patient(
                    service_type=service_type,
                    md_requirement=specialty,
                    priority_level=priority,
                    appointment_time=appointment_time
                )

                # Add patient to queue
                if self.queue_manager.add_patient(patient):
                    logger.info(f"✓ Added patient {patient.patient_id} - {service_type.value} appointment at {appointment_time_str}")
                    logger.info(f"  Queue position: {self.queue_manager.get_queue_status()['queue_length']}")
                else:
                    logger.warning(f"✗ Failed to add patient {patient.patient_id}")
                    logger.warning(f"  Patient status: {patient.status}, Required: {ServiceStatus.WAITING}")

    def run_patient_arrival_demo(self):
        """Run patient arrival demonstration with independent simulator"""
        logger.info("Starting patient arrival demonstration...")

        try:
            # Setup systems
            self.setup_resources()
            self.setup_notifications()
            self.start_monitoring()

            # Start animation with 0.5s updates for smooth visualization
            self.animation = HealthcareAnimation(self.queue_manager, update_interval=500)

            # Start patient arrival simulation (30 minutes default)
            logger.info("Starting patient arrival simulation...")
            self.patient_simulator.start_simulation(duration_minutes=30)

            # Monitor simulation with periodic logging
            last_log_time = datetime.now()
            log_interval = 10  # Log every 10 seconds

            logger.info("Patient arrival demo running. Close animation window to exit.")

            # Keep running until animation is closed
            while self.animation.running:
                current_time = datetime.now()

                # Periodic logging
                if (current_time - last_log_time).total_seconds() >= log_interval:
                    stats = self.patient_simulator.get_simulation_stats()
                    logger.info(f"📊 Simulation Status - Patients Added: {stats['patients_added']}, "
                              f"Queue Length: {stats['current_queue_length']}, "
                              f"Avg Wait: {stats['average_wait_time']:.1f}min")
                    last_log_time = current_time

                time.sleep(0.5)  # Check every 0.5 seconds

        except KeyboardInterrupt:
            logger.info("Patient arrival demo interrupted by user")
        except Exception as e:
            logger.error(f"Error in patient arrival demo mode: {e}")
        finally:
            self.cleanup()

    def run_demo(self):
        """Run basic demo mode"""
        logger.info("Starting basic demo mode...")
        self.run_patient_arrival_demo()

    def run_simulation(self):
        """Run full simulation mode"""
        logger.info("Starting healthcare queue simulation...")

        try:
            # Setup systems
            self.setup_resources()
            self.setup_notifications()
            self.start_monitoring()

            # Start realistic simulation
            logger.info("Starting patient flow simulation...")
            self.patient_simulator.start_realistic_simulation(
                duration_hours=2,
                pattern_name='normal_day',
                real_time=True
            )

            # Start animation
            self.animation = HealthcareAnimation(self.queue_manager, update_interval=1000)

            logger.info("Simulation running. Close animation window to exit.")

            # Keep running until animation is closed
            while self.animation.running and self.patient_simulator.simulation_running:
                time.sleep(1)

        except KeyboardInterrupt:
            logger.info("Simulation interrupted by user")
        except Exception as e:
            logger.error(f"Error in simulation mode: {e}")
        finally:
            self.cleanup()

    def run_tests(self):
        """Run comprehensive test suite"""
        logger.info("Running comprehensive test suite...")

        # Run all tests
        results = run_comprehensive_tests()

        # Print results summary
        if 'main_tests' in results and 'summary' in results['main_tests']:
            summary = results['main_tests']['summary']
            print("\n" + "="*60)
            print("TEST RESULTS SUMMARY")
            print("="*60)
            print(f"Total Tests: {summary['total_tests']}")
            print(f"Passed: {summary['passed_tests']}")
            print(f"Failed: {summary['failed_tests']}")
            print(f"Success Rate: {summary['success_rate']*100:.1f}%")

            if summary['success_rate'] >= 0.8:
                print("✅ OVERALL RESULT: PASSED")
            else:
                print("❌ OVERALL RESULT: FAILED")

        return results

    def run_interactive(self):
        """Run interactive mode with command interface"""
        logger.info("Starting interactive mode...")

        try:
            # Setup systems
            self.setup_resources()
            self.setup_notifications()
            self.start_monitoring()

            print("\nHealthcare Queue Management System - Interactive Mode")
            print("="*55)
            print("Available commands:")
            print("  add [type] [priority] - Add patient (type: routine/urgent/specialist/critical)")
            print("  status               - Show current queue status")
            print("  patients            - List all patients")
            print("  simulate [hours]     - Run simulation for specified hours")
            print("  animation           - Start real-time animation")
            print("  test                - Run quick tests")
            print("  help                - Show this help")
            print("  exit                - Exit application")
            print()

            while True:
                try:
                    command = input("HCMS> ").strip().lower()

                    if command == 'exit' or command == 'quit':
                        break
                    elif command.startswith('add'):
                        self.handle_add_patient(command)
                    elif command == 'status':
                        self.handle_status()
                    elif command == 'patients':
                        self.handle_patients()
                    elif command.startswith('simulate'):
                        self.handle_simulate(command)
                    elif command == 'animation':
                        self.handle_animation()
                    elif command == 'test':
                        self.handle_test()
                    elif command == 'help':
                        self.print_help()
                    else:
                        print("Unknown command. Type 'help' for available commands.")

                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"Error: {e}")

        except KeyboardInterrupt:
            logger.info("Interactive mode interrupted by user")
        except Exception as e:
            logger.error(f"Error in interactive mode: {e}")
        finally:
            self.cleanup()

    def handle_add_patient(self, command: str):
        """Handle add patient command"""
        parts = command.split()
        if len(parts) < 3:
            print("Usage: add [type] [priority] [specialty]")
            print("  type: routine/urgent/specialist/critical")
            print("  priority: 1-5 (1=lowest, 5=highest)")
            print("  specialty: general/cardiologist/pediatric/orthopedic")
            return

        try:
            service_type_map = {
                'routine': ServiceType.ROUTINE,
                'urgent': ServiceType.URGENT,
                'specialist': ServiceType.SPECIALIST,
                'critical': ServiceType.CRITICAL
            }

            specialty_map = {
                'general': MDSpecialty.GENERAL,
                'cardiologist': MDSpecialty.CARDIOLOGIST,
                'pediatric': MDSpecialty.PEDIATRIC,
                'orthopedic': MDSpecialty.ORTHOPEDIC
            }

            service_type = service_type_map.get(parts[1], ServiceType.ROUTINE)
            priority = min(5, max(1, int(parts[2])))
            specialty = specialty_map.get(parts[3], MDSpecialty.GENERAL) if len(parts) > 3 else MDSpecialty.GENERAL

            patient = Patient(
                service_type=service_type,
                priority_level=priority,
                md_requirement=specialty
            )

            if self.queue_manager.add_patient(patient):
                print(f"✅ Added patient {patient.patient_id}")
                print(f"   Type: {service_type.value}, Priority: {priority}, Specialty: {specialty.value}")
            else:
                print("❌ Failed to add patient")

        except ValueError:
            print("Invalid priority value. Use 1-5.")
        except Exception as e:
            print(f"Error adding patient: {e}")

    def handle_status(self):
        """Handle status command"""
        queue_status = self.queue_manager.get_queue_status()
        metrics = queue_status['metrics']

        print("\nCurrent System Status:")
        print(f"  Patients Waiting: {queue_status['queue_length']}")
        print(f"  Active Patients: {len(self.queue_manager.active_patients)}")
        print(f"  Available Rooms: {queue_status['available_rooms']}")
        print(f"  Available Doctors: {queue_status['available_doctors']}")
        print(f"  Average Wait Time: {metrics.average_wait_time:.1f} minutes")
        print(f"  Longest Wait Time: {metrics.longest_wait_time:.1f} minutes")
        print(f"  Room Utilization: {metrics.resource_utilization.get('rooms', 0)*100:.1f}%")
        print(f"  Doctor Utilization: {metrics.resource_utilization.get('doctors', 0)*100:.1f}%")

    def handle_patients(self):
        """Handle patients command"""
        patients = [p for p in self.queue_manager.patient_history if p.status == ServiceStatus.WAITING]
        patients.sort(key=lambda p: p.arrival_time)

        print(f"\nWaiting Patients ({len(patients)}):")
        for i, patient in enumerate(patients, 1):
            wait_time = (datetime.now() - patient.arrival_time).total_seconds() / 60
            print(f"  {i:2d}. {patient.patient_id} - {patient.service_type.value.title()} - "
                  f"Priority {patient.priority_level} - Wait: {wait_time:.1f}min")

    def handle_simulate(self, command: str):
        """Handle simulate command"""
        parts = command.split()
        hours = int(parts[1]) if len(parts) > 1 else 1

        print(f"Running simulation for {hours} hours...")
        self.patient_simulator.start_realistic_simulation(
            duration_hours=hours,
            pattern_name='normal_day',
            real_time=False
        )

        # Wait for simulation to complete
        time.sleep(hours * 2)  # Give some extra time

    def handle_animation(self):
        """Handle animation command"""
        if not self.animation or not self.animation.running:
            self.animation = HealthcareAnimation(self.queue_manager, update_interval=1000)
            print("Animation started. Close window to return.")
        else:
            print("Animation already running")

    def handle_test(self):
        """Handle test command"""
        print("Running quick tests...")
        tester = HealthcareSystemTester()
        results = tester.run_all_tests()

        if 'summary' in results['main_tests']:
            summary = results['main_tests']['summary']
            print(f"Tests completed: {summary['passed_tests']}/{summary['total_tests']} passed")

    def print_help(self):
        """Print help information"""
        print("\nHealthcare Queue Management System - Interactive Mode")
        print("="*55)
        print("Available commands:")
        print("  add [type] [priority] - Add patient (type: routine/urgent/specialist/critical)")
        print("  status               - Show current queue status")
        print("  patients            - List all patients")
        print("  simulate [hours]     - Run simulation for specified hours")
        print("  animation           - Start real-time animation")
        print("  test                - Run quick tests")
        print("  help                - Show this help")
        print("  exit                - Exit application")
        print()

    def add_sample_patients(self, count: int = 10):
        """Add sample patients for demonstration"""
        logger.info(f"Adding {count} sample patients...")

        sample_data = [
            (ServiceType.ROUTINE, MDSpecialty.GENERAL, 1),
            (ServiceType.ROUTINE, MDSpecialty.GENERAL, 2),
            (ServiceType.URGENT, MDSpecialty.CARDIOLOGIST, 4),
            (ServiceType.SPECIALIST, MDSpecialty.PEDIATRIC, 3),
            (ServiceType.ROUTINE, MDSpecialty.ORTHOPEDIC, 1),
            (ServiceType.URGENT, MDSpecialty.GENERAL, 3),
            (ServiceType.CRITICAL, MDSpecialty.GENERAL, 5),
            (ServiceType.SPECIALIST, MDSpecialty.DERMATOLOGY, 2),
        ]

        added = 0
        for i in range(count):
            if i < len(sample_data):
                service_type, specialty, priority = sample_data[i]
            else:
                service_type = ServiceType.ROUTINE
                specialty = MDSpecialty.GENERAL
                priority = 1

            patient = Patient(
                service_type=service_type,
                md_requirement=specialty,
                priority_level=priority
            )

            if self.queue_manager.add_patient(patient):
                added += 1
                logger.debug(f"Added sample patient {patient.patient_id}")

        logger.info(f"Added {added}/{count} sample patients")

    def cleanup(self):
        """Cleanup application resources"""
        logger.info("Cleaning up application resources...")

        self.stop_monitoring()

        if self.animation:
            self.animation.stop()

        if self.api_integrator:
            self.api_integrator.stop_integration()

    def _generate_realistic_appointment_schedule(self) -> List[tuple]:
        """Generate a realistic appointment schedule for a healthcare clinic"""
        from datetime import datetime, timedelta

        # Base time for appointments (morning clinic)
        base_time = datetime.now().replace(hour=8, minute=30, second=0, microsecond=0)

        # Realistic appointment patterns for different specialties and urgency levels
        schedule = []

        # Morning rush (8:30 AM - 10:00 AM) - routine appointments
        current_time = base_time
        for i in range(6):  # 6 routine appointments
            schedule.append((
                current_time,
                (ServiceType.ROUTINE, MDSpecialty.GENERAL, 1, current_time.strftime('%H:%M'))
            ))
            current_time += timedelta(minutes=15)  # 15-minute slots

        # Mid-morning (10:00 AM - 11:00 AM) - mix of routine and specialist
        for i in range(4):  # 4 mixed appointments
            if i % 2 == 0:
                # Specialist appointments
                specialties = [MDSpecialty.CARDIOLOGIST, MDSpecialty.PEDIATRIC, MDSpecialty.ORTHOPEDIC]
                schedule.append((
                    current_time,
                    (ServiceType.SPECIALIST, specialties[i//2], 2, current_time.strftime('%H:%M'))
                ))
            else:
                # Routine appointments
                schedule.append((
                    current_time,
                    (ServiceType.ROUTINE, MDSpecialty.GENERAL, 1, current_time.strftime('%H:%M'))
                ))
            current_time += timedelta(minutes=20)  # 20-minute slots for specialists

        # Late morning (11:00 AM - 12:00 PM) - urgent cases and follow-ups
        for i in range(3):  # 3 urgent/mixed appointments
            if i == 1:  # One critical case
                schedule.append((
                    current_time,
                    (ServiceType.CRITICAL, MDSpecialty.GENERAL, 5, current_time.strftime('%H:%M'))
                ))
            else:
                schedule.append((
                    current_time,
                    (ServiceType.URGENT, MDSpecialty.GENERAL, 3, current_time.strftime('%H:%M'))
                ))
            current_time += timedelta(minutes=25)  # Longer slots for urgent cases

        return schedule


def main():
    """Main application entry point"""
    parser = argparse.ArgumentParser(description='Healthcare Queue Management System')
    parser.add_argument('mode', nargs='?', default='patient_arrival_demo',
                       choices=['patient_arrival_demo', 'realistic_demo', 'demo', 'simulation', 'test', 'interactive'],
                       help='Application mode')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Create and run application
    app = HealthcareQueueApplication(args.mode)

    try:
        if args.mode == 'patient_arrival_demo':
            app.run_patient_arrival_demo()
        elif args.mode == 'realistic_demo':
            app.run_realistic_demo()
        elif args.mode == 'demo':
            app.run_demo()
        elif args.mode == 'simulation':
            app.run_simulation()
        elif args.mode == 'test':
            app.run_tests()
        elif args.mode == 'interactive':
            app.run_interactive()
        else:
            print(f"Unknown mode: {args.mode}")
            parser.print_help()

    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
    except Exception as e:
        print(f"Application error: {e}")
        if args.verbose:
            raise
    finally:
        app.cleanup()


if __name__ == "__main__":
    main()
