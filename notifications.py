"""
Patient Notification System
===========================

Comprehensive notification system for healthcare queue management:
- Real-time patient notifications
- Multiple notification channels (SMS, email, in-app)
- Priority-based notification handling
- Notification history and analytics
- Emergency alert system
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
import logging
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
import sqlite3
from dataclasses import dataclass, asdict

from core import Notification, Patient, ServiceStatus

logger = logging.getLogger(__name__)


class NotificationChannel(Enum):
    """Supported notification channels"""
    SMS = "sms"
    EMAIL = "email"
    IN_APP = "in_app"
    VOICE = "voice"
    PUSH = "push"


class NotificationPriority(Enum):
    """Notification priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


class NotificationTemplate(Enum):
    """Predefined notification templates"""
    POSITION_UPDATE = "position_update"
    WAIT_TIME_UPDATE = "wait_time_update"
    SERVICE_START = "service_start"
    SERVICE_COMPLETE = "service_complete"
    DELAY_WARNING = "delay_warning"
    NEXT_PATIENT = "next_patient"
    APPOINTMENT_REMINDER = "appointment_reminder"
    EMERGENCY_ALERT = "emergency_alert"


@dataclass
class NotificationPreferences:
    """Patient notification preferences"""
    patient_id: str
    channels: List[NotificationChannel] = None
    quiet_hours_start: Optional[int] = 22  # 10 PM
    quiet_hours_end: Optional[int] = 8    # 8 AM
    language: str = "en"
    sms_number: Optional[str] = None
    email_address: Optional[str] = None
    push_token: Optional[str] = None


@dataclass
class NotificationDelivery:
    """Record of notification delivery attempt"""
    notification_id: str
    channel: NotificationChannel
    recipient: str
    status: str  # 'sent', 'failed', 'pending'
    timestamp: datetime
    error_message: Optional[str] = None
    delivery_time: Optional[float] = None  # seconds


