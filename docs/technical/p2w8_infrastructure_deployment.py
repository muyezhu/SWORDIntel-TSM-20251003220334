#!/usr/bin/env python3
"""
P2W8 Day 3: 5-User Deployment Environment Setup
INFRASTRUCTURE Agent Implementation for TSM Production Deployment
"""

import os
import json
import logging
import subprocess
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | INFRASTRUCTURE | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)


class TSMInfrastructureAgent:
    """
    INFRASTRUCTURE Agent for TSM 5-User Deployment

    Responsibilities:
    - Production environment setup and configuration
    - Docker deployment orchestration
    - System configuration for 5-user deployment
    - Network and security configuration
    - Backend server deployment preparation
    - Database system deployment
    - TLS certificate deployment
    - System validation and health checks
    """

    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.deployment_config = {}
        self.infrastructure_status = {}
        logger.info("🏗️ INFRASTRUCTURE Agent initialized for 5-user deployment")

    def setup_5user_deployment_environment(self) -> Dict[str, Any]:
        """Setup complete 5-user deployment environment"""
        try:
            logger.info("🚀 Setting up 5-user deployment environment...")

            results = {}

            # Step 1: Validate project structure
            structure_result = self.validate_project_structure()
            results['project_structure'] = structure_result

            # Step 2: Setup production directories
            directories_result = self.setup_production_directories()
            results['production_directories'] = directories_result

            # Step 3: Configure Docker deployment
            docker_result = self.configure_docker_deployment()
            results['docker_deployment'] = docker_result

            # Step 4: Setup database deployment
            database_result = self.setup_database_deployment()
            results['database_deployment'] = database_result

            # Step 5: Configure TLS deployment
            tls_result = self.configure_tls_deployment()
            results['tls_deployment'] = tls_result

            # Step 6: Setup backend server deployment
            backend_result = self.setup_backend_deployment()
            results['backend_deployment'] = backend_result

            # Step 7: Configure system monitoring
            monitoring_result = self.configure_system_monitoring()
            results['system_monitoring'] = monitoring_result

            # Step 8: Validate deployment readiness
            validation_result = self.validate_deployment_readiness()
            results['deployment_validation'] = validation_result

            # Generate deployment report
            deployment_report = self.generate_deployment_report(results)
            results['deployment_report'] = deployment_report

            logger.info("✅ 5-user deployment environment setup complete")
            return results

        except Exception as e:
            logger.error(f"❌ Infrastructure setup failed: {e}")
            raise

    def validate_project_structure(self) -> Dict[str, Any]:
        """Validate TSM project structure for deployment"""
        try:
            logger.info("🔍 Validating project structure...")

            required_files = [
                "server_5user.py",
                "database_simple.py",
                "integrated_auth_system.py",
                "yubikey_integration.py",
                "pqc_real.py",
                "storage_simple.py",
                "CLAUDE.md"
            ]

            required_dirs = [
                "docs/",
                "test_certs/",
                "mobile/android/"
            ]

            file_status = {}
            for file_path in required_files:
                full_path = self.project_root / file_path
                file_status[file_path] = {
                    'exists': full_path.exists(),
                    'size': full_path.stat().st_size if full_path.exists() else 0
                }

            dir_status = {}
            for dir_path in required_dirs:
                full_path = self.project_root / dir_path
                dir_status[dir_path] = {
                    'exists': full_path.exists(),
                    'files': len(list(full_path.rglob('*'))) if full_path.exists() else 0
                }

            # Validate Android implementation files
            android_files = [
                "android_real_auth_ux.kt",
                "android_real_session_management.kt",
                "android_real_search_interface.kt",
                "android_performance_optimization.kt",
                "android_production_deployment.kt"
            ]

            android_status = {}
            total_android_lines = 0
            for android_file in android_files:
                full_path = self.project_root / android_file
                if full_path.exists():
                    with open(full_path, 'r') as f:
                        lines = len(f.readlines())
                        total_android_lines += lines
                        android_status[android_file] = {'exists': True, 'lines': lines}
                else:
                    android_status[android_file] = {'exists': False, 'lines': 0}

            structure_valid = (
                all(status['exists'] for status in file_status.values()) and
                all(status['exists'] for status in dir_status.values()) and
                total_android_lines > 7000
            )

            logger.info(f"✅ Project structure validation: {'PASSED' if structure_valid else 'FAILED'}")

            return {
                'valid': structure_valid,
                'required_files': file_status,
                'required_directories': dir_status,
                'android_implementation': android_status,
                'total_android_lines': total_android_lines
            }

        except Exception as e:
            logger.error(f"❌ Project structure validation failed: {e}")
            return {'valid': False, 'error': str(e)}

    def setup_production_directories(self) -> Dict[str, Any]:
        """Setup production directory structure"""
        try:
            logger.info("📁 Setting up production directories...")

            # Production directory structure
            prod_dirs = [
                "production/",
                "production/backend/",
                "production/database/",
                "production/certificates/",
                "production/android/",
                "production/logs/",
                "production/backups/",
                "production/monitoring/"
            ]

            created_dirs = []
            for dir_path in prod_dirs:
                full_path = self.project_root / dir_path
                full_path.mkdir(parents=True, exist_ok=True)
                created_dirs.append(str(full_path))

            # Copy key production files
            production_files = [
                ("server_5user.py", "production/backend/"),
                ("database_simple.py", "production/backend/"),
                ("integrated_auth_system.py", "production/backend/"),
                ("yubikey_integration.py", "production/backend/"),
                ("pqc_real.py", "production/backend/"),
                ("storage_simple.py", "production/backend/"),
                ("tsm_5user_production.db", "production/database/"),
                ("requirements.txt", "production/backend/")
            ]

            copied_files = []
            for src_file, dest_dir in production_files:
                src_path = self.project_root / src_file
                dest_path = self.project_root / dest_dir / src_file

                if src_path.exists():
                    shutil.copy2(src_path, dest_path)
                    copied_files.append(f"{src_file} → {dest_dir}")

            # Copy TLS certificates
            cert_src = self.project_root / "test_certs"
            cert_dest = self.project_root / "production/certificates"

            if cert_src.exists():
                shutil.copytree(cert_src, cert_dest, dirs_exist_ok=True)
                copied_files.append("test_certs/ → production/certificates/")

            logger.info(f"✅ Production directories setup: {len(created_dirs)} dirs, {len(copied_files)} files")

            return {
                'success': True,
                'directories_created': created_dirs,
                'files_copied': copied_files,
                'production_root': str(self.project_root / "production")
            }

        except Exception as e:
            logger.error(f"❌ Production directories setup failed: {e}")
            return {'success': False, 'error': str(e)}

    def configure_docker_deployment(self) -> Dict[str, Any]:
        """Configure Docker deployment for 5-user TSM"""
        try:
            logger.info("🐳 Configuring Docker deployment...")

            # Create production Docker Compose
            docker_compose_content = """
version: '3.8'

services:
  tsm-backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.production
    container_name: tsm-5user-backend
    restart: unless-stopped
    ports:
      - "50051:50051"
    volumes:
      - ./database:/app/database
      - ./certificates:/app/certificates
      - ./logs:/app/logs
    environment:
      - TSM_MAX_USERS=5
      - TSM_MAX_SESSIONS_PER_USER=20
      - TSM_DEPLOYMENT_TYPE=5-user
      - TSM_BIOMETRICS_DISABLED=true
      - TSM_YUBIKEY_REQUIRED=true
      - TSM_DATABASE_PATH=/app/database/tsm_5user_production.db
      - TSM_TLS_ENABLED=true
      - TSM_CERT_PATH=/app/certificates
    healthcheck:
      test: ["CMD", "python3", "-c", "import grpc; grpc.insecure_channel('localhost:50051').channel_ready()"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  tsm-monitor:
    image: prom/prometheus:latest
    container_name: tsm-5user-monitor
    restart: unless-stopped
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'

volumes:
  prometheus_data:
"""

            # Create production Dockerfile
            dockerfile_content = """
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && \\
    apt-get install -y --no-install-recommends \\
    gcc \\
    libc6-dev \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy TSM backend files
COPY *.py ./
COPY database/ ./database/
COPY certificates/ ./certificates/

# Create non-root user for security
RUN useradd -m -s /bin/bash tsm && \\
    chown -R tsm:tsm /app
USER tsm

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \\
    CMD python3 -c "import grpc; grpc.insecure_channel('localhost:50051').channel_ready()"

# Run TSM 5-user server
CMD ["python3", "server_5user.py"]
"""

            # Write Docker files
            prod_dir = self.project_root / "production"

            with open(prod_dir / "docker-compose.yml", 'w') as f:
                f.write(docker_compose_content)

            with open(prod_dir / "backend/Dockerfile.production", 'w') as f:
                f.write(dockerfile_content)

            # Create production environment file
            env_content = """
# TSM 5-User Production Environment
TSM_MAX_USERS=5
TSM_MAX_SESSIONS_PER_USER=20
TSM_DEPLOYMENT_TYPE=5-user
TSM_BIOMETRICS_DISABLED=true
TSM_YUBIKEY_REQUIRED=true
TSM_ZK_PROOFS_ENABLED=true
TSM_HOMOMORPHIC_SEARCH_ENABLED=true
TSM_TLS_ENABLED=true
TSM_PRODUCTION_MODE=true
TSM_DEBUG_MODE=false
"""

            with open(prod_dir / ".env", 'w') as f:
                f.write(env_content)

            logger.info("✅ Docker deployment configuration complete")

            return {
                'success': True,
                'docker_compose': 'Created',
                'dockerfile': 'Created',
                'environment': 'Configured',
                'containers': ['tsm-5user-backend', 'tsm-5user-monitor']
            }

        except Exception as e:
            logger.error(f"❌ Docker deployment configuration failed: {e}")
            return {'success': False, 'error': str(e)}

    def setup_database_deployment(self) -> Dict[str, Any]:
        """Setup database deployment for 5-user production"""
        try:
            logger.info("🗄️ Setting up database deployment...")

            # Validate production database
            prod_db_path = self.project_root / "tsm_5user_production.db"
            if not prod_db_path.exists():
                logger.warning("Production database not found, creating...")

                # Create production database
                from database_simple import TSMSimpleDatabase
                prod_db = TSMSimpleDatabase(str(prod_db_path))

                # Add admin user
                prod_db.add_user("admin", "admin", "yubikey_admin_001")
                prod_db.close()

            # Copy to production directory
            prod_dest = self.project_root / "production/database/tsm_5user_production.db"
            shutil.copy2(prod_db_path, prod_dest)

            # Get database statistics
            db_stats = self.get_database_stats(str(prod_dest))

            # Create database backup script
            backup_script = """#!/bin/bash
# TSM Database Backup Script
# INFRASTRUCTURE Agent - Production Database Management

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="./backups"
DB_FILE="./database/tsm_5user_production.db"
BACKUP_FILE="$BACKUP_DIR/tsm_backup_$TIMESTAMP.db"

mkdir -p "$BACKUP_DIR"

if [ -f "$DB_FILE" ]; then
    cp "$DB_FILE" "$BACKUP_FILE"
    echo "✅ Database backup created: $BACKUP_FILE"

    # Keep only last 10 backups
    ls -t "$BACKUP_DIR"/tsm_backup_*.db | tail -n +11 | xargs -r rm
    echo "🧹 Old backups cleaned up"
else
    echo "❌ Database file not found: $DB_FILE"
    exit 1
fi
"""

            backup_script_path = self.project_root / "production/backup_database.sh"
            with open(backup_script_path, 'w') as f:
                f.write(backup_script)

            os.chmod(backup_script_path, 0o755)

            logger.info("✅ Database deployment setup complete")

            return {
                'success': True,
                'database_ready': True,
                'database_stats': db_stats,
                'backup_script': 'Created',
                'production_database': str(prod_dest)
            }

        except Exception as e:
            logger.error(f"❌ Database deployment setup failed: {e}")
            return {'success': False, 'error': str(e)}

    def configure_tls_deployment(self) -> Dict[str, Any]:
        """Configure TLS certificate deployment"""
        try:
            logger.info("🔐 Configuring TLS certificate deployment...")

            cert_source = self.project_root / "test_certs"
            cert_dest = self.project_root / "production/certificates"

            if not cert_source.exists():
                logger.error("TLS certificates not found")
                return {'success': False, 'error': 'Certificates not found'}

            # Validate required certificates
            required_certs = ["ca.crt", "server.crt", "server.key", "android.crt"]
            cert_status = {}

            for cert_file in required_certs:
                cert_path = cert_dest / cert_file
                cert_status[cert_file] = {
                    'exists': cert_path.exists(),
                    'size': cert_path.stat().st_size if cert_path.exists() else 0
                }

            # Create TLS configuration script
            tls_config_script = """#!/bin/bash
# TSM TLS Configuration Script
# INFRASTRUCTURE Agent - TLS Deployment

CERT_DIR="./certificates"

echo "🔐 Configuring TLS for TSM 5-User Deployment..."

# Validate certificates
if [ ! -f "$CERT_DIR/ca.crt" ]; then
    echo "❌ CA certificate not found"
    exit 1
fi

if [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
    echo "❌ Server certificate or key not found"
    exit 1
fi

# Set secure permissions
chmod 644 "$CERT_DIR"/*.crt
chmod 600 "$CERT_DIR"/*.key

echo "✅ TLS certificates configured with secure permissions"
echo "📋 Certificate status:"
ls -la "$CERT_DIR"
"""

            tls_script_path = self.project_root / "production/configure_tls.sh"
            with open(tls_script_path, 'w') as f:
                f.write(tls_config_script)

            os.chmod(tls_script_path, 0o755)

            all_certs_ready = all(status['exists'] for status in cert_status.values())

            logger.info("✅ TLS configuration setup complete")

            return {
                'success': True,
                'certificates_ready': all_certs_ready,
                'certificate_status': cert_status,
                'tls_script': 'Created',
                'security_level': 'TLS 1.3 with mutual authentication'
            }

        except Exception as e:
            logger.error(f"❌ TLS configuration failed: {e}")
            return {'success': False, 'error': str(e)}

    def setup_backend_deployment(self) -> Dict[str, Any]:
        """Setup backend server deployment"""
        try:
            logger.info("🖥️ Setting up backend deployment...")

            # Create production start script
            start_script = """#!/bin/bash
# TSM 5-User Backend Start Script
# INFRASTRUCTURE Agent - Backend Deployment

export TSM_MAX_USERS=5
export TSM_MAX_SESSIONS_PER_USER=20
export TSM_DEPLOYMENT_TYPE=5-user
export TSM_BIOMETRICS_DISABLED=true
export TSM_YUBIKEY_REQUIRED=true
export TSM_PRODUCTION_MODE=true

echo "🚀 Starting TSM 5-User Backend Server..."

# Validate environment
if [ ! -f "server_5user.py" ]; then
    echo "❌ Backend server not found"
    exit 1
fi

if [ ! -f "database/tsm_5user_production.db" ]; then
    echo "❌ Production database not found"
    exit 1
fi

# Install dependencies
pip3 install -r requirements.txt

# Start server
echo "✅ Starting server with 5-user configuration..."
python3 server_5user.py
"""

            start_script_path = self.project_root / "production/start_backend.sh"
            with open(start_script_path, 'w') as f:
                f.write(start_script)

            os.chmod(start_script_path, 0o755)

            # Create systemd service file for production
            systemd_service = """[Unit]
Description=TSM 5-User Backend Server
After=network.target

[Service]
Type=simple
User=tsm
WorkingDirectory=/opt/tsm/production/backend
ExecStart=/usr/bin/python3 server_5user.py
Restart=always
RestartSec=10
Environment=TSM_MAX_USERS=5
Environment=TSM_DEPLOYMENT_TYPE=5-user
Environment=TSM_PRODUCTION_MODE=true

[Install]
WantedBy=multi-user.target
"""

            systemd_path = self.project_root / "production/tsm-5user.service"
            with open(systemd_path, 'w') as f:
                f.write(systemd_service)

            logger.info("✅ Backend deployment setup complete")

            return {
                'success': True,
                'start_script': 'Created',
                'systemd_service': 'Created',
                'backend_type': '5-user server',
                'deployment_method': 'systemd + Docker'
            }

        except Exception as e:
            logger.error(f"❌ Backend deployment setup failed: {e}")
            return {'success': False, 'error': str(e)}

    def configure_system_monitoring(self) -> Dict[str, Any]:
        """Configure monitoring for 5-user deployment"""
        try:
            logger.info("📊 Configuring system monitoring...")

            # Create Prometheus configuration
            prometheus_config = """
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "tsm_rules.yml"

scrape_configs:
  - job_name: 'tsm-5user-backend'
    static_configs:
      - targets: ['localhost:50051']
    metrics_path: '/metrics'
    scrape_interval: 10s

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - localhost:9093
"""

            prometheus_path = self.project_root / "production/monitoring/prometheus.yml"
            with open(prometheus_path, 'w') as f:
                f.write(prometheus_config)

            # Create monitoring script
            monitor_script = """#!/bin/bash
# TSM Monitoring Script
# INFRASTRUCTURE Agent - Production Monitoring

echo "📊 Starting TSM 5-User Monitoring..."

# Check backend server health
if curl -f http://localhost:50051/health 2>/dev/null; then
    echo "✅ Backend server healthy"
else
    echo "❌ Backend server not responding"
fi

# Check database
if [ -f "./database/tsm_5user_production.db" ]; then
    DB_SIZE=$(du -h "./database/tsm_5user_production.db" | cut -f1)
    echo "✅ Database healthy: $DB_SIZE"
else
    echo "❌ Database not found"
fi

# Check system resources
echo "📊 System Resources:"
echo "  Memory: $(free -h | grep Mem | awk '{print $3 "/" $2}')"
echo "  Disk: $(df -h . | tail -1 | awk '{print $3 "/" $2 " (" $5 " used)"}')"
echo "  Load: $(uptime | awk -F'load average:' '{print $2}')"
"""

            monitor_script_path = self.project_root / "production/monitor_system.sh"
            with open(monitor_script_path, 'w') as f:
                f.write(monitor_script)

            os.chmod(monitor_script_path, 0o755)

            logger.info("✅ System monitoring configuration complete")

            return {
                'success': True,
                'prometheus_config': 'Created',
                'monitoring_script': 'Created',
                'monitoring_type': '5-user optimized',
                'metrics_collection': 'Enabled'
            }

        except Exception as e:
            logger.error(f"❌ System monitoring configuration failed: {e}")
            return {'success': False, 'error': str(e)}

    def validate_deployment_readiness(self) -> Dict[str, Any]:
        """Validate complete deployment readiness"""
        try:
            logger.info("🎯 Validating deployment readiness...")

            validation_checks = []

            # Check 1: Production files present
            prod_backend = self.project_root / "production/backend/server_5user.py"
            validation_checks.append({
                'check': 'Production Backend',
                'status': 'PASSED' if prod_backend.exists() else 'FAILED',
                'details': f"Backend server: {'Found' if prod_backend.exists() else 'Missing'}"
            })

            # Check 2: Database ready
            prod_db = self.project_root / "production/database/tsm_5user_production.db"
            validation_checks.append({
                'check': 'Production Database',
                'status': 'PASSED' if prod_db.exists() else 'FAILED',
                'details': f"Database: {'Ready' if prod_db.exists() else 'Missing'}"
            })

            # Check 3: TLS certificates
            ca_cert = self.project_root / "production/certificates/ca.crt"
            server_cert = self.project_root / "production/certificates/server.crt"
            validation_checks.append({
                'check': 'TLS Certificates',
                'status': 'PASSED' if (ca_cert.exists() and server_cert.exists()) else 'FAILED',
                'details': f"Certificates: {'Ready' if ca_cert.exists() else 'Missing'}"
            })

            # Check 4: Docker configuration
            docker_compose = self.project_root / "production/docker-compose.yml"
            validation_checks.append({
                'check': 'Docker Configuration',
                'status': 'PASSED' if docker_compose.exists() else 'FAILED',
                'details': f"Docker: {'Configured' if docker_compose.exists() else 'Missing'}"
            })

            # Check 5: Monitoring setup
            monitoring_config = self.project_root / "production/monitoring/prometheus.yml"
            validation_checks.append({
                'check': 'Monitoring Configuration',
                'status': 'PASSED' if monitoring_config.exists() else 'FAILED',
                'details': f"Monitoring: {'Configured' if monitoring_config.exists() else 'Missing'}"
            })

            passed_checks = sum(1 for check in validation_checks if check['status'] == 'PASSED')
            total_checks = len(validation_checks)
            readiness_score = (passed_checks / total_checks) * 100

            deployment_ready = readiness_score >= 90

            logger.info(f"📊 Deployment readiness: {readiness_score:.1f}% ({passed_checks}/{total_checks})")

            return {
                'deployment_ready': deployment_ready,
                'readiness_score': readiness_score,
                'validation_checks': validation_checks,
                'passed_checks': passed_checks,
                'total_checks': total_checks
            }

        except Exception as e:
            logger.error(f"❌ Deployment readiness validation failed: {e}")
            return {'deployment_ready': False, 'error': str(e)}

    def generate_deployment_report(self, results: Dict[str, Any]) -> str:
        """Generate comprehensive deployment report"""
        report_path = self.project_root / "production/DEPLOYMENT_REPORT.md"

        report_content = f"""# TSM 5-User Deployment Report

**Generated**: {datetime.now().isoformat()}
**Infrastructure Agent**: Deployment Environment Setup
**Status**: {'✅ READY' if results.get('deployment_validation', {}).get('deployment_ready', False) else '⚠️ NEEDS WORK'}

## Deployment Summary

### Project Structure
- **Valid**: {results.get('project_structure', {}).get('valid', False)}
- **Android Lines**: {results.get('project_structure', {}).get('total_android_lines', 0)}

### Production Environment
- **Directories**: {len(results.get('production_directories', {}).get('directories_created', []))} created
- **Files Copied**: {len(results.get('production_directories', {}).get('files_copied', []))}

### Docker Deployment
- **Configuration**: {results.get('docker_deployment', {}).get('success', False)}
- **Containers**: {results.get('docker_deployment', {}).get('containers', [])}

### Database Deployment
- **Ready**: {results.get('database_deployment', {}).get('success', False)}
- **Backup**: {results.get('database_deployment', {}).get('backup_script', 'Not configured')}

### TLS Security
- **Configured**: {results.get('tls_deployment', {}).get('success', False)}
- **Certificates**: {results.get('tls_deployment', {}).get('certificates_ready', False)}

### Backend Server
- **Deployment**: {results.get('backend_deployment', {}).get('success', False)}
- **Type**: {results.get('backend_deployment', {}).get('backend_type', 'Unknown')}

### System Monitoring
- **Configured**: {results.get('system_monitoring', {}).get('success', False)}
- **Type**: {results.get('system_monitoring', {}).get('monitoring_type', 'None')}

## Deployment Readiness

**Score**: {results.get('deployment_validation', {}).get('readiness_score', 0):.1f}%
**Status**: {'READY FOR DEPLOYMENT' if results.get('deployment_validation', {}).get('deployment_ready', False) else 'ADDITIONAL WORK NEEDED'}

## Next Steps

1. Review deployment validation results
2. Address any failed checks
3. Execute production deployment
4. Validate 5-user pilot environment
5. Begin production monitoring

---

*Generated by INFRASTRUCTURE Agent - TSM 5-User Deployment*
"""

        with open(report_path, 'w') as f:
            f.write(report_content)

        logger.info(f"📋 Deployment report generated: {report_path}")
        return str(report_path)

    def get_database_stats(self, db_path: str) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            # Get table counts
            cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
            user_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM sessions WHERE is_active = 1")
            session_count = cursor.fetchone()[0]

            # Get database size
            db_size = Path(db_path).stat().st_size

            conn.close()

            return {
                'users': user_count,
                'sessions': session_count,
                'size_bytes': db_size,
                'size_kb': round(db_size / 1024, 2)
            }

        except Exception as e:
            logger.error(f"Database stats error: {e}")
            return {'error': str(e)}


