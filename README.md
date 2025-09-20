# Healthcare Queue Management System

A comprehensive Python-based healthcare facility queue management system with real-time animation, patient notifications, and resource optimization.

## Overview

This system provides real-time transparency for patients in healthcare facilities regarding queue positions, waiting times, and resource availability. It handles complex logistics of managing multiple concurrent resources (exam rooms and medical doctors) while maintaining patient engagement and reducing anxiety through clear communication.

## Features

### Core Components
- **Multi-Resource Queue Management**: Track exam room availability and MD availability with different specialties
- **Real-Time Queue Visualization**: Animated queue position updates with visual indicators
- **Patient Notification System**: Multi-channel notifications (SMS, email, in-app, push)
- **Waiting Time Prediction**: Monte Carlo simulation with confidence intervals
- **Patient Flow Simulation**: Realistic patient arrival patterns and service modeling
- **External API Integration**: Connect with external healthcare management systems
- **Comprehensive Testing**: High-volume, emergency, and resource constraint testing

### Technical Highlights
- **Real-time Animation**: 24 FPS animations using matplotlib
- **Priority-based Queuing**: Smart patient prioritization system
- **Resource Optimization**: Dynamic resource allocation algorithms
- **Scalable Architecture**: Thread-safe design for concurrent operations
- **Healthcare-friendly UI**: Accessible design with proper color schemes

## Installation

### Prerequisites
- Python 3.8+
- Docker and Docker Compose (for PostgreSQL database)

### Database Setup (PostgreSQL)

1. **Start PostgreSQL Database**:
```bash
# Using Docker Compose (recommended)
docker-compose up -d postgres

# Or build and run the Dockerfile directly
docker build -t healthcare-postgres .
docker run -d --name healthcare-postgres -p 5432:5432 -e POSTGRES_DB=healthcare_queue healthcare-postgres
```

2. **Verify Database**:
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# Test database connection
python -c "import psycopg2; print('Database connected successfully!')"
```

### Python Dependencies

3. **Install Required Packages**:
```bash
# Install runtime dependencies
pip install -r requirements.txt

# Install development dependencies (optional)
pip install -r requirements-dev.txt
```

**Core Dependencies**:
- `psycopg2-binary` - PostgreSQL adapter for Python
- `matplotlib`, `numpy`, `pandas`, `seaborn` - Data visualization
- `requests` - HTTP requests for API integration

### Environment Configuration

4. **Set Environment Variables** (optional, defaults provided):
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=healthcare_queue
export DB_USER=healthcare_user
export DB_PASSWORD=healthcare_pass
export DB_SCHEMA=healthcare_queue
```

### Quick Start
```bash
# Clone the repository
git clone <repository-url>
cd healthcare-queue-system

# Start database
docker-compose up -d postgres

# Install dependencies
pip install -r requirements.txt

# Run demo mode
python main.py demo

# Run interactive mode
python main.py interactive

# Run comprehensive tests
python main.py test
```

### Alternative: SQLite (Legacy)

For development/testing without Docker, the system can still use SQLite:

```bash
# Install dependencies (without PostgreSQL)
pip install matplotlib numpy pandas seaborn requests

# Run with SQLite (default fallback)
python main.py demo
```

## Usage

### Command Line Modes

#### Demo Mode
```bash
python main.py demo
```
- Shows the system with sample data
- Real-time animation of queue status
- Demonstrates all core features

#### Interactive Mode
```bash
python main.py interactive
```
- Command-line interface for testing
- Add patients manually
- View real-time statistics
- Run custom simulations

#### Simulation Mode
```bash
python main.py simulation
```
- Full-scale patient flow simulation
- Realistic arrival patterns
- Peak hour modeling

#### Test Mode
```bash
python main.py test
```
- Comprehensive test suite
- Performance benchmarks
- Error handling validation

### Interactive Commands

```
HCMS> add routine 2 general          # Add routine patient
HCMS> add urgent 4 cardiologist     # Add urgent patient
HCMS> status                        # Show queue status
HCMS> patients                      # List waiting patients
HCMS> simulate 2                    # Run 2-hour simulation
HCMS> animation                     # Start real-time display
HCMS> test                          # Run quick tests
HCMS> exit                          # Exit application
```

## System Architecture

### Core Components

#### 1. Data Structures (`core.py`)
- `Patient`: Patient information and status
- `ExamRoom`: Exam room resource management
- `MedicalDoctor`: Doctor resource management
- `QueueMetrics`: Real-time performance metrics
- `Notification`: Patient notification system

#### 2. Queue Management (`queue_manager.py`)
- `QueueManager`: Main queue management system
- `PriorityQueue`: Custom priority queue implementation
- Resource allocation algorithms
- Real-time monitoring and updates

#### 3. Animation System (`animation.py`)
- `HealthcareAnimation`: Real-time visualization
- Multi-panel dashboard layout
- Queue position animations
- Resource utilization displays

#### 4. Waiting Time Algorithm (`waiting_time.py`)
- `WaitingTimeCalculator`: Monte Carlo simulation
- Confidence interval calculations
- Dynamic time estimation
- Buffer time for delays

