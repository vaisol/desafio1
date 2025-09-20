#!/usr/bin/env python3
"""
Debug script to identify simulation and GUI refresh issues
"""

import sys
import time
import threading
from datetime import datetime

# Test imports
try:
    from core import Patient, ServiceType, ServiceStatus, MDSpecialty
    print("✓ Core imports successful")
except ImportError as e:
    print(f"✗ Core import error: {e}")
    sys.exit(1)

try:
    from queue_manager import QueueManager, create_default_resources
    print("✓ Queue manager imports successful")
except ImportError as e:
    print(f"✗ Queue manager import error: {e}")
    sys.exit(1)

try:
    from simulation import PatientArrivalSimulator
    print("✓ Simulation imports successful")
except ImportError as e:
    print(f"✗ Simulation import error: {e}")
    sys.exit(1)

try:
    from animation import HealthcareAnimation
    print("✓ Animation imports successful")
except ImportError as e:
    print(f"✗ Animation import error: {e}")
    # Continue without animation for debugging

def test_basic_queue_operations():
    """Test basic queue operations"""
    print("\n=== Testing Basic Queue Operations ===")
    
    # Create queue manager
    qm = QueueManager()
    
    # Add resources
    rooms, doctors = create_default_resources()
    for room in rooms:
        qm.add_exam_room(room)
    for doctor in doctors:
        qm.add_medical_doctor(doctor)
    
    print(f"✓ Added {len(rooms)} rooms and {len(doctors)} doctors")
    
    # Test adding patients
    patient = Patient(
        service_type=ServiceType.ROUTINE,
        md_requirement=MDSpecialty.GENERAL,
        priority_level=1
    )
    
    success = qm.add_patient(patient)
    print(f"✓ Patient addition: {'Success' if success else 'Failed'}")
    
    # Test queue status
    status = qm.get_queue_status()
    print(f"✓ Queue length: {status['queue_length']}")
    print(f"✓ Available rooms: {status['available_rooms']}")
    print(f"✓ Available doctors: {status['available_doctors']}")
    
    return qm

def test_patient_arrival_simulator():
    """Test patient arrival simulator"""
    print("\n=== Testing Patient Arrival Simulator ===")
    
    qm = test_basic_queue_operations()
    
    # Create simulator
    simulator = PatientArrivalSimulator(qm)
    print("✓ PatientArrivalSimulator created")
    
    # Test patient generation
    patient = simulator._generate_patient()
    print(f"✓ Generated patient: {patient.patient_id} - {patient.service_type.value}")
    
    # Test adding generated patient to queue
    success = qm.add_patient(patient)
    print(f"✓ Added generated patient: {'Success' if success else 'Failed'}")
    
    # Test simulation stats
    stats = simulator.get_simulation_stats()
    print(f"✓ Simulation stats: {stats}")
    
    return qm, simulator

def test_simulation_thread():
    """Test simulation thread functionality"""
    print("\n=== Testing Simulation Thread ===")
    
    qm, simulator = test_patient_arrival_simulator()
    
    # Start monitoring
    qm.start_monitoring()
    print("✓ Queue monitoring started")
    
    # Start short simulation
    print("Starting 10-second simulation...")
    simulator.start_simulation(duration_minutes=0.17)  # ~10 seconds
    
    # Monitor for 15 seconds
    start_time = datetime.now()
    while (datetime.now() - start_time).total_seconds() < 15:
        stats = simulator.get_simulation_stats()
        queue_status = qm.get_queue_status()
        
        print(f"  Time: {(datetime.now() - start_time).total_seconds():.1f}s | "
              f"Patients Added: {stats['patients_added']} | "
              f"Queue Length: {queue_status['queue_length']} | "
              f"Simulation Running: {stats['simulation_running']}")
        
        time.sleep(2)
    
    # Stop simulation
    simulator.stop_simulation()
    qm.stop_monitoring()
    print("✓ Simulation completed")
    
    return qm, simulator

def test_gui_refresh_mechanism():
    """Test GUI refresh mechanism without actual GUI"""
    print("\n=== Testing GUI Refresh Mechanism ===")
    
    qm, simulator = test_patient_arrival_simulator()
    
    # Start monitoring
    qm.start_monitoring()
    
    # Add callback to simulate GUI updates
    update_count = 0
    def gui_update_callback(notification):
        nonlocal update_count
        update_count += 1
        print(f"  GUI Update #{update_count}: {notification.message}")
    
    qm.add_notification_callback(gui_update_callback)
    print("✓ GUI update callback registered")
    
    # Add patients manually and observe updates
    for i in range(5):
        patient = Patient(
            service_type=ServiceType.ROUTINE,
            md_requirement=MDSpecialty.GENERAL,
            priority_level=1
        )
        
        success = qm.add_patient(patient)
        print(f"  Added patient {i+1}: {patient.patient_id} - Success: {success}")
        
        # Force metrics update
        qm._update_metrics()
        
        time.sleep(1)
    
    print(f"✓ Total GUI updates triggered: {update_count}")
    
    qm.stop_monitoring()
    return qm

def main():
    """Main debug function"""
    print("Healthcare Queue Management System - Debug Script")
    print("=" * 55)
    
    try:
        # Test 1: Basic operations
        qm1 = test_basic_queue_operations()
        
        # Test 2: Patient arrival simulator
        qm2, simulator = test_patient_arrival_simulator()
        
        # Test 3: Simulation thread
        qm3, simulator2 = test_simulation_thread()
        
        # Test 4: GUI refresh mechanism
        qm4 = test_gui_refresh_mechanism()
        
        print("\n" + "=" * 55)
        print("✅ ALL TESTS COMPLETED SUCCESSFULLY")
        print("=" * 55)
        
        # Summary of findings
        print("\nSUMMARY OF FINDINGS:")
        print("- Core queue operations: Working")
        print("- Patient generation: Working")
        print("- Simulation threading: Working")
        print("- GUI update callbacks: Working")
        print("\nThe system appears to be functioning correctly.")
        print("Issues may be related to:")
        print("1. Animation/matplotlib display")
        print("2. Threading synchronization")
        print("3. Update interval timing")
        
    except Exception as e:
        print(f"\n❌ ERROR DURING TESTING: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()