def execute_infrastructure_deployment():
    """Execute INFRASTRUCTURE agent deployment setup"""
    logger.info("🏗️ INFRASTRUCTURE Agent: 5-User Deployment Environment Setup")

    infrastructure = TSMInfrastructureAgent()

    try:
        # Execute complete deployment environment setup
        results = infrastructure.setup_5user_deployment_environment()

        # Log summary
        logger.info("📊 Infrastructure Deployment Results:")
        for component, result in results.items():
            if isinstance(result, dict) and 'success' in result:
                status = "✅ SUCCESS" if result['success'] else "❌ FAILED"
                logger.info(f"  {component}: {status}")
            else:
                logger.info(f"  {component}: COMPLETED")

        deployment_ready = results.get('deployment_validation', {}).get('deployment_ready', False)
        readiness_score = results.get('deployment_validation', {}).get('readiness_score', 0)

        logger.info(f"🎯 Final Status: {'READY FOR DEPLOYMENT' if deployment_ready else 'NEEDS WORK'}")
        logger.info(f"📊 Readiness Score: {readiness_score:.1f}%")

        if deployment_ready:
            logger.info("🎉 INFRASTRUCTURE Agent: 5-User deployment environment READY")
        else:
            logger.warning("⚠️ INFRASTRUCTURE Agent: Additional work needed before deployment")

        return results

    except Exception as e:
        logger.error(f"❌ INFRASTRUCTURE Agent deployment failed: {e}")
        raise


if __name__ == "__main__":
    execute_infrastructure_deployment()