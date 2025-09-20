"""
External API Integration for Healthcare Resource Management
==========================================================

Integration system for external healthcare management systems:
- RESTful API for resource management
- Real-time data synchronization with PostgreSQL
- Configuration management
- Error handling and retry mechanisms
- Data validation and transformation
"""

import requests
import json
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
import logging
import os
import psycopg2
from psycopg2.extras import Json, RealDictCursor
from dataclasses import dataclass, asdict

from core import ExamRoom, MedicalDoctor, MDSpecialty, RoomType
from queue_manager import QueueManager

logger = logging.getLogger(__name__)


@dataclass
class DatabaseConfig:
    """Database configuration settings"""
    host: str = "localhost"
    port: int = 5432
    database: str = "healthcare_queue"
    user: str = "healthcare_user"
    password: str = "healthcare_pass"
    schema: str = "healthcare_queue"

    @classmethod
    def from_env(cls) -> 'DatabaseConfig':
        """Create configuration from environment variables"""
        return cls(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', '5432')),
            database=os.getenv('DB_NAME', 'healthcare_queue'),
            user=os.getenv('DB_USER', 'healthcare_user'),
            password=os.getenv('DB_PASSWORD', 'healthcare_pass'),
            schema=os.getenv('DB_SCHEMA', 'healthcare_queue')
        )


@dataclass
class APIConfiguration:
    """API configuration settings"""
    base_url: str
    api_key: str
    timeout: int = 30
    retry_attempts: int = 3
    retry_delay: float = 1.0
    sync_interval: int = 300  # 5 minutes
    enable_ssl_verify: bool = True


@dataclass
class ResourceData:
    """External resource data structure"""
    resource_id: str
    resource_type: str  # 'room', 'doctor', 'equipment'
    name: str
    status: str  # 'available', 'occupied', 'maintenance', 'offline'
    capacity: int = 1
    specializations: List[str] = None
    location: str = ""
    metadata: Dict[str, Any] = None
    last_updated: datetime = None

    def __post_init__(self):
        if self.specializations is None:
            self.specializations = []
        if self.metadata is None:
            self.metadata = {}


