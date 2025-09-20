"""
Animation Framework for Healthcare Queue Visualization
====================================================

Real-time visualization system using matplotlib for healthcare queue management:
- Main dashboard with multiple panels
- Real-time queue position updates
- Resource utilization displays
- Patient flow animations
"""

import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.patches import Rectangle, Circle, Arrow
from matplotlib.text import Text
import matplotlib.dates as mdates
import numpy as np
import seaborn as sns
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
import threading
import time

from core import Patient, QueueMetrics, ServiceStatus, ServiceType
from gui_optimization import SmartAnimationController, monitor_performance
from queue_manager import QueueManager

# Set healthcare-friendly color scheme
HEALTHCARE_COLORS = {
    'background': '#f8f9fa',
    'primary': '#007bff',
    'secondary': '#6c757d',
    'success': '#28a745',
    'warning': '#ffc107',
    'danger': '#dc3545',
    'info': '#17a2b8',
    'light': '#ffffff',
    'dark': '#343a40'
}

SERVICE_TYPE_COLORS = {
    ServiceType.ROUTINE.value: HEALTHCARE_COLORS['success'],
    ServiceType.URGENT.value: HEALTHCARE_COLORS['warning'],
    ServiceType.SPECIALIST.value: HEALTHCARE_COLORS['info'],
    ServiceType.CRITICAL.value: HEALTHCARE_COLORS['danger']
}


