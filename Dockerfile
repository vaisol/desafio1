# Dockerfile for PostgreSQL Database
# ===================================

FROM postgres:15

# Set environment variables
ENV POSTGRES_DB=healthcare_queue
ENV POSTGRES_USER=healthcare_user
ENV POSTGRES_PASSWORD=healthcare_pass

# Copy initialization scripts
COPY init-scripts/ /docker-entrypoint-initdb.d/

# Expose PostgreSQL port
EXPOSE 5432

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD pg_isready -U healthcare_user -d healthcare_queue
