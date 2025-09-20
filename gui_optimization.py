#!/usr/bin/env python3
"""
GUI Refresh Optimization for Healthcare Queue Management System
==============================================================

This module provides optimized GUI refresh mechanisms to improve performance
and reduce unnecessary redraws in the animation system.
"""

import time
from datetime import datetime
from typing import Dict, Set, Any, Optional
from dataclasses import dataclass, field
import threading

from core import Patient, ServiceStatus
from queue_manager import QueueManager


@dataclass
class GUIState:
    """Track GUI state to enable differential updates"""
    queue_length: int = 0
    active_patients: int = 0
    available_rooms: int = 0
    available_doctors: int = 0
    patient_positions: Dict[str, int] = field(default_factory=dict)
    room_occupancy: Dict[str, Optional[str]] = field(default_factory=dict)
    doctor_availability: Dict[str, bool] = field(default_factory=dict)
    metrics_timestamp: datetime = field(default_factory=datetime.now)
    last_update: datetime = field(default_factory=datetime.now)


class OptimizedGUIRefresh:
    """Optimized GUI refresh manager with differential updates"""
    
    def __init__(self, queue_manager: QueueManager, update_threshold: float = 0.1):
        """
        Initialize optimized GUI refresh manager
        
        Args:
            queue_manager: QueueManager instance to monitor
            update_threshold: Minimum time between updates (seconds)
        """
        self.queue_manager = queue_manager
        self.update_threshold = update_threshold
        
        # State tracking
        self.current_state = GUIState()
        self.previous_state = GUIState()
        self.changed_components: Set[str] = set()
        
        # Performance tracking
        self.update_count = 0
        self.skipped_updates = 0
        self.last_update_time = time.time()
        
        # Thread safety
        self._lock = threading.Lock()
        
    def should_update(self) -> bool:
        """Check if GUI should be updated based on timing and changes"""
        current_time = time.time()
        
        # Respect minimum update interval
        if current_time - self.last_update_time < self.update_threshold:
            self.skipped_updates += 1
            return False
            
        # Check if there are actual changes
        if not self._detect_changes():
            self.skipped_updates += 1
            return False
            
        return True
    
    def _detect_changes(self) -> bool:
        """Detect what components have changed since last update"""
        with self._lock:
            self.changed_components.clear()
            
            # Get current queue status
            queue_status = self.queue_manager.get_queue_status()
            
            # Update current state
            new_state = GUIState(
                queue_length=queue_status['queue_length'],
                active_patients=queue_status['active_patients'],
                available_rooms=queue_status['available_rooms'],
                available_doctors=queue_status['available_doctors'],
                metrics_timestamp=queue_status['metrics'].timestamp
            )
            
            # Update patient positions
            waiting_patients = [p for p in self.queue_manager.patient_history 
                              if p.status == ServiceStatus.WAITING]
            for i, patient in enumerate(sorted(waiting_patients, 
                                             key=lambda p: p.priority_level, reverse=True)):
                new_state.patient_positions[patient.patient_id] = i + 1
            
            # Update room occupancy
            for room_id, room in self.queue_manager.exam_rooms.items():
                new_state.room_occupancy[room_id] = room.patient_id if room.is_occupied else None
            
            # Update doctor availability
            for doctor_id, doctor in self.queue_manager.medical_doctors.items():
                new_state.doctor_availability[doctor_id] = doctor.is_available
            
            # Compare states and identify changes
            changes_detected = False
            
            # Check queue changes
            if (new_state.queue_length != self.current_state.queue_length or
                new_state.active_patients != self.current_state.active_patients):
                self.changed_components.add('queue')
                changes_detected = True
            
            # Check resource changes
            if (new_state.available_rooms != self.current_state.available_rooms or
                new_state.available_doctors != self.current_state.available_doctors):
                self.changed_components.add('resources')
                changes_detected = True
            
            # Check patient position changes
            if new_state.patient_positions != self.current_state.patient_positions:
                self.changed_components.add('positions')
                changes_detected = True
            
            # Check room occupancy changes
            if new_state.room_occupancy != self.current_state.room_occupancy:
                self.changed_components.add('facility')
                changes_detected = True
            
            # Check doctor availability changes
            if new_state.doctor_availability != self.current_state.doctor_availability:
                self.changed_components.add('facility')
                changes_detected = True
            
            # Check metrics changes (update every 5 seconds minimum)
            if (new_state.metrics_timestamp != self.current_state.metrics_timestamp or
                (datetime.now() - self.current_state.last_update).total_seconds() > 5):
                self.changed_components.add('metrics')
                changes_detected = True
            
            # Update states
            self.previous_state = self.current_state
            self.current_state = new_state
            self.current_state.last_update = datetime.now()
            
            return changes_detected
    
    def get_changed_components(self) -> Set[str]:
        """Get list of components that need updating"""
        return self.changed_components.copy()
    
    def mark_updated(self):
        """Mark that GUI has been updated"""
        self.last_update_time = time.time()
        self.update_count += 1
        self.changed_components.clear()
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics for the GUI refresh system"""
        total_checks = self.update_count + self.skipped_updates
        skip_rate = self.skipped_updates / max(1, total_checks)
        
        return {
            'total_updates': self.update_count,
            'skipped_updates': self.skipped_updates,
            'skip_rate': skip_rate,
            'average_fps': self.update_count / max(1, time.time() - self.last_update_time),
            'update_threshold': self.update_threshold,
            'last_changed_components': list(self.changed_components)
        }


class SmartAnimationController:
    """Smart animation controller with adaptive refresh rates"""
    
    def __init__(self, queue_manager: QueueManager):
        self.queue_manager = queue_manager
        self.gui_refresh = OptimizedGUIRefresh(queue_manager)
        
        # Adaptive refresh settings
        self.base_interval = 500  # 500ms base interval
        self.fast_interval = 200  # 200ms for high activity
        self.slow_interval = 1000  # 1000ms for low activity
        
        # Activity tracking
        self.recent_changes = []
        self.activity_window = 10  # seconds
        
    def get_optimal_interval(self) -> int:
        """Calculate optimal refresh interval based on system activity"""
        current_time = time.time()
        
        # Clean old activity records
        self.recent_changes = [t for t in self.recent_changes 
                              if current_time - t < self.activity_window]
        
        # Calculate activity rate (changes per second)
        activity_rate = len(self.recent_changes) / self.activity_window
        
        # Adaptive interval based on activity
        if activity_rate > 0.5:  # High activity
            return self.fast_interval
        elif activity_rate < 0.1:  # Low activity
            return self.slow_interval
        else:  # Normal activity
            return self.base_interval
    
    def should_update_component(self, component: str) -> bool:
        """Check if specific component should be updated"""
        if not self.gui_refresh.should_update():
            return False
            
        return component in self.gui_refresh.get_changed_components()
    
    def record_change(self):
        """Record that a change occurred for activity tracking"""
        self.recent_changes.append(time.time())
    
    def update_completed(self):
        """Mark that update cycle is completed"""
        self.gui_refresh.mark_updated()


# Integration with existing animation system
def create_optimized_update_function(animation_instance, smart_controller):
    """Create optimized update function for existing animation system"""
    
    def optimized_update_display(frame):
        """Optimized update function with differential updates"""
        try:
            # Check if any updates are needed
            if not smart_controller.gui_refresh.should_update():
                return  # Skip this frame
            
            changed_components = smart_controller.gui_refresh.get_changed_components()
            
            # Update only changed components
            if 'queue' in changed_components or 'positions' in changed_components:
                animation_instance._update_queue_panel()
            
            if 'facility' in changed_components:
                animation_instance._update_facility_panel()
            
            if 'metrics' in changed_components:
                animation_instance._update_stats_panel()
                animation_instance._update_top_panel()
            
            # Always update notifications (lightweight)
            animation_instance._update_notifications_panel()
            
            # Update alerts only if significant changes
            if len(changed_components) > 1:
                animation_instance._update_alerts_panel()
            
            # Mark update as completed
            smart_controller.update_completed()
            
        except Exception as e:
            print(f"Error in optimized update: {e}")
    
    return optimized_update_display


# Performance monitoring decorator
def monitor_performance(func):
    """Decorator to monitor GUI update performance"""
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            # Log slow updates
            if duration > 0.1:  # 100ms threshold
                print(f"Slow GUI update detected: {func.__name__} took {duration:.3f}s")
            
            return result
        except Exception as e:
            duration = time.time() - start_time
            print(f"GUI update error in {func.__name__} after {duration:.3f}s: {e}")
            raise
    
    return wrapper


if __name__ == "__main__":
    # Test the optimization system
    from queue_manager import create_default_resources
    
    # Create test queue manager
    qm = QueueManager()
    rooms, doctors = create_default_resources()
    
    for room in rooms:
        qm.add_exam_room(room)
    for doctor in doctors:
        qm.add_medical_doctor(doctor)
    
    # Create optimization controller
    smart_controller = SmartAnimationController(qm)
    
    # Test performance
    print("Testing GUI optimization system...")
    
    for i in range(10):
        # Simulate adding patients
        from core import Patient, ServiceType, MDSpecialty
        patient = Patient(
            service_type=ServiceType.ROUTINE,
            md_requirement=MDSpecialty.GENERAL
        )
        qm.add_patient(patient)
        
        # Check if update needed
        if smart_controller.should_update_component('queue'):
            print(f"Update {i+1}: Queue component needs refresh")
            smart_controller.update_completed()
        else:
            print(f"Update {i+1}: No refresh needed")
        
        time.sleep(0.1)
    
    # Print performance stats
    stats = smart_controller.gui_refresh.get_performance_stats()
    print(f"\nPerformance Statistics:")
    print(f"Total updates: {stats['total_updates']}")
    print(f"Skipped updates: {stats['skipped_updates']}")
    print(f"Skip rate: {stats['skip_rate']:.2%}")
    print(f"Optimal interval: {smart_controller.get_optimal_interval()}ms")