#### 5. Notification System (`notifications.py`)
- `NotificationManager`: Multi-channel notifications
- Template-based messaging
- Rate limiting and quiet hours
- Delivery tracking

#### 6. Patient Simulation (`simulation.py`)
- `PatientFlowSimulator`: Realistic patient generation
- Arrival pattern modeling
- Service duration distributions
- Peak hour simulations

#### 7. API Integration (`api_integration.py`)
- `HealthcareResourceIntegrator`: External system integration
- RESTful API communication
- Data synchronization
- Resource mapping

#### 8. Testing Framework (`testing_framework.py`)
- `HealthcareSystemTester`: Comprehensive testing
- Performance benchmarking
- Error handling validation
- Load testing scenarios

## Configuration

### Basic Setup
```python
from queue_manager import QueueManager, create_default_resources

# Create queue manager with default resources
qm = QueueManager()
rooms, doctors = create_default_resources()

for room in rooms:
    qm.add_exam_room(room)

for doctor in doctors:
    qm.add_medical_doctor(doctor)

qm.start_monitoring()
```

### Custom Resources
```python
from core import ExamRoom, MedicalDoctor, RoomType, MDSpecialty

# Create custom exam room
custom_room = ExamRoom(
    room_id="R001",
    room_type=RoomType.STANDARD,
    capacity=1,
    equipment=["stethoscope", "blood_pressure_monitor"]
)

# Create custom doctor
custom_doctor = MedicalDoctor(
    md_id="D001",
    name="Dr. Smith",
    specialty=MDSpecialty.CARDIOLOGIST,
    avg_consultation_time=35
)

qm.add_exam_room(custom_room)
qm.add_medical_doctor(custom_doctor)
```

### Notification Setup
```python
from notifications import NotificationManager, NotificationPreferences, NotificationChannel

# Create notification manager
notif_manager = NotificationManager()

# Set patient preferences
preferences = NotificationPreferences(
    patient_id="patient_123",
    channels=[NotificationChannel.SMS, NotificationChannel.EMAIL],
    sms_number="+1234567890",
    email_address="patient@example.com"
)

notif_manager.set_patient_preferences(preferences)
notif_manager.start_processing()
```

## Testing

### Running Tests
```bash
# Run comprehensive test suite
python main.py test

# Run specific test scenarios
python -c "from testing_framework import HealthcareSystemTester; tester = HealthcareSystemTester(); tester.run_all_tests()"
```

### Test Scenarios
- **High Volume**: 200+ patients in 8-hour period
- **Emergency Situations**: Critical patients disrupting normal flow
- **Resource Constraints**: Limited rooms or MD availability
- **Mixed Services**: Combination of appointments and walk-ins
- **System Recovery**: Handling after downtime or delays
- **Performance Benchmarks**: Various load testing

## API Integration

### External System Connection
```python
from api_integration import APIConfiguration, HealthcareResourceIntegrator

# Configure API connection
api_config = APIConfiguration(
    base_url="https://your-healthcare-api.com",
    api_key="your-api-key",
    sync_interval=300  # 5 minutes
)

# Create integrator
integrator = HealthcareResourceIntegrator(queue_manager, api_config)
integrator.start_integration()
```

### Resource Synchronization
The system automatically synchronizes with external systems to:
- Update room availability status
- Track doctor schedules and availability
- Monitor equipment status
- Receive real-time updates

## Performance

### Benchmarks
- **Throughput**: Handles 50+ patients per second
- **Memory Usage**: Optimized for long-running deployments
- **Real-time Updates**: 30-second queue position updates
- **Animation**: 24 FPS smooth visualization

### Scalability
- Thread-safe design for concurrent operations
- Efficient data structures for large queues
- Configurable update intervals
- Resource pooling for optimal performance

## Error Handling

### Robust Design
- Graceful degradation under load
- Automatic retry mechanisms for API calls
- Comprehensive logging and monitoring
- Fail-safe resource allocation

### Recovery Mechanisms
- Automatic system recovery after failures
- Queue state persistence
- Notification delivery retry
- Resource status validation

## Contributing

### Development Setup
```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest

# Run linting
flake8 --max-line-length=120 --extend-ignore=E203,W503

# Format code
black --line-length=120 .
```

### Code Structure
```
healthcare-queue-system/
├── core.py              # Data structures and enums
├── queue_manager.py     # Queue management logic
├── animation.py         # Real-time visualization
├── waiting_time.py      # Time estimation algorithms
├── notifications.py     # Notification system
├── simulation.py        # Patient flow simulation
├── api_integration.py   # External system integration
├── testing_framework.py # Comprehensive testing
└── main.py             # Main application
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Built for SESI Saúde Hackathon 2025
- Designed for healthcare facility optimization
- Focus on patient experience and operational efficiency

## Support

For questions or issues:
1. Check the test scenarios in `testing_framework.py`
2. Review the interactive mode commands
3. Examine the comprehensive logging output
4. Run the demo mode to see system behavior

---

**Healthcare Queue Management System v1.0**
*Reducing patient anxiety through transparent, real-time queue management*