class HealthcareAnimation:
    """Main animation class for healthcare queue visualization"""

    def __init__(self, queue_manager: QueueManager, update_interval: int = 1000):
        """
        Initialize animation framework

        Args:
            queue_manager: QueueManager instance
            update_interval: Update interval in milliseconds
        """
        self.queue_manager = queue_manager
        self.update_interval = update_interval

        # Animation state
        self.running = False
        self.animation = None

        # Setup matplotlib figure and axes
        self.fig = plt.figure(figsize=(16, 10), facecolor=HEALTHCARE_COLORS['background'])
        self.fig.suptitle('Healthcare Facility Queue Management System',
                         fontsize=16, fontweight='bold', color=HEALTHCARE_COLORS['dark'])

        # Create subplots for different panels
        self._create_dashboard_layout()

        # Animation elements
        self.patient_icons = {}
        self.text_elements = {}
        self.progress_bars = {}

        # Register notification callback
        self.queue_manager.add_notification_callback(self._handle_notification)

        # Start animation
        # Initialize GUI optimization
        self.smart_controller = SmartAnimationController(self.queue_manager)
        self._last_update_time = 0

        self.start()

    def _create_dashboard_layout(self):
        """Create the main dashboard layout with panels"""
        # Top panel: Current time, total patients waiting, average wait time
        self.top_panel = plt.subplot2grid((10, 12), (0, 0), colspan=12, rowspan=1)
        self.top_panel.set_facecolor(HEALTHCARE_COLORS['light'])
        self.top_panel.axis('off')

        # Left panel: Queue visualization with patient positions
        self.queue_panel = plt.subplot2grid((10, 12), (1, 0), colspan=4, rowspan=6)
        self.queue_panel.set_title('Patient Queue', fontsize=12, fontweight='bold')
        self.queue_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # Center panel: Facility layout showing room occupancy
        self.facility_panel = plt.subplot2grid((10, 12), (1, 4), colspan=4, rowspan=6)
        self.facility_panel.set_title('Facility Layout', fontsize=12, fontweight='bold')
        self.facility_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # Right panel: Service-specific statistics and notifications
        self.stats_panel = plt.subplot2grid((10, 12), (1, 8), colspan=4, rowspan=3)
        self.stats_panel.set_title('Statistics', fontsize=12, fontweight='bold')
        self.stats_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # Bottom right panel: Next patient announcements
        self.notifications_panel = plt.subplot2grid((10, 12), (4, 8), colspan=4, rowspan=3)
        self.notifications_panel.set_title('Notifications', fontsize=12, fontweight='bold')
        self.notifications_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # Bottom panel: Next patient announcements and alerts
        self.alerts_panel = plt.subplot2grid((10, 12), (7, 0), colspan=12, rowspan=3)
        self.alerts_panel.set_facecolor(HEALTHCARE_COLORS['light'])
        self.alerts_panel.axis('off')

    def _update_top_panel(self):
        """Update top panel with current metrics"""
        self.top_panel.clear()
        self.top_panel.set_facecolor(HEALTHCARE_COLORS['light'])
        self.top_panel.axis('off')

        # Get current metrics
        queue_status = self.queue_manager.get_queue_status()
        metrics = queue_status['metrics']

        # Current time
        current_time = datetime.now()
        time_text = current_time.strftime('%H:%M:%S')
        self.top_panel.text(0.02, 0.8, f'Current Time: {time_text}',
                           fontsize=14, fontweight='bold', color=HEALTHCARE_COLORS['primary'])

        # Key metrics
        metrics_data = [
            ('Patients Waiting', str(metrics.total_patients_waiting), HEALTHCARE_COLORS['info']),
            ('Avg Wait Time', f'{metrics.average_wait_time:.1f} min', HEALTHCARE_COLORS['warning']),
            ('Available Rooms', str(queue_status['available_rooms']), HEALTHCARE_COLORS['success']),
            ('Available MDs', str(queue_status['available_doctors']), HEALTHCARE_COLORS['success'])
        ]

        for i, (label, value, color) in enumerate(metrics_data):
            self.top_panel.text(0.02 + i * 0.25, 0.4, f'{label}: {value}',
                              fontsize=12, fontweight='bold', color=color)

    def _update_queue_panel(self):
        """Update queue visualization panel"""
        self.queue_panel.clear()
        self.queue_panel.set_title('Patient Queue', fontsize=12, fontweight='bold')
        self.queue_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # Get waiting patients
        waiting_patients = [p for p in self.queue_manager.patient_history
                           if p.status == ServiceStatus.WAITING]

        if not waiting_patients:
            self.queue_panel.text(0.5, 0.5, 'No patients waiting',
                                 ha='center', va='center', fontsize=12)
            return

        # Sort patients by priority (highest first)
        waiting_patients.sort(key=lambda p: p.priority_level, reverse=True)

        # Create queue visualization
        y_positions = np.linspace(0.8, 0.1, len(waiting_patients))

        for i, patient in enumerate(waiting_patients):
            # Patient icon (circle)
            color = SERVICE_TYPE_COLORS.get(patient.service_type.value, HEALTHCARE_COLORS['secondary'])
            circle = Circle((0.1, y_positions[i]), 0.03, color=color, alpha=0.8)
            self.queue_panel.add_patch(circle)

            # Patient info text
            wait_time = (datetime.now() - patient.arrival_time).total_seconds() / 60
            info_text = f'#{patient.patient_id[:4]} | {patient.service_type.value.title()} | {wait_time:.0f}min'
            self.queue_panel.text(0.2, y_positions[i], info_text,
                                 va='center', fontsize=9)

            # Priority indicator
            if patient.priority_level >= 4:
                priority_text = self.queue_panel.text(0.85, y_positions[i], 'HIGH',
                                                     ha='center', va='center', fontsize=8,
                                                     color=HEALTHCARE_COLORS['danger'],
                                                     fontweight='bold')

        # Queue position numbers
        for i, y_pos in enumerate(y_positions):
            self.queue_panel.text(0.05, y_pos, str(i+1),
                                 ha='center', va='center', fontsize=10, fontweight='bold')

        self.queue_panel.set_xlim(0, 1)
        self.queue_panel.set_ylim(0, 1)
        self.queue_panel.axis('off')

    def _update_facility_panel(self):
        """Update facility layout panel"""
        self.facility_panel.clear()
        self.facility_panel.set_title('Facility Layout', fontsize=12, fontweight='bold')
        self.facility_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # Draw facility layout
        rooms = self.queue_manager.exam_rooms
        doctors = self.queue_manager.medical_doctors

        # Room positions
        room_positions = {
            'R001': (0.2, 0.7), 'R002': (0.5, 0.7), 'R003': (0.8, 0.7),
            'R004': (0.2, 0.3), 'R005': (0.5, 0.3)
        }

        # Doctor positions
        doctor_positions = {
            'D001': (0.2, 0.5), 'D002': (0.5, 0.5), 'D003': (0.8, 0.5),
            'D004': (0.2, 0.1), 'D005': (0.5, 0.1)
        }

        # Draw rooms
        for room_id, pos in room_positions.items():
            if room_id in rooms:
                room = rooms[room_id]
                color = HEALTHCARE_COLORS['danger'] if room.is_occupied else HEALTHCARE_COLORS['success']
                rect = Rectangle((pos[0]-0.08, pos[1]-0.08), 0.16, 0.16,
                               color=color, alpha=0.7)
                self.facility_panel.add_patch(rect)

                # Room label
                status = "OCCUPIED" if room.is_occupied else "AVAILABLE"
                patient_id = room.patient_id[:4] + "..." if room.patient_id else ""
                self.facility_panel.text(pos[0], pos[1], f'{room_id}\n{status}\n{patient_id}',
                                       ha='center', va='center', fontsize=8, fontweight='bold')

        # Draw doctors
        for doctor_id, pos in doctor_positions.items():
            if doctor_id in doctors:
                doctor = doctors[doctor_id]
                color = HEALTHCARE_COLORS['danger'] if not doctor.is_available else HEALTHCARE_COLORS['success']
                circle = Circle(pos, 0.06, color=color, alpha=0.7)
                self.facility_panel.add_patch(circle)

                # Doctor label
                status = "BUSY" if not doctor.is_available else "AVAILABLE"
                patient_id = doctor.current_patient[:4] + "..." if doctor.current_patient else ""
                self.facility_panel.text(pos[0], pos[1], f'D{doctor_id[1:]}\n{status}\n{patient_id}',
                                       ha='center', va='center', fontsize=7, fontweight='bold')

        # Add waiting area
        waiting_rect = Rectangle((0.75, 0.1), 0.2, 0.8, color=HEALTHCARE_COLORS['warning'],
                               alpha=0.3, label='Waiting Area')
        self.facility_panel.add_patch(waiting_rect)
        self.facility_panel.text(0.85, 0.5, 'WAITING\nAREA',
                               ha='center', va='center', fontsize=10, fontweight='bold')

        self.facility_panel.set_xlim(0, 1)
        self.facility_panel.set_ylim(0, 1)
        self.facility_panel.axis('off')

    def _update_stats_panel(self):
        """Update statistics panel"""
        self.stats_panel.clear()
        self.stats_panel.set_title('Statistics', fontsize=12, fontweight='bold')
        self.stats_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        metrics = self.queue_manager.metrics

        # Service type distribution
        service_types = list(metrics.service_type_distribution.keys())
        counts = list(metrics.service_type_distribution.values())

        if service_types:
            colors = [SERVICE_TYPE_COLORS.get(st, HEALTHCARE_COLORS['secondary']) for st in service_types]
            bars = self.stats_panel.bar(range(len(service_types)), counts, color=colors, alpha=0.7)

            self.stats_panel.set_xticks(range(len(service_types)))
            self.stats_panel.set_xticklabels([st.title() for st in service_types], fontsize=8)
            self.stats_panel.set_ylabel('Count', fontsize=10)

            # Add value labels on bars
            for bar, count in zip(bars, counts):
                height = bar.get_height()
                self.stats_panel.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                                   f'{count}', ha='center', va='bottom', fontsize=8)

        # Resource utilization
        self.stats_panel.text(0.5, -0.3, 'Resource Utilization:', transform=self.stats_panel.transAxes,
                            fontsize=10, fontweight='bold', ha='center')

        utilizations = metrics.resource_utilization
        for i, (resource, util) in enumerate(utilizations.items()):
            color = HEALTHCARE_COLORS['danger'] if util > 0.8 else HEALTHCARE_COLORS['warning'] if util > 0.6 else HEALTHCARE_COLORS['success']
            self.stats_panel.text(0.5, -0.4 - i*0.1, f'{resource.title()}: {util*100:.1f}%',
                                transform=self.stats_panel.transAxes, ha='center', color=color, fontsize=9)

    def _update_notifications_panel(self):
        """Update notifications panel"""
        self.notifications_panel.clear()
        self.notifications_panel.set_title('Notifications', fontsize=12, fontweight='bold')
        self.notifications_panel.set_facecolor(HEALTHCARE_COLORS['light'])

        # This would typically show recent notifications
        # For now, show next patient in queue
        next_patient = self.queue_manager.get_next_patient()
        if next_patient:
            self.notifications_panel.text(0.5, 0.7, 'NEXT PATIENT',
                                        ha='center', va='center', fontsize=10, fontweight='bold')
            self.notifications_panel.text(0.5, 0.5,
                                        f'ID: {next_patient.patient_id}\nType: {next_patient.service_type.value.title()}\nPriority: {next_patient.priority_level}',
                                        ha='center', va='center', fontsize=9)
        else:
            self.notifications_panel.text(0.5, 0.5, 'No patients waiting',
                                        ha='center', va='center', fontsize=10)

    def _update_alerts_panel(self):
        """Update alerts panel"""
        self.alerts_panel.clear()
        self.alerts_panel.set_facecolor(HEALTHCARE_COLORS['light'])
        self.alerts_panel.axis('off')

        # Show system alerts and important information
        alerts = [
            "System running normally",
            f"Queue length: {self.queue_manager.metrics.total_patients_waiting}",
            f"Average wait time: {self.queue_manager.metrics.average_wait_time:.1f}min"
        ]

        for i, alert in enumerate(alerts):
            self.alerts_panel.text(0.02, 0.9 - i*0.2, f'• {alert}',
                                  fontsize=10, color=HEALTHCARE_COLORS['secondary'])

    def _handle_notification(self, notification):
        """Handle incoming notifications"""
        # This would typically add notifications to a queue for display
        # For now, just log them
        print(f"Notification: {notification.message}")

    @monitor_performance
    def update_display(self, frame):
        """Optimized update function with differential updates"""
        import time
        
        # Check if update is needed (respects timing and changes)
        if not self.smart_controller.gui_refresh.should_update():
            return  # Skip this frame for better performance
        
        changed_components = self.smart_controller.gui_refresh.get_changed_components()
        
        """Update function called by matplotlib animation"""
        try:
            # Update only changed components for better performance
            if "queue" in changed_components or "positions" in changed_components:
                self._update_queue_panel()
            
            if "facility" in changed_components:
                self._update_facility_panel()
            
            if "metrics" in changed_components:
                self._update_stats_panel()
                self._update_top_panel()
            
            # Always update lightweight components
            self._update_notifications_panel()
            
            # Update alerts only for significant changes
            if len(changed_components) > 1:
                self._update_alerts_panel()
            
            # Mark update as completed
            self.smart_controller.update_completed()
            


        except Exception as e:
            print(f"Error updating display: {e}")

    def start(self):
        """Start the animation"""
        if not self.running:
            self.running = True
            self.animation = animation.FuncAnimation(
                self.fig, self.update_display,
                interval=self.update_interval, blit=False,
                cache_frame_data=False, save_count=100
            )
            plt.show()

    def stop(self):
        """Stop the animation"""
        if self.running:
            self.running = False
            if self.animation:
                self.animation.event_source.stop()
            plt.close(self.fig)

    def export_screenshot(self, filename: str):
        """Export current display as image"""
        self.fig.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Screenshot saved to {filename}")

    def get_status(self) -> Dict:
        """Get current animation status"""
        return {
            'running': self.running,
            'update_interval': self.update_interval,
            'queue_length': len(self.queue_manager.patient_queue),
            'active_patients': len(self.queue_manager.active_patients)
        }


