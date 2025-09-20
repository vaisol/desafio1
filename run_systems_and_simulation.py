#!/usr/bin/env python3
"""
Run Both Queue Schedule System and Simulation
"""

import time
import threading
from datetime import datetime

from queue_manager import QueueManager, create_default_resources
from simulation import PatientArrivalSimulator
from animation import HealthcareAnimation
from core import Patient, ServiceType, MDSpecialty

def run_both_systems():
    """Run queue scheduling and patient simulation together"""
    print("Starting Healthcare Queue Management System")
    print("=" * 50)
    
    # Setup queue manager with resources
    qm = QueueManager()
    rooms, doctors = create_default_resources()
    
    for room in rooms:
        qm.add_exam_room(room)
    for doctor in doctors:
        qm.add_medical_doctor(doctor)
    
    # Start queue monitoring (scheduling system)
    qm.start_monitoring()
    print("✅ Queue scheduling system started")
    
    # Start patient arrival simulation
    simulator = PatientArrivalSimulator(qm)
    simulator.start_simulation(duration_minutes=10)  # 10 minute demo
    print("✅ Patient arrival simulation started (every 2s)")
    
    # Start GUI animation
    animation = HealthcareAnimation(qm, update_interval=500)
    print("✅ GUI animation started (500ms refresh)")
    
    # Monitor both systems
    start_time = datetime.now()
    
    try:
        while animation.running:
            current_time = datetime.now()
            elapsed = (current_time - start_time).total_seconds()
            
            # Print status every 5 seconds
            if int(elapsed) % 5 == 0 and elapsed > 0:
                status = qm.get_queue_status()
                stats = simulator.get_simulation_stats()
                
                print(f"\n[{elapsed:.0f}s] System Status:")
                print(f"  Queue Length: {status['queue_length']}")
                print(f"  Active Patients: {status['active_patients']}")
                print(f"  Patients Added: {stats['patients_added']}")
                print(f"  Available Rooms: {status['available_rooms']}")
                print(f"  Available Doctors: {status['available_doctors']}")
                
                time.sleep(1)  # Prevent multiple prints per second
            
            time.sleep(0.5)
            
    except KeyboardInterrupt:
        print("\nStopping systems...")
    
    finally:
        # Cleanup
        simulator.stop_simulation()
        qm.stop_monitoring()
        animation.stop()
        
        print("\n" + "=" * 50)
        print("FINAL STATISTICS")
        print("=" * 50)
        final_stats = simulator.get_simulation_stats()
        final_status = qm.get_queue_status()
        
        print(f"Total Runtime: {(datetime.now() - start_time).total_seconds():.1f}s")
        print(f"Patients Generated: {final_stats['patients_added']}")
        print(f"Final Queue Length: {final_status['queue_length']}")
        print(f"Patients Served: {len(qm.completed_patients)}")

if __name__ == "__main__":
    run_both_systems()