class NotificationManager:
    """Advanced notification management system"""

    def __init__(self, db_path: str = "notifications.db"):
        """
        Initialize notification manager

        Args:
            db_path: Path to SQLite database for notification storage
        """
        self.db_path = db_path
        self._init_database()

        # Notification preferences storage
        self.patient_preferences: Dict[str, NotificationPreferences] = {}

        # Active notifications queue
        self.notification_queue = []
        self._notification_lock = threading.Lock()

        # Notification handlers for different channels
        self.notification_handlers = {
            NotificationChannel.SMS: self._send_sms,
            NotificationChannel.EMAIL: self._send_email,
            NotificationChannel.IN_APP: self._send_in_app,
            NotificationChannel.PUSH: self._send_push_notification,
        }

        # Template storage
        self.templates = self._initialize_templates()

        # Background processing
        self._running = False
        self._worker_thread = None
        self.notification_callbacks = []

        # Rate limiting
        self._rate_limits = {
            NotificationChannel.SMS: 10,      # per hour per patient
            NotificationChannel.EMAIL: 20,    # per hour per patient
            NotificationChannel.PUSH: 50,     # per hour per patient
        }
        self._sent_notifications = {}  # patient_id -> {channel -> [timestamps]}

    def _init_database(self):
        """Initialize SQLite database for notification storage"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS notifications (
                    id TEXT PRIMARY KEY,
                    patient_id TEXT,
                    message TEXT,
                    notification_type TEXT,
                    priority INTEGER,
                    channels TEXT,
                    timestamp DATETIME,
                    status TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.execute('''
                CREATE TABLE IF NOT EXISTS notification_deliveries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    notification_id TEXT,
                    channel TEXT,
                    recipient TEXT,
                    status TEXT,
                    timestamp DATETIME,
                    error_message TEXT,
                    delivery_time REAL,
                    FOREIGN KEY (notification_id) REFERENCES notifications (id)
                )
            ''')

            conn.execute('''
                CREATE TABLE IF NOT EXISTS notification_preferences (
                    patient_id TEXT PRIMARY KEY,
                    channels TEXT,
                    quiet_hours_start INTEGER,
                    quiet_hours_end INTEGER,
                    language TEXT,
                    sms_number TEXT,
                    email_address TEXT,
                    push_token TEXT,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.commit()

    def _initialize_templates(self) -> Dict[str, Dict[str, str]]:
        """Initialize notification message templates"""
        return {
            NotificationTemplate.POSITION_UPDATE.value: {
                'en': "Your position in queue has been updated to: {position}. Estimated wait time: {wait_time} minutes.",
                'pt': "Sua posição na fila foi atualizada para: {position}. Tempo estimado de espera: {wait_time} minutos.",
                'es': "Su posición en la cola ha sido actualizada a: {position}. Tiempo estimado de espera: {wait_time} minutos."
            },
            NotificationTemplate.WAIT_TIME_UPDATE.value: {
                'en': "Your estimated wait time has been updated to: {wait_time} minutes (confidence: {confidence_lower}-{confidence_upper} minutes).",
                'pt': "Seu tempo estimado de espera foi atualizado para: {wait_time} minutos (confiança: {confidence_lower}-{confidence_upper} minutos).",
                'es': "Su tiempo estimado de espera ha sido actualizado a: {wait_time} minutos (confianza: {confidence_lower}-{confidence_upper} minutos)."
            },
            NotificationTemplate.SERVICE_START.value: {
                'en': "Your service is starting now. Please proceed to room {room_id} with Dr. {doctor_name}.",
                'pt': "Seu atendimento está começando agora. Por favor, dirija-se à sala {room_id} com Dr. {doctor_name}.",
                'es': "Su servicio está comenzando ahora. Por favor, proceda a la sala {room_id} con el Dr. {doctor_name}."
            },
            NotificationTemplate.SERVICE_COMPLETE.value: {
                'en': "Your service has been completed. Thank you for choosing our facility!",
                'pt': "Seu atendimento foi concluído. Obrigado por escolher nossa instituição!",
                'es': "Su servicio ha sido completado. ¡Gracias por elegir nuestra institución!"
            },
            NotificationTemplate.DELAY_WARNING.value: {
                'en': "We apologize for the delay. Your service may be delayed by approximately {delay_minutes} minutes due to high demand.",
                'pt': "Pedimos desculpas pelo atraso. Seu atendimento pode ser adiado em aproximadamente {delay_minutes} minutos devido à alta demanda.",
                'es': "Disculpe el retraso. Su servicio puede retrasarse aproximadamente {delay_minutes} minutos debido a la alta demanda."
            },
            NotificationTemplate.NEXT_PATIENT.value: {
                'en': "You are next in line. Please prepare to be called shortly.",
                'pt': "Você é o próximo na fila. Por favor, prepare-se para ser chamado em breve.",
                'es': "Usted es el siguiente en la fila. Por favor, prepárese para ser llamado pronto."
            },
            NotificationTemplate.APPOINTMENT_REMINDER.value: {
                'en': "Reminder: You have an appointment scheduled for {appointment_time}. Please arrive 15 minutes early.",
                'pt': "Lembrete: Você tem uma consulta marcada para {appointment_time}. Por favor, chegue 15 minutos mais cedo.",
                'es': "Recordatorio: Tiene una cita programada para {appointment_time}. Por favor, llegue 15 minutos antes."
            },
            NotificationTemplate.EMERGENCY_ALERT.value: {
                'en': "EMERGENCY: Please proceed immediately to the emergency area. Medical staff are on their way.",
                'pt': "EMERGÊNCIA: Por favor, dirija-se imediatamente à área de emergência. A equipe médica está a caminho.",
                'es': "EMERGENCIA: Por favor, proceda inmediatamente al área de emergencia. El personal médico está en camino."
            }
        }

    def set_patient_preferences(self, preferences: NotificationPreferences):
        """Set notification preferences for a patient"""
        self.patient_preferences[preferences.patient_id] = preferences

        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            channels_json = json.dumps([c.value for c in preferences.channels])
            conn.execute('''
                INSERT OR REPLACE INTO notification_preferences
                (patient_id, channels, quiet_hours_start, quiet_hours_end, language,
                 sms_number, email_address, push_token)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (preferences.patient_id, channels_json, preferences.quiet_hours_start,
                  preferences.quiet_hours_end, preferences.language, preferences.sms_number,
                  preferences.email_address, preferences.push_token))
            conn.commit()

    def get_patient_preferences(self, patient_id: str) -> Optional[NotificationPreferences]:
        """Get notification preferences for a patient"""
        if patient_id in self.patient_preferences:
            return self.patient_preferences[patient_id]

        # Load from database
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                'SELECT * FROM notification_preferences WHERE patient_id = ?',
                (patient_id,)
            ).fetchone()

            if row:
                preferences = NotificationPreferences(
                    patient_id=row[0],
                    channels=[NotificationChannel(c) for c in json.loads(row[1])],
                    quiet_hours_start=row[2],
                    quiet_hours_end=row[3],
                    language=row[4],
                    sms_number=row[5],
                    email_address=row[6],
                    push_token=row[7]
                )
                self.patient_preferences[patient_id] = preferences
                return preferences

        return None

    def send_notification(self, patient: Patient, template: NotificationTemplate,
                         template_data: Dict[str, Any], priority: NotificationPriority = NotificationPriority.NORMAL,
                         force_channels: List[NotificationChannel] = None) -> str:
        """
        Send notification to patient using specified template

        Args:
            patient: Patient to notify
            template: Notification template to use
            template_data: Data to fill in template
            priority: Notification priority
            force_channels: Force specific channels (overrides preferences)

        Returns:
            notification_id: ID of created notification
        """
        preferences = self.get_patient_preferences(patient.patient_id)

        if not preferences:
            # Create default preferences
            preferences = NotificationPreferences(
                patient_id=patient.patient_id,
                channels=[NotificationChannel.IN_APP]
            )
            self.set_patient_preferences(preferences)

        # Check quiet hours
        if self._is_quiet_hours(preferences) and priority.value < NotificationPriority.URGENT.value:
            logger.info(f"Skipping notification for {patient.patient_id} - quiet hours")
            return None

        # Check rate limits
        if not self._check_rate_limits(patient.patient_id, preferences.channels, priority):
            logger.warning(f"Rate limit exceeded for patient {patient.patient_id}")
            return None

        # Format message
        language = preferences.language if preferences.language in self.templates[template.value] else 'en'
        template_text = self.templates[template.value][language]
        message = template_text.format(**template_data)

        # Create notification record
        notification_id = f"notif_{patient.patient_id}_{int(time.time())}"

        notification = Notification(
            notification_id=notification_id,
            patient_id=patient.patient_id,
            message=message,
            notification_type=template.value,
            priority=priority.value
        )

        # Save to database
        self._save_notification(notification)

        # Determine channels
        channels = force_channels or preferences.channels

        # Queue notification for delivery
        with self._notification_lock:
            self.notification_queue.append({
                'notification': notification,
                'channels': channels,
                'preferences': preferences
            })

        # Send to callbacks
        self._notify_callbacks(notification)

        logger.info(f"Queued notification {notification_id} for patient {patient.patient_id}")
        return notification_id

    def _is_quiet_hours(self, preferences: NotificationPreferences) -> bool:
        """Check if current time is within quiet hours"""
        current_hour = datetime.now().hour

        if preferences.quiet_hours_start <= preferences.quiet_hours_end:
            # Same day (e.g., 22:00 to 08:00)
            return preferences.quiet_hours_start <= current_hour <= preferences.quiet_hours_end
        else:
            # Overnight (e.g., 22:00 to 08:00 next day)
            return current_hour >= preferences.quiet_hours_start or current_hour <= preferences.quiet_hours_end

    def _check_rate_limits(self, patient_id: str, channels: List[NotificationChannel],
                          priority: NotificationPriority) -> bool:
        """Check if rate limits allow sending notification"""
        # Skip rate limiting for high priority notifications
        if priority.value >= NotificationPriority.HIGH.value:
            return True

        current_time = time.time()
        hour_ago = current_time - 3600

        # Clean old records
        for channel in channels:
            if patient_id not in self._sent_notifications:
                self._sent_notifications[patient_id] = {}

            if channel not in self._sent_notifications[patient_id]:
                self._sent_notifications[patient_id][channel] = []

            # Remove old timestamps
            self._sent_notifications[patient_id][channel] = [
                ts for ts in self._sent_notifications[patient_id][channel]
                if ts > hour_ago
            ]

            # Check limit
            if len(self._sent_notifications[patient_id][channel]) >= self._rate_limits.get(channel, 10):
                return False

            # Add current timestamp
            self._sent_notifications[patient_id][channel].append(current_time)

        return True

    def _save_notification(self, notification: Notification):
        """Save notification to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO notifications
                (id, patient_id, message, notification_type, priority, channels, timestamp, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (notification.notification_id, notification.patient_id, notification.message,
                  notification.notification_type, notification.priority, '', notification.timestamp,
                  'queued'))
            conn.commit()

    def _send_sms(self, notification: Notification, recipient: str, preferences: NotificationPreferences):
        """Send SMS notification"""
        # This would integrate with SMS service provider (Twilio, AWS SNS, etc.)
        # For now, just log
        logger.info(f"SMS to {recipient}: {notification.message}")

        delivery = NotificationDelivery(
            notification_id=notification.notification_id,
            channel=NotificationChannel.SMS,
            recipient=recipient,
            status='sent',
            timestamp=datetime.now(),
            delivery_time=0.5
        )

        self._record_delivery(delivery)
        return True

    def _send_email(self, notification: Notification, recipient: str, preferences: NotificationPreferences):
        """Send email notification"""
        # This would integrate with email service
        # For now, just log
        logger.info(f"Email to {recipient}: {notification.message}")

        delivery = NotificationDelivery(
            notification_id=notification.notification_id,
            channel=NotificationChannel.EMAIL,
            recipient=recipient,
            status='sent',
            timestamp=datetime.now(),
            delivery_time=1.0
        )

        self._record_delivery(delivery)
        return True

    def _send_in_app(self, notification: Notification, recipient: str, preferences: NotificationPreferences):
        """Send in-app notification"""
        # This would integrate with the application
        logger.info(f"In-app notification for {recipient}: {notification.message}")

        delivery = NotificationDelivery(
            notification_id=notification.notification_id,
            channel=NotificationChannel.IN_APP,
            recipient=recipient,
            status='sent',
            timestamp=datetime.now(),
            delivery_time=0.1
        )

        self._record_delivery(delivery)
        return True

    def _send_push_notification(self, notification: Notification, recipient: str, preferences: NotificationPreferences):
        """Send push notification"""
        # This would integrate with push notification service (FCM, APNs, etc.)
        logger.info(f"Push notification to {recipient}: {notification.message}")

        delivery = NotificationDelivery(
            notification_id=notification.notification_id,
            channel=NotificationChannel.PUSH,
            recipient=recipient,
            status='sent',
            timestamp=datetime.now(),
            delivery_time=0.3
        )

        self._record_delivery(delivery)
        return True

    def _record_delivery(self, delivery: NotificationDelivery):
        """Record notification delivery attempt"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO notification_deliveries
                (notification_id, channel, recipient, status, timestamp, error_message, delivery_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (delivery.notification_id, delivery.channel.value, delivery.recipient,
                  delivery.status, delivery.timestamp, delivery.error_message, delivery.delivery_time))
            conn.commit()

    def start_processing(self):
        """Start background notification processing"""
        if not self._running:
            self._running = True
            self._worker_thread = threading.Thread(target=self._process_queue, daemon=True)
            self._worker_thread.start()
            logger.info("Started notification processing")

    def stop_processing(self):
        """Stop background notification processing"""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join()
        logger.info("Stopped notification processing")

    def _process_queue(self):
        """Background worker to process notification queue"""
        while self._running:
            try:
                # Process notifications
                with self._notification_lock:
                    if self.notification_queue:
                        notification_data = self.notification_queue.pop(0)
                    else:
                        notification_data = None

                if notification_data:
                    self._deliver_notification(notification_data)

                # Sleep between processing
                time.sleep(1)

            except Exception as e:
                logger.error(f"Error processing notification queue: {e}")
                time.sleep(5)

    def _deliver_notification(self, notification_data: Dict):
        """Deliver notification through all specified channels"""
        notification = notification_data['notification']
        channels = notification_data['channels']
        preferences = notification_data['preferences']

        for channel in channels:
            if channel in self.notification_handlers:
                try:
                    # Get recipient based on channel
                    recipient = self._get_recipient_for_channel(channel, preferences)

                    if recipient:
                        success = self.notification_handlers[channel](
                            notification, recipient, preferences
                        )

                        if success:
                            logger.info(f"Successfully sent {channel.value} notification to {notification.patient_id}")
                        else:
                            logger.warning(f"Failed to send {channel.value} notification to {notification.patient_id}")

                except Exception as e:
                    logger.error(f"Error sending {channel.value} notification: {e}")

                    # Record failure
                    delivery = NotificationDelivery(
                        notification_id=notification.notification_id,
                        channel=channel,
                        recipient=preferences.patient_id,
                        status='failed',
                        timestamp=datetime.now(),
                        error_message=str(e)
                    )
                    self._record_delivery(delivery)

    def _get_recipient_for_channel(self, channel: NotificationChannel, preferences: NotificationPreferences) -> Optional[str]:
        """Get recipient address for specific channel"""
        if channel == NotificationChannel.SMS:
            return preferences.sms_number
        elif channel == NotificationChannel.EMAIL:
            return preferences.email_address
        elif channel == NotificationChannel.PUSH:
            return preferences.push_token
        else:
            return preferences.patient_id  # For in-app notifications

    def _notify_callbacks(self, notification: Notification):
        """Notify registered callbacks"""
        for callback in self.notification_callbacks:
            try:
                callback(notification)
            except Exception as e:
                logger.error(f"Error in notification callback: {e}")

    def add_callback(self, callback: Callable):
        """Add callback for notifications"""
        self.notification_callbacks.append(callback)

    def get_notification_history(self, patient_id: str, limit: int = 50) -> List[Notification]:
        """Get notification history for patient"""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute('''
                SELECT id, patient_id, message, notification_type, priority, timestamp, status
                FROM notifications
                WHERE patient_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (patient_id, limit)).fetchall()

            return [
                Notification(
                    notification_id=row[0],
                    patient_id=row[1],
                    message=row[2],
                    notification_type=row[3],
                    priority=row[4],
                    timestamp=row[5]
                )
                for row in rows
            ]

    def get_delivery_stats(self) -> Dict[str, Any]:
        """Get notification delivery statistics"""
        with sqlite3.connect(self.db_path) as conn:
            # Count by status
            status_counts = {}
            for row in conn.execute('SELECT status, COUNT(*) FROM notification_deliveries GROUP BY status').fetchall():
                status_counts[row[0]] = row[1]

            # Count by channel
            channel_counts = {}
            for row in conn.execute('SELECT channel, COUNT(*) FROM notification_deliveries GROUP BY channel').fetchall():
                channel_counts[row[0]] = row[1]

            return {
                'total_deliveries': sum(status_counts.values()),
                'status_breakdown': status_counts,
                'channel_breakdown': channel_counts
            }


# Convenience functions for common notifications
def notify_position_update(notification_manager: NotificationManager, patient: Patient, position: int, wait_time: float):
    """Send position update notification"""
    return notification_manager.send_notification(
        patient,
        NotificationTemplate.POSITION_UPDATE,
        {'position': position, 'wait_time': f"{wait_time:.1f}"}
    )


def notify_wait_time_update(notification_manager: NotificationManager, patient: Patient,
                           estimated_time: float, confidence_lower: float, confidence_upper: float):
    """Send wait time update notification"""
    return notification_manager.send_notification(
        patient,
        NotificationTemplate.WAIT_TIME_UPDATE,
        {
            'wait_time': f"{estimated_time:.1f}",
            'confidence_lower': f"{confidence_lower:.1f}",
            'confidence_upper': f"{confidence_upper:.1f}"
        }
    )


def notify_service_start(notification_manager: NotificationManager, patient: Patient, room_id: str, doctor_name: str):
    """Send service start notification"""
    return notification_manager.send_notification(
        patient,
        NotificationTemplate.SERVICE_START,
        {'room_id': room_id, 'doctor_name': doctor_name},
        priority=NotificationPriority.HIGH
    )


if __name__ == "__main__":
    # Test the notification system
    from core import Patient, ServiceType, MDSpecialty

    # Create notification manager
    manager = NotificationManager()

    # Create test patient
    patient = Patient(
        patient_id="test_patient_123",
        service_type=ServiceType.URGENT,
        md_requirement=MDSpecialty.GENERAL,
        contact_info={
            'sms': '+1234567890',
            'email': 'patient@example.com'
        }
    )

    # Set preferences
    preferences = NotificationPreferences(
        patient_id=patient.patient_id,
        channels=[NotificationChannel.SMS, NotificationChannel.EMAIL],
        sms_number='+1234567890',
        email_address='patient@example.com'
    )
    manager.set_patient_preferences(preferences)

    # Start processing
    manager.start_processing()

    # Send test notifications
    try:
        # Position update
        manager.send_notification(
            patient,
            NotificationTemplate.POSITION_UPDATE,
            {'position': '3', 'wait_time': '25.5'}
        )

        # Wait time update
        manager.send_notification(
            patient,
            NotificationTemplate.WAIT_TIME_UPDATE,
            {
                'wait_time': '22.3',
                'confidence_lower': '18.1',
                'confidence_upper': '28.7'
            }
        )

        print("Test notifications sent successfully")

    finally:
        manager.stop_processing()
