-- Healthcare Queue System Database Schema
-- ======================================

-- Create database schema
CREATE SCHEMA IF NOT EXISTS healthcare_queue;

-- Set search path
SET search_path TO healthcare_queue;

-- Resources table for external API integration
CREATE TABLE IF NOT EXISTS resources (
    id SERIAL PRIMARY KEY,
    resource_id VARCHAR(255) UNIQUE NOT NULL,
    resource_type VARCHAR(50) NOT NULL,           -- 'room', 'doctor', 'equipment'
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'available', -- 'available', 'occupied', 'maintenance', 'offline'
    capacity INTEGER DEFAULT 1,
    specializations JSONB,                        -- JSON array of specialties
    location VARCHAR(255),
    metadata JSONB,                               -- JSON object for additional data
    last_updated TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for resources table
CREATE INDEX IF NOT EXISTS idx_resources_resource_id ON resources(resource_id);
CREATE INDEX IF NOT EXISTS idx_resources_resource_type ON resources(resource_type);
CREATE INDEX IF NOT EXISTS idx_resources_status ON resources(status);
CREATE INDEX IF NOT EXISTS idx_resources_last_updated ON resources(last_updated);

-- Sync log table for API integration
CREATE TABLE IF NOT EXISTS sync_log (
    id SERIAL PRIMARY KEY,
    sync_type VARCHAR(50) NOT NULL DEFAULT 'full_sync',
    resource_type VARCHAR(50) NOT NULL,
    success BOOLEAN NOT NULL,
    records_processed INTEGER DEFAULT 0,
    errors JSONB,                                -- JSON array of error messages
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    duration_seconds INTEGER                     -- sync duration in seconds
);

-- Indexes for sync_log table
CREATE INDEX IF NOT EXISTS idx_sync_log_resource_type ON sync_log(resource_type);
CREATE INDEX IF NOT EXISTS idx_sync_log_timestamp ON sync_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_sync_log_success ON sync_log(success);

-- Notifications table
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    notification_id VARCHAR(255) UNIQUE NOT NULL,
    patient_id VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    notification_type VARCHAR(100) NOT NULL,     -- template type
    priority INTEGER NOT NULL DEFAULT 2,
    channels JSONB,                              -- JSON array of channels used
    status VARCHAR(50) DEFAULT 'queued',         -- 'queued', 'sent', 'failed', 'delivered'
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for notifications table
CREATE INDEX IF NOT EXISTS idx_notifications_patient_id ON notifications(patient_id);
CREATE INDEX IF NOT EXISTS idx_notifications_notification_id ON notifications(notification_id);
CREATE INDEX IF NOT EXISTS idx_notifications_status ON notifications(status);
CREATE INDEX IF NOT EXISTS idx_notifications_timestamp ON notifications(timestamp);
CREATE INDEX IF NOT EXISTS idx_notifications_type ON notifications(notification_type);

-- Notification deliveries table
CREATE TABLE IF NOT EXISTS notification_deliveries (
    id SERIAL PRIMARY KEY,
    notification_id VARCHAR(255) NOT NULL,
    channel VARCHAR(50) NOT NULL,                -- 'sms', 'email', 'push', 'in_app', 'voice'
    recipient VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending', -- 'pending', 'sent', 'delivered', 'failed'
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    delivery_time_seconds DECIMAL(5,2),          -- delivery time in seconds
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- Foreign key to notifications table
    CONSTRAINT fk_notification_deliveries_notification
        FOREIGN KEY (notification_id) REFERENCES notifications(notification_id) ON DELETE CASCADE
);

-- Indexes for notification_deliveries table
CREATE INDEX IF NOT EXISTS idx_notification_deliveries_notification_id ON notification_deliveries(notification_id);
CREATE INDEX IF NOT EXISTS idx_notification_deliveries_channel ON notification_deliveries(channel);
CREATE INDEX IF NOT EXISTS idx_notification_deliveries_status ON notification_deliveries(status);
CREATE INDEX IF NOT EXISTS idx_notification_deliveries_timestamp ON notification_deliveries(timestamp);

-- Patient preferences table (for notification settings)
CREATE TABLE IF NOT EXISTS patient_preferences (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(255) UNIQUE NOT NULL,
    channels JSONB,                              -- JSON array of preferred channels
    quiet_hours_start INTEGER DEFAULT 22,       -- 24-hour format (0-23)
    quiet_hours_end INTEGER DEFAULT 8,          -- 24-hour format (0-23)
    language VARCHAR(10) DEFAULT 'en',
    sms_number VARCHAR(50),
    email_address VARCHAR(255),
    push_token VARCHAR(500),
    timezone VARCHAR(50) DEFAULT 'UTC',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for patient_preferences table
CREATE INDEX IF NOT EXISTS idx_patient_preferences_patient_id ON patient_preferences(patient_id);

-- Audit log table (for compliance)
CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    table_name VARCHAR(100) NOT NULL,
    record_id VARCHAR(255) NOT NULL,
    operation VARCHAR(20) NOT NULL,              -- 'INSERT', 'UPDATE', 'DELETE'
    old_values JSONB,                            -- previous values (for updates)
    new_values JSONB,                            -- new values
    user_id VARCHAR(255),                        -- who made the change
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ip_address INET,                             -- IP address of the change
    user_agent TEXT                              -- User agent string
);

-- Indexes for audit_log table
CREATE INDEX IF NOT EXISTS idx_audit_log_table_record ON audit_log(table_name, record_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_log_user ON audit_log(user_id);

-- Create a function to automatically update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for automatic timestamp updates
CREATE TRIGGER update_resources_updated_at BEFORE UPDATE ON resources
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_notifications_updated_at BEFORE UPDATE ON notifications
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_notification_deliveries_updated_at BEFORE UPDATE ON notification_deliveries
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_patient_preferences_updated_at BEFORE UPDATE ON patient_preferences
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert some sample data for testing
INSERT INTO patient_preferences (patient_id, channels, language)
VALUES ('demo_patient', '["sms", "email"]', 'en')
ON CONFLICT (patient_id) DO NOTHING;

-- Create a view for resource availability summary
CREATE OR REPLACE VIEW resource_availability_summary AS
SELECT
    resource_type,
    status,
    COUNT(*) as count,
    SUM(capacity) as total_capacity,
    jsonb_agg(
        jsonb_build_object(
            'resource_id', resource_id,
            'name', name,
            'location', location
        )
    ) as resources
FROM resources
WHERE status = 'available'
GROUP BY resource_type, status;

-- Grant permissions (adjust as needed for your setup)
GRANT USAGE ON SCHEMA healthcare_queue TO healthcare_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA healthcare_queue TO healthcare_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA healthcare_queue TO healthcare_user;

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_resources_gin_specializations ON resources USING GIN (specializations);
CREATE INDEX IF NOT EXISTS idx_resources_gin_metadata ON resources USING GIN (metadata);
CREATE INDEX IF NOT EXISTS idx_notifications_gin_channels ON notifications USING GIN (channels);
CREATE INDEX IF NOT EXISTS idx_notification_deliveries_gin_errors ON notification_deliveries USING GIN (error_message);

-- Comments for documentation
COMMENT ON SCHEMA healthcare_queue IS 'Healthcare queue management system database schema';
COMMENT ON TABLE resources IS 'External healthcare resources (rooms, doctors, equipment)';
COMMENT ON TABLE sync_log IS 'API synchronization history and error tracking';
COMMENT ON TABLE notifications IS 'Patient notification history';
COMMENT ON TABLE notification_deliveries IS 'Notification delivery tracking and analytics';
COMMENT ON TABLE patient_preferences IS 'Patient notification preferences and settings';
COMMENT ON TABLE audit_log IS 'Audit trail for compliance and debugging';
COMMENT ON VIEW resource_availability_summary IS 'Summary of available resources by type';