# Utility functions for testing
def create_test_queue_manager():
    """Create a queue manager with test data"""
    from queue_manager import create_default_resources

    qm = QueueManager()
    rooms, doctors = create_default_resources()

    for room in rooms:
        qm.add_exam_room(room)

    for doctor in doctors:
        qm.add_medical_doctor(doctor)

    qm.start_monitoring()
    return qm


if __name__ == "__main__":
    # Test the animation system
    qm = create_test_queue_manager()

    # Add some test patients
    from core import Patient, ServiceType, MDSpecialty
from gui_optimization import SmartAnimationController, monitor_performance
    import time

    test_patients = [
        Patient(service_type=ServiceType.ROUTINE, md_requirement=MDSpecialty.GENERAL),
        Patient(service_type=ServiceType.URGENT, md_requirement=MDSpecialty.CARDIOLOGIST, priority_level=4),
        Patient(service_type=ServiceType.ROUTINE, md_requirement=MDSpecialty.GENERAL),
        Patient(service_type=ServiceType.SPECIALIST, md_requirement=MDSpecialty.PEDIATRIC, priority_level=3),
    ]

    for patient in test_patients:
        qm.add_patient(patient)
        time.sleep(0.1)  # Small delay between additions

    # Start animation
    anim = HealthcareAnimation(qm, update_interval=2000)
    print("Healthcare Queue Animation started. Close the window to exit.")