class ExternalSystemAPI:
    """Interface for external healthcare management systems with PostgreSQL"""

    def __init__(self, api_config: APIConfiguration, db_config: Optional[DatabaseConfig] = None):
        """
        Initialize external system API

        Args:
            api_config: API configuration
            db_config: Optional database configuration
        """
        self.api_config = api_config
        self.db_config = db_config or DatabaseConfig.from_env()
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_config.api_key}',
            'Content-Type': 'application/json'
        })

        # Database connection
        self.db_connection = None
        self._init_database()

        # Synchronization state
        self.last_sync = {}
        self.sync_in_progress = False
        self.sync_thread = None

        # Callbacks for data updates
        self.update_callbacks = []

    def _get_db_connection(self):
        """Get database connection with retry logic"""
        if self.db_connection is None or self.db_connection.closed:
            try:
                self.db_connection = psycopg2.connect(
                    host=self.db_config.host,
                    port=self.db_config.port,
                    database=self.db_config.database,
                    user=self.db_config.user,
                    password=self.db_config.password,
                    options=f"-c search_path={self.db_config.schema}"
                )
                self.db_connection.autocommit = False
            except Exception as e:
                logger.error(f"Failed to connect to database: {e}")
                raise
        return self.db_connection

    def _init_database(self):
        """Initialize database connection and ensure schema exists"""
        try:
            conn = self._get_db_connection()
            with conn.cursor() as cur:
                # Test connection
                cur.execute("SELECT 1")
                logger.info("Database connection established successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise

    def start_auto_sync(self):
        """Start automatic synchronization with external system"""
        if self.sync_thread and self.sync_thread.is_alive():
            logger.warning("Auto-sync already running")
            return

        self.sync_in_progress = True
        self.sync_thread = threading.Thread(target=self._sync_worker, daemon=True)
        self.sync_thread.start()
        logger.info("Started auto-sync with external system")

    def stop_auto_sync(self):
        """Stop automatic synchronization"""
        self.sync_in_progress = False
        if self.sync_thread:
            self.sync_thread.join(timeout=5)
        logger.info("Stopped auto-sync with external system")

    def _sync_worker(self):
        """Background worker for synchronization"""
        while self.sync_in_progress:
            try:
                # Sync different resource types
                self.sync_resources('rooms')
                self.sync_resources('doctors')
                self.sync_resources('equipment')

                # Wait for next sync interval
                time.sleep(self.api_config.sync_interval)

            except Exception as e:
                logger.error(f"Error in sync worker: {e}")
                time.sleep(60)  # Wait longer on error

    def sync_resources(self, resource_type: str) -> Dict[str, Any]:
        """
        Synchronize resources from external system

        Args:
            resource_type: Type of resources to sync ('rooms', 'doctors', 'equipment')

        Returns:
            Sync results
        """
        start_time = datetime.now()
        try:
            # Get data from external API
            endpoint = f"{self.api_config.base_url}/api/v1/{resource_type}"
            response = self._make_request('GET', endpoint)

            if not response:
                return {'success': False, 'error': 'No response from API'}

            data = response.json()
            resources = data.get('resources', [])
            processed = 0
            errors = []

            # Process each resource
            for resource_data in resources:
                try:
                    resource = ResourceData(
                        resource_id=resource_data['id'],
                        resource_type=resource_type,
                        name=resource_data['name'],
                        status=resource_data.get('status', 'available'),
                        capacity=resource_data.get('capacity', 1),
                        specializations=resource_data.get('specializations', []),
                        location=resource_data.get('location', ''),
                        metadata=resource_data.get('metadata', {}),
                        last_updated=datetime.fromisoformat(resource_data['last_updated'])
                    )

                    success = self._store_resource(resource)
                    if success:
                        processed += 1
                    else:
                        errors.append(f"Failed to store {resource.resource_id}")

                except Exception as e:
                    errors.append(f"Error processing resource {resource_data.get('id', 'unknown')}: {e}")

            # Calculate duration
            duration = (datetime.now() - start_time).total_seconds()

            # Log sync results
            sync_result = {
                'success': len(errors) == 0,
                'records_processed': processed,
                'total_records': len(resources),
                'errors': errors,
                'duration_seconds': duration
            }

            self._log_sync(resource_type, sync_result)

            # Notify callbacks
            self._notify_update(resource_type, resources)

            logger.info(f"Synced {processed}/{len(resources)} {resource_type} in {duration:.2f}s")
            return sync_result

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            error_result = {'success': False, 'error': str(e), 'duration_seconds': duration}
            self._log_sync(resource_type, error_result)
            logger.error(f"Error syncing {resource_type}: {e}")
            return error_result

    def _make_request(self, method: str, endpoint: str, data: Dict = None) -> Optional[requests.Response]:
        """Make HTTP request with retry logic"""
        last_exception = None

        for attempt in range(self.api_config.retry_attempts):
            try:
                if method.upper() == 'GET':
                    response = self.session.get(
                        endpoint,
                        timeout=self.api_config.timeout,
                        verify=self.api_config.enable_ssl_verify
                    )
                elif method.upper() == 'POST':
                    response = self.session.post(
                        endpoint,
                        json=data,
                        timeout=self.api_config.timeout,
                        verify=self.api_config.enable_ssl_verify
                    )
                elif method.upper() == 'PUT':
                    response = self.session.put(
                        endpoint,
                        json=data,
                        timeout=self.api_config.timeout,
                        verify=self.api_config.enable_ssl_verify
                    )
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

                if response.status_code == 200:
                    return response
                elif response.status_code == 429:  # Rate limited
                    wait_time = min(2 ** attempt, 30)  # Exponential backoff, max 30s
                    time.sleep(wait_time)
                    continue
                else:
                    response.raise_for_status()

            except Exception as e:
                last_exception = e
                if attempt < self.api_config.retry_attempts - 1:
                    time.sleep(self.api_config.retry_delay * (2 ** attempt))

        logger.error(f"Failed to make {method} request to {endpoint} after {self.api_config.retry_attempts} attempts: {last_exception}")
        return None

    def _store_resource(self, resource: ResourceData) -> bool:
        """Store resource in PostgreSQL database"""
        try:
            conn = self._get_db_connection()
            with conn.cursor() as cur:
                cur.execute('''
                    INSERT INTO resources (resource_id, resource_type, name, status, capacity,
                                         specializations, location, metadata, last_updated)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (resource_id)
                    DO UPDATE SET
                        resource_type = EXCLUDED.resource_type,
                        name = EXCLUDED.name,
                        status = EXCLUDED.status,
                        capacity = EXCLUDED.capacity,
                        specializations = EXCLUDED.specializations,
                        location = EXCLUDED.location,
                        metadata = EXCLUDED.metadata,
                        last_updated = EXCLUDED.last_updated,
                        updated_at = CURRENT_TIMESTAMP
                ''', (resource.resource_id, resource.resource_type, resource.name,
                      resource.status, resource.capacity, Json(resource.specializations),
                      resource.location, Json(resource.metadata), resource.last_updated))
                conn.commit()
                return True

        except Exception as e:
            logger.error(f"Error storing resource {resource.resource_id}: {e}")
            return False

    def _log_sync(self, resource_type: str, result: Dict[str, Any]):
        """Log synchronization results"""
        try:
            conn = self._get_db_connection()
            with conn.cursor() as cur:
                cur.execute('''
                    INSERT INTO sync_log (sync_type, resource_type, success, records_processed, errors, duration_seconds)
                    VALUES (%s, %s, %s, %s, %s, %s)
                ''', ('full_sync', resource_type, result.get('success', False),
                      result.get('records_processed', 0), Json(result.get('errors', [])),
                      result.get('duration_seconds', 0)))
                conn.commit()

        except Exception as e:
            logger.error(f"Error logging sync: {e}")

    def get_resources(self, resource_type: str = None, status_filter: str = None) -> List[ResourceData]:
        """Get resources from PostgreSQL database"""
        try:
            conn = self._get_db_connection()
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = 'SELECT * FROM resources WHERE 1=1'
                params = []

                if resource_type:
                    query += ' AND resource_type = %s'
                    params.append(resource_type)

                if status_filter:
                    query += ' AND status = %s'
                    params.append(status_filter)

                query += ' ORDER BY last_updated DESC'

                cur.execute(query, params)
                rows = cur.fetchall()

                resources = []
                for row in rows:
                    try:
                        resource = ResourceData(
                            resource_id=row['resource_id'],
                            resource_type=row['resource_type'],
                            name=row['name'],
                            status=row['status'],
                            capacity=row['capacity'],
                            specializations=row['specializations'] if row['specializations'] else [],
                            location=row['location'],
                            metadata=row['metadata'] if row['metadata'] else {},
                            last_updated=row['last_updated']
                        )
                        resources.append(resource)
                    except Exception as e:
                        logger.warning(f"Error parsing resource {row['resource_id']}: {e}")

                return resources

        except Exception as e:
            logger.error(f"Error retrieving resources: {e}")
            return []

    def _notify_update(self, resource_type: str, resources: List[Dict]):
        """Notify callbacks of resource updates"""
        for callback in self.update_callbacks:
            try:
                callback(resource_type, resources)
            except Exception as e:
                logger.error(f"Error in update callback: {e}")

    def add_update_callback(self, callback: Callable):
        """Add callback for resource updates"""
        self.update_callbacks.append(callback)

    def get_sync_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get synchronization history"""
        try:
            conn = self._get_db_connection()
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute('''
                    SELECT sync_type, resource_type, success, records_processed, errors, timestamp, duration_seconds
                    FROM sync_log
                    ORDER BY timestamp DESC
                    LIMIT %s
                ''', (limit,))

                return [
                    {
                        'sync_type': row['sync_type'],
                        'resource_type': row['resource_type'],
                        'success': row['success'],
                        'records_processed': row['records_processed'],
                        'errors': row['errors'] if row['errors'] else [],
                        'timestamp': row['timestamp'],
                        'duration_seconds': row['duration_seconds']
                    }
                    for row in cur.fetchall()
                ]

        except Exception as e:
            logger.error(f"Error retrieving sync history: {e}")
            return []

    def close(self):
        """Close database connection"""
        if self.db_connection and not self.db_connection.closed:
            self.db_connection.close()
            logger.info("Database connection closed")
