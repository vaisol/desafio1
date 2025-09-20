#!/usr/bin/env python3
"""
Example: Using Optimized Healthcare Animation System
==================================================

This example shows how to use the optimized animation system with
improved GUI refresh performance.
"""

from queue_manager import QueueManager, create_default_resources
from animation_optimized import HealthcareAnimation
from simulation import PatientArrivalSimulator
from core import Patient, ServiceType, MDSpecialty
import time

def run_optimized_demo():
    """Run demo with optimized GUI refresh"""
    print("Starting optimized healthcare queue demo...")
    
    # Create queue manager
    qm = QueueManager()
    rooms, doctors = create_default_resources()
    
    for room in rooms:
        qm.add_exam_room(room)
    for doctor in doctors:
        qm.add_medical_doctor(doctor)
    
    # Start monitoring
    qm.start_monitoring()
    
    # Create optimized animation (200ms updates for smooth experience)
    animation = HealthcareAnimation(qm, update_interval=200)
    
    # Create patient simulator
    simulator = PatientArrivalSimulator(qm)
    
    # Start simulation
    simulator.start_simulation(duration_minutes=5)  # 5 minute demo
    
    print("Demo running with optimized GUI refresh...")
    print("- Differential updates (only changed components)")
    print("- Adaptive refresh rates based on activity")
    print("- Performance monitoring")
    print("- Reduced CPU usage")
    print()
    print("Close the animation window to see performance statistics.")
    
    # Monitor performance
    start_time = time.time()
    last_stats_time = start_time
    
    try:
        while animation.running:
            current_time = time.time()
            
            # Print performance stats every 10 seconds
            if current_time - last_stats_time >= 10:
                stats = animation.smart_controller.gui_refresh.get_performance_stats()
                print(f"Performance Stats (after {current_time - start_time:.1f}s):")
                print(f"  Updates: {stats['total_updates']}")
                print(f"  Skipped: {stats['skipped_updates']} ({stats['skip_rate']:.1%})")
                print(f"  Optimal interval: {animation.smart_controller.get_optimal_interval()}ms")
                print()
                last_stats_time = current_time
            
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("Demo interrupted by user")
    
    finally:
        # Cleanup
        simulator.stop_simulation()
        qm.stop_monitoring()
        animation.stop()
        
        # Final performance report
        stats = animation.smart_controller.gui_refresh.get_performance_stats()
        total_time = time.time() - start_time
        
        print("\n" + "="*50)
        print("FINAL PERFORMANCE REPORT")
        print("="*50)
        print(f"Total runtime: {total_time:.1f} seconds")
        print(f"Total GUI updates: {stats['total_updates']}")
        print(f"Skipped updates: {stats['skipped_updates']}")
        print(f"Skip rate: {stats['skip_rate']:.1%}")
        print(f"Average update rate: {stats['total_updates']/total_time:.1f} FPS")
        print(f"CPU savings: ~{stats['skip_rate']:.1%} reduction in GUI overhead")
        print("="*50)

if __name__ == "__main__":
    run_optimized_demo()
