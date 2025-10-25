#!/usr/bin/env python3
"""
Configuration validation script for Evolutionary ObsidianOS
Usage: python validate_config.py [--config-file CONFIG] [--environment ENV] [--fix-issues]
"""

import argparse
import json
import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Any, Tuple
import re
import socket
import subprocess

class ConfigValidator:
    def __init__(self, config_file: str, environment: str = "production"):
        self.config_file = Path(config_file)
        self.environment = environment
        self.issues = []
        self.warnings = []
        self.config = {}
        
    def load_config(self) -> bool:
        """Load and parse the configuration file."""
        try:
            with open(self.config_file, 'r') as f:
                self.config = yaml.safe_load(f)
            return True
        except FileNotFoundError:
            self.issues.append(f"Configuration file not found: {self.config_file}")
            return False
        except yaml.YAMLError as e:
            self.issues.append(f"YAML parsing error: {e}")
            return False
    
    def validate_system_config(self) -> None:
        """Validate system configuration section."""
        system = self.config.get('system', {})
        
        # Check required fields
        required_fields = ['environment', 'data_dir', 'backup_dir', 'max_workers']
        for field in required_fields:
            if field not in system:
                self.issues.append(f"Missing required system field: {field}")
        
        # Validate environment
        if system.get('environment') != self.environment:
            self.warnings.append(f"Environment mismatch: config={system.get('environment')}, expected={self.environment}")
        
        # Validate directories
        for dir_field in ['data_dir', 'backup_dir', 'temp_dir']:
            dir_path = system.get(dir_field)
            if dir_path and not os.path.exists(dir_path):
                self.warnings.append(f"Directory does not exist: {dir_path}")
        
        # Validate worker count
        max_workers = system.get('max_workers', 0)
        if max_workers < 1 or max_workers > 64:
            self.issues.append(f"Invalid max_workers value: {max_workers} (should be 1-64)")
    
    def validate_database_config(self) -> None:
        """Validate database configuration section."""
        db = self.config.get('database', {})
        
        # Check required fields
        required_fields = ['type', 'host', 'port', 'name', 'user']
        for field in required_fields:
            if field not in db:
                self.issues.append(f"Missing required database field: {field}")
        
        # Validate database type
        if db.get('type') not in ['postgresql', 'mysql']:
            self.issues.append(f"Unsupported database type: {db.get('type')}")
        
        # Validate port
        port = db.get('port', 0)
        if not isinstance(port, int) or port < 1 or port > 65535:
            self.issues.append(f"Invalid database port: {port}")
        
        # Check if password is set via environment variable
        password = db.get('password', '')
        if not password or not password.startswith('${'):
            self.issues.append("Database password should be set via environment variable")
        
        # Validate connection pool settings
        pool_size = db.get('pool_size', 0)
        if pool_size < 1 or pool_size > 100:
            self.warnings.append(f"Database pool_size may be suboptimal: {pool_size}")
    
    def validate_redis_config(self) -> None:
        """Validate Redis configuration section."""
        redis = self.config.get('redis', {})
        
        # Check required fields
        required_fields = ['host', 'port', 'db']
        for field in required_fields:
            if field not in redis:
                self.issues.append(f"Missing required Redis field: {field}")
        
        # Validate port
        port = redis.get('port', 0)
        if not isinstance(port, int) or port < 1 or port > 65535:
            self.issues.append(f"Invalid Redis port: {port}")
        
        # Validate database number
        db_num = redis.get('db', -1)
        if not isinstance(db_num, int) or db_num < 0 or db_num > 15:
            self.issues.append(f"Invalid Redis database number: {db_num}")
        
        # Check password
        password = redis.get('password', '')
        if not password or not password.startswith('${'):
            self.issues.append("Redis password should be set via environment variable")
    
    def validate_security_config(self) -> None:
        """Validate security configuration section."""
        security = self.config.get('security', {})
        
        # Check required fields
        required_fields = ['secret_key', 'jwt_secret', 'encryption_algorithm']
        for field in required_fields:
            if field not in security:
                self.issues.append(f"Missing required security field: {field}")
        
        # Validate secret keys are environment variables
        for key_field in ['secret_key', 'jwt_secret']:
            key_value = security.get(key_field, '')
            if not key_value or not key_value.startswith('${'):
                self.issues.append(f"Security {key_field} should be set via environment variable")
        
        # Validate encryption algorithm
        encryption_algo = security.get('encryption_algorithm', '')
        if encryption_algo not in ['AES-256-GCM', 'AES-256-CBC', 'ChaCha20-Poly1305']:
            self.issues.append(f"Unsupported encryption algorithm: {encryption_algo}")
        
        # Validate SSL certificate paths
        for cert_field in ['ssl_cert_path', 'ssl_key_path']:
            cert_path = security.get(cert_field)
            if cert_path and not os.path.exists(cert_path):
                self.warnings.append(f"SSL certificate file not found: {cert_path}")
        
        # Validate password policy
        min_length = security.get('password_min_length', 0)
        if min_length < 8:
            self.warnings.append(f"Password minimum length is weak: {min_length} (recommend 12+)")
        
        # Check MFA requirement for production
        if self.environment == 'production' and not security.get('require_mfa', False):
            self.warnings.append("MFA should be required in production environment")
    
    def validate_ai_components_config(self) -> None:
        """Validate AI components configuration section."""
        ai_components = self.config.get('ai_components', {})
        
        # Check Super AI components
        for component in ['super_ai_alpha', 'super_ai_omega']:
            comp_config = ai_components.get(component, {})
            if not comp_config:
                self.issues.append(f"Missing AI component configuration: {component}")
                continue
            
            # Validate model path
            model_path = comp_config.get('model_path')
            if not model_path:
                self.issues.append(f"Missing model_path for {component}")
            elif not os.path.exists(model_path):
                self.warnings.append(f"Model path does not exist: {model_path}")
            
            # Validate memory allocation
            max_memory = comp_config.get('max_memory', '')
            if not self._validate_memory_size(max_memory):
                self.issues.append(f"Invalid max_memory for {component}: {max_memory}")
            
            # Validate GPU allocation
            gpu_allocation = comp_config.get('gpu_allocation', 0)
            if not isinstance(gpu_allocation, (int, float)) or gpu_allocation < 0 or gpu_allocation > 1:
                self.issues.append(f"Invalid gpu_allocation for {component}: {gpu_allocation}")
        
        # Check Bridger configuration
        bridger = ai_components.get('bridger', {})
        if bridger:
            consensus_nodes = bridger.get('consensus_nodes', 0)
            consensus_threshold = bridger.get('consensus_threshold', 0)
            
            if consensus_nodes < 3:
                self.issues.append(f"Bridger consensus_nodes should be at least 3: {consensus_nodes}")
            
            if consensus_threshold < 2 or consensus_threshold > consensus_nodes:
                self.issues.append(f"Invalid Bridger consensus_threshold: {consensus_threshold}")
        
        # Check specialized components
        specialized = ai_components.get('specialized_components', {})
        required_components = ['sentinel', 'interpreter', 'architect', 'warden', 'chronicler', 'umbra']
        
        for component in required_components:
            if component not in specialized:
                self.issues.append(f"Missing specialized component: {component}")
    
    def validate_performance_config(self) -> None:
        """Validate performance configuration section."""
        performance = self.config.get('performance', {})
        
        # Validate adaptive fidelity
        adaptive_fidelity = performance.get('adaptive_fidelity', {})
        if adaptive_fidelity.get('enabled', False):
            min_confidence = adaptive_fidelity.get('min_confidence', 0)
            if not isinstance(min_confidence, (int, float)) or min_confidence < 0 or min_confidence > 1:
                self.issues.append(f"Invalid adaptive_fidelity min_confidence: {min_confidence}")
            
            max_latency = adaptive_fidelity.get('max_latency_ms', 0)
            if not isinstance(max_latency, int) or max_latency < 100 or max_latency > 10000:
                self.issues.append(f"Invalid adaptive_fidelity max_latency_ms: {max_latency}")
        
        # Validate caching configuration
        caching = performance.get('caching', {})
        for cache_level in ['l0_size', 'l1_size', 'l2_size']:
            cache_size = caching.get(cache_level, '')
            if cache_size and not self._validate_memory_size(cache_size):
                self.issues.append(f"Invalid caching {cache_level}: {cache_size}")
        
        # Validate resource limits
        resource_mgmt = performance.get('resource_management', {})
        for limit_field in ['cpu_limit', 'memory_limit', 'gpu_memory_limit', 'disk_usage_limit']:
            limit_value = resource_mgmt.get(limit_field, 0)
            if not isinstance(limit_value, int) or limit_value < 50 or limit_value > 95:
                self.warnings.append(f"Resource limit may be suboptimal: {limit_field}={limit_value}")
    
    def validate_network_config(self) -> None:
        """Validate network configuration section."""
        network = self.config.get('network', {})
        
        # Validate ports
        port_fields = ['persona_port', 'admin_port', 'metrics_port']
        used_ports = []
        
        for port_field in port_fields:
            port = network.get(port_field, 0)
            if not isinstance(port, int) or port < 1024 or port > 65535:
                self.issues.append(f"Invalid {port_field}: {port}")
            elif port in used_ports:
                self.issues.append(f"Port conflict: {port} used multiple times")
            else:
                used_ports.append(port)
        
        # Validate SSL configuration
        ssl_enabled = network.get('ssl_enabled', False)
        if self.environment == 'production' and not ssl_enabled:
            self.warnings.append("SSL should be enabled in production environment")
        
        # Validate rate limiting
        rate_limit = network.get('rate_limit_enabled', False)
        if self.environment == 'production' and not rate_limit:
            self.warnings.append("Rate limiting should be enabled in production environment")
        
        requests_per_minute = network.get('requests_per_minute', 0)
        if rate_limit and requests_per_minute < 100:
            self.warnings.append(f"Rate limit may be too restrictive: {requests_per_minute} req/min")
    
    def validate_monitoring_config(self) -> None:
        """Validate monitoring configuration section."""
        monitoring = self.config.get('monitoring', {})
        
        # Check Prometheus configuration
        prometheus = monitoring.get('prometheus', {})
        if prometheus.get('enabled', False):
            port = prometheus.get('port', 0)
            if not isinstance(port, int) or port < 1024 or port > 65535:
                self.issues.append(f"Invalid Prometheus port: {port}")
            
            retention_days = prometheus.get('retention_days', 0)
            if retention_days < 7:
                self.warnings.append(f"Prometheus retention may be too short: {retention_days} days")
        
        # Check Grafana configuration
        grafana = monitoring.get('grafana', {})
        if grafana.get('enabled', False):
            admin_password = grafana.get('admin_password', '')
            if not admin_password or not admin_password.startswith('${'):
                self.issues.append("Grafana admin password should be set via environment variable")
        
        # Check alerting configuration
        alerting = monitoring.get('alerting', {})
        if alerting.get('enabled', False):
            # Validate alert thresholds
            thresholds = {
                'cpu_threshold': (50, 95),
                'memory_threshold': (50, 95),
                'disk_threshold': (50, 95),
                'response_time_threshold': (100, 10000)
            }
            
            for threshold_name, (min_val, max_val) in thresholds.items():
                threshold_value = alerting.get(threshold_name, 0)
                if not isinstance(threshold_value, int) or threshold_value < min_val or threshold_value > max_val:
                    self.warnings.append(f"Alert threshold may be suboptimal: {threshold_name}={threshold_value}")
    
    def validate_covenant_config(self) -> None:
        """Validate Ten-Minute Covenant configuration section."""
        covenant = self.config.get('covenant', {})
        
        if not covenant.get('enabled', False):
            self.warnings.append("Ten-Minute Covenant is disabled - this reduces safety guarantees")
            return
        
        # Validate deliberation timeout
        timeout = covenant.get('deliberation_timeout', 0)
        if timeout < 60:  # Minimum 1 minute
            self.issues.append(f"Covenant deliberation_timeout too short: {timeout} seconds")
        elif timeout > 3600:  # Maximum 1 hour
            self.warnings.append(f"Covenant deliberation_timeout very long: {timeout} seconds")
        
        # Validate taint threshold
        taint_threshold = covenant.get('taint_threshold', 0)
        if not isinstance(taint_threshold, (int, float)) or taint_threshold < 0 or taint_threshold > 1:
            self.issues.append(f"Invalid covenant taint_threshold: {taint_threshold}")
        
        # Check golden image path
        golden_image_path = covenant.get('golden_image_path')
        if golden_image_path and not os.path.exists(os.path.dirname(golden_image_path)):
            self.warnings.append(f"Golden image directory does not exist: {os.path.dirname(golden_image_path)}")
        
        # Validate consensus requirements
        minimum_voters = covenant.get('minimum_voters', 0)
        if minimum_voters < 2:
            self.issues.append(f"Covenant minimum_voters too low: {minimum_voters}")
    
    def validate_evolution_config(self) -> None:
        """Validate evolution and learning configuration section."""
        evolution = self.config.get('evolution', {})
        
        if not evolution.get('enabled', False):
            self.warnings.append("Evolution is disabled - system will not self-improve")
            return
        
        # Validate NAS configuration
        if evolution.get('nas_enabled', False):
            max_trials = evolution.get('nas_max_trials', 0)
            if max_trials < 10:
                self.warnings.append(f"NAS max_trials may be too low: {max_trials}")
            elif max_trials > 1000:
                self.warnings.append(f"NAS max_trials may be too high: {max_trials}")
        
        # Validate learning rate
        learning_rate = evolution.get('learning_rate', 0)
        if not isinstance(learning_rate, (int, float)) or learning_rate <= 0 or learning_rate > 0.1:
            self.warnings.append(f"Learning rate may be suboptimal: {learning_rate}")
        
        # Validate safety constraints
        max_degradation = evolution.get('max_performance_degradation', 0)
        if max_degradation > 0.1:  # 10%
            self.warnings.append(f"Max performance degradation is high: {max_degradation}")
        
        rollback_threshold = evolution.get('rollback_threshold', 0)
        if rollback_threshold > 0.2:  # 20%
            self.warnings.append(f"Rollback threshold is high: {rollback_threshold}")
    
    def validate_backup_config(self) -> None:
        """Validate backup and recovery configuration section."""
        backup = self.config.get('backup', {})
        
        if not backup.get('enabled', False):
            self.warnings.append("Backup is disabled - data loss risk")
            return
        
        # Validate retention
        retention_days = backup.get('retention_days', 0)
        if retention_days < 7:
            self.warnings.append(f"Backup retention may be too short: {retention_days} days")
        elif retention_days > 365:
            self.warnings.append(f"Backup retention may be too long: {retention_days} days")
        
        # Validate schedule format (cron)
        schedule = backup.get('schedule', '')
        if schedule and not self._validate_cron_expression(schedule):
            self.issues.append(f"Invalid backup schedule cron expression: {schedule}")
        
        # Check remote backup configuration
        remote_enabled = backup.get('remote_backup_enabled', False)
        if remote_enabled:
            remote_url = backup.get('remote_backup_url', '')
            if not remote_url or not remote_url.startswith('${'):
                self.issues.append("Remote backup URL should be set via environment variable")
    
    def validate_hardware_config(self) -> None:
        """Validate hardware acceleration configuration section."""
        hardware = self.config.get('hardware', {})
        
        # Check GPU configuration
        gpu_enabled = hardware.get('gpu_enabled', False)
        if gpu_enabled:
            gpu_memory_fraction = hardware.get('gpu_memory_fraction', 0)
            if not isinstance(gpu_memory_fraction, (int, float)) or gpu_memory_fraction <= 0 or gpu_memory_fraction > 1:
                self.issues.append(f"Invalid gpu_memory_fraction: {gpu_memory_fraction}")
        
        # Check conflicting accelerator settings
        accelerators = ['cuda_enabled', 'rocm_enabled', 'openvino_enabled']
        enabled_accelerators = [acc for acc in accelerators if hardware.get(acc, False)]
        
        if len(enabled_accelerators) > 1:
            self.warnings.append(f"Multiple accelerators enabled: {enabled_accelerators}")
    
    def _validate_memory_size(self, memory_str: str) -> bool:
        """Validate memory size string (e.g., '8GB', '2048MB')."""
        if not isinstance(memory_str, str):
            return False
        
        pattern = r'^(\d+(?:\.\d+)?)(GB|MB|KB|B)$'
        match = re.match(pattern, memory_str.upper())
        
        if not match:
            return False
        
        size, unit = match.groups()
        size = float(size)
        
        # Convert to bytes for validation
        multipliers = {'B': 1, 'KB': 1024, 'MB': 1024**2, 'GB': 1024**3}
        bytes_size = size * multipliers[unit]
        
        # Reasonable limits: 1MB to 1TB
        return 1024**2 <= bytes_size <= 1024**4
    
    def _validate_cron_expression(self, cron_expr: str) -> bool:
        """Validate cron expression format."""
        if not isinstance(cron_expr, str):
            return False
        
        parts = cron_expr.split()
        if len(parts) != 5:
            return False
        
        # Basic validation - could be more comprehensive
        for part in parts:
            if not re.match(r'^[\d\*\-\,\/]+$', part):
                return False
        
        return True
    
    def check_port_availability(self) -> None:
        """Check if configured ports are available."""
        network = self.config.get('network', {})
        ports_to_check = [
            network.get('persona_port', 8080),
            network.get('admin_port', 8443),
            network.get('metrics_port', 9090)
        ]
        
        monitoring = self.config.get('monitoring', {})
        if monitoring.get('prometheus', {}).get('enabled', False):
            ports_to_check.append(monitoring['prometheus'].get('port', 9090))
        
        if monitoring.get('grafana', {}).get('enabled', False):
            ports_to_check.append(monitoring['grafana'].get('port', 3000))
        
        for port in set(ports_to_check):  # Remove duplicates
            if self._is_port_in_use(port):
                self.warnings.append(f"Port {port} is already in use")
    
    def _is_port_in_use(self, port: int) -> bool:
        """Check if a port is currently in use."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                result = sock.connect_ex(('localhost', port))
                return result == 0
        except Exception:
            return False
    
    def check_docker_availability(self) -> None:
        """Check if Docker is available and running."""
        try:
            result = subprocess.run(['docker', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                self.issues.append("Docker is not available")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.issues.append("Docker is not installed or not in PATH")
        
        try:
            result = subprocess.run(['docker-compose', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                self.issues.append("Docker Compose is not available")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.issues.append("Docker Compose is not installed or not in PATH")
    
    def validate_all(self) -> Tuple[List[str], List[str]]:
        """Run all validation checks."""
        if not self.load_config():
            return self.issues, self.warnings
        
        # Run all validation methods
        validation_methods = [
            self.validate_system_config,
            self.validate_database_config,
            self.validate_redis_config,
            self.validate_security_config,
            self.validate_ai_components_config,
            self.validate_performance_config,
            self.validate_network_config,
            self.validate_monitoring_config,
            self.validate_covenant_config,
            self.validate_evolution_config,
            self.validate_backup_config,
            self.validate_hardware_config,
        ]
        
        for method in validation_methods:
            try:
                method()
            except Exception as e:
                self.issues.append(f"Validation error in {method.__name__}: {e}")
        
        # Additional checks
        self.check_port_availability()
        self.check_docker_availability()
        
        return self.issues, self.warnings
    
    def generate_report(self) -> str:
        """Generate a validation report."""
        issues, warnings = self.validate_all()
        
        report = []
        report.append("=" * 60)
        report.append("ObsidianOS Configuration Validation Report")
        report.append("=" * 60)
        report.append(f"Configuration File: {self.config_file}")
        report.append(f"Environment: {self.environment}")
        report.append(f"Timestamp: {os.popen('date').read().strip()}")
        report.append("")
        
        if not issues and not warnings:
            report.append("✅ Configuration validation PASSED")
            report.append("No issues or warnings found.")
        else:
            if issues:
                report.append(f"❌ CRITICAL ISSUES ({len(issues)}):")
                report.append("-" * 40)
                for i, issue in enumerate(issues, 1):
                    report.append(f"{i:2d}. {issue}")
                report.append("")
            
            if warnings:
                report.append(f"⚠️  WARNINGS ({len(warnings)}):")
                report.append("-" * 40)
                for i, warning in enumerate(warnings, 1):
                    report.append(f"{i:2d}. {warning}")
                report.append("")
            
            report.append("SUMMARY:")
            report.append(f"  Critical Issues: {len(issues)}")
            report.append(f"  Warnings: {len(warnings)}")
            
            if issues:
                report.append("  Status: ❌ FAILED - Critical issues must be resolved")
            else:
                report.append("  Status: ⚠️  PASSED with warnings")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)

def main():
    parser = argparse.ArgumentParser(description="Validate ObsidianOS configuration")
    parser.add_argument('--config-file', '-c', 
                       default='config/production.yml',
                       help='Configuration file to validate')
    parser.add_argument('--environment', '-e',
                       choices=['production', 'staging', 'development'],
                       default='production',
                       help='Target environment')
    parser.add_argument('--output', '-o',
                       help='Output file for validation report')
    parser.add_argument('--json', action='store_true',
                       help='Output results in JSON format')
    
    args = parser.parse_args()
    
    # Validate configuration
    validator = ConfigValidator(args.config_file, args.environment)
    
    if args.json:
        issues, warnings = validator.validate_all()
        result = {
            'config_file': str(validator.config_file),
            'environment': args.environment,
            'issues': issues,
            'warnings': warnings,
            'status': 'failed' if issues else ('warning' if warnings else 'passed')
        }
        
        output = json.dumps(result, indent=2)
    else:
        output = validator.generate_report()
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            f.write(output)
        print(f"Validation report written to: {args.output}")
    else:
        print(output)
    
    # Exit with appropriate code
    issues, warnings = validator.validate_all()
    sys.exit(1 if issues else 0)

if __name__ == '__main__':
    main()