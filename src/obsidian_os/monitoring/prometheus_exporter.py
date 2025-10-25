"""
Prometheus metrics exporter for ObsidianOS.

Provides comprehensive metrics collection and export in Prometheus format
for integration with monitoring infrastructure.
"""

import asyncio
import time
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from enum import Enum
import threading
from collections import defaultdict

from obsidian_os.utils.system_monitor import SystemMonitor, MetricType
from obsidian_os.utils.logging import get_component_logger


class MetricFormat(Enum):
    """Prometheus metric format types."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class PrometheusMetric:
    """Prometheus metric definition."""
    name: str
    metric_type: MetricFormat
    help_text: str
    labels: Dict[str, str]
    value: float
    timestamp: Optional[float] = None


class PrometheusExporter:
    """
    Prometheus metrics exporter for ObsidianOS.
    
    Converts internal metrics to Prometheus format and provides
    HTTP endpoint for scraping by Prometheus server.
    """
    
    def __init__(self, system_monitor: SystemMonitor, port: int = 9090):
        """Initialize Prometheus exporter."""
        self.system_monitor = system_monitor
        self.port = port
        self.logger = get_component_logger("prometheus_exporter")
        
        # Metric registry
        self.metrics_registry: Dict[str, PrometheusMetric] = {}
        self.registry_lock = threading.RLock()
        
        # HTTP server for metrics endpoint
        self.server = None
        self.server_task: Optional[asyncio.Task] = None
        
        # Metric conversion mappings
        self.metric_type_mapping = {
            MetricType.PERFORMANCE: MetricFormat.GAUGE,
            MetricType.SECURITY: MetricFormat.COUNTER,
            MetricType.RESOURCE: MetricFormat.GAUGE,
            MetricType.HEALTH: MetricFormat.GAUGE,
            MetricType.COMMUNICATION: MetricFormat.COUNTER,
            MetricType.EVOLUTION: MetricFormat.GAUGE
        }
        
        # Custom metric definitions for ObsidianOS
        self.custom_metrics = {
            'obsidian_component_health_score': {
                'type': MetricFormat.GAUGE,
                'help': 'Health score of ObsidianOS components (0.0-1.0)'
            },
            'obsidian_requests_processed_total': {
                'type': MetricFormat.COUNTER,
                'help': 'Total number of requests processed by component'
            },
            'obsidian_response_time_seconds': {
                'type': MetricFormat.HISTOGRAM,
                'help': 'Response time distribution in seconds'
            },
            'obsidian_error_count_total': {
                'type': MetricFormat.COUNTER,
                'help': 'Total number of errors by component'
            },
            'obsidian_energy_consumption_joules': {
                'type': MetricFormat.GAUGE,
                'help': 'Energy consumption in joules'
            },
            'obsidian_taint_level': {
                'type': MetricFormat.GAUGE,
                'help': 'Component taint level (0.0-1.0)'
            },
            'obsidian_consensus_failures_total': {
                'type': MetricFormat.COUNTER,
                'help': 'Total number of consensus failures'
            },
            'obsidian_cache_hit_rate': {
                'type': MetricFormat.GAUGE,
                'help': 'Cache hit rate ratio (0.0-1.0)'
            },
            'obsidian_active_sessions': {
                'type': MetricFormat.GAUGE,
                'help': 'Number of active sessions'
            },
            'obsidian_threat_assessments_total': {
                'type': MetricFormat.COUNTER,
                'help': 'Total number of threat assessments performed'
            },
            'obsidian_high_threats_detected_total': {
                'type': MetricFormat.COUNTER,
                'help': 'Total number of high-severity threats detected'
            }
        }
        
        self.logger.info(f"Prometheus exporter initialized on port {port}")
    
    async def start_server(self) -> None:
        """Start the Prometheus metrics HTTP server."""
        try:
            from aiohttp import web, web_runner
            
            app = web.Application()
            app.router.add_get('/metrics', self._handle_metrics_request)
            app.router.add_get('/health', self._handle_health_request)
            
            runner = web_runner.AppRunner(app)
            await runner.setup()
            
            site = web_runner.TCPSite(runner, '0.0.0.0', self.port)
            await site.start()
            
            self.server = runner
            self.logger.info(f"Prometheus metrics server started on port {self.port}")
            
        except ImportError:
            self.logger.error("aiohttp not available, using simple HTTP server")
            await self._start_simple_server()
        except Exception as e:
            self.logger.error(f"Failed to start Prometheus server: {e}")
            raise
    
    async def stop_server(self) -> None:
        """Stop the Prometheus metrics HTTP server."""
        if self.server:
            await self.server.cleanup()
            self.server = None
            self.logger.info("Prometheus metrics server stopped")
    
    async def _start_simple_server(self) -> None:
        """Start a simple HTTP server for metrics endpoint."""
        import http.server
        import socketserver
        from urllib.parse import urlparse, parse_qs
        
        class MetricsHandler(http.server.BaseHTTPRequestHandler):
            def __init__(self, exporter, *args, **kwargs):
                self.exporter = exporter
                super().__init__(*args, **kwargs)
            
            def do_GET(self):
                if self.path == '/metrics':
                    metrics_text = self.exporter._generate_prometheus_format()
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/plain; charset=utf-8')
                    self.end_headers()
                    self.wfile.write(metrics_text.encode('utf-8'))
                elif self.path == '/health':
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(b'{"status": "healthy"}')
                else:
                    self.send_response(404)
                    self.end_headers()
        
        handler = lambda *args, **kwargs: MetricsHandler(self, *args, **kwargs)
        
        with socketserver.TCPServer(("", self.port), handler) as httpd:
            self.logger.info(f"Simple HTTP server started on port {self.port}")
            httpd.serve_forever()
    
    async def _handle_metrics_request(self, request) -> Any:
        """Handle Prometheus metrics scrape request."""
        try:
            metrics_text = self._generate_prometheus_format()
            
            from aiohttp import web
            return web.Response(
                text=metrics_text,
                content_type='text/plain; charset=utf-8'
            )
        except Exception as e:
            self.logger.error(f"Error handling metrics request: {e}")
            from aiohttp import web
            return web.Response(
                text=f"Error generating metrics: {e}",
                status=500
            )
    
    async def _handle_health_request(self, request) -> Any:
        """Handle health check request."""
        from aiohttp import web
        return web.json_response({"status": "healthy"})
    
    def update_metrics(self) -> None:
        """Update Prometheus metrics from system monitor."""
        try:
            # Get latest metrics from system monitor
            latest_metrics = self.system_monitor.get_latest_metrics()
            
            with self.registry_lock:
                # Clear existing metrics
                self.metrics_registry.clear()
                
                # Convert system metrics to Prometheus format
                for metric_key, value in latest_metrics.items():
                    component_id, metric_name = metric_key.split('.', 1)
                    
                    # Get metric series for additional metadata
                    series = self.system_monitor.get_metric_series(component_id, metric_name)
                    if not series:
                        continue
                    
                    # Map to Prometheus metric name
                    prometheus_name = self._map_metric_name(metric_name, series.metric_type)
                    
                    # Create labels
                    labels = {
                        'component': component_id,
                        'component_type': self._get_component_type(component_id),
                        'metric_type': series.metric_type.value
                    }
                    
                    # Add custom labels based on metric type
                    if series.unit:
                        labels['unit'] = series.unit
                    
                    # Create Prometheus metric
                    prometheus_metric = PrometheusMetric(
                        name=prometheus_name,
                        metric_type=self.metric_type_mapping.get(
                            series.metric_type, MetricFormat.GAUGE
                        ),
                        help_text=series.description or f"{metric_name} for {component_id}",
                        labels=labels,
                        value=value,
                        timestamp=time.time()
                    )
                    
                    # Store in registry
                    registry_key = f"{prometheus_name}_{hash(frozenset(labels.items()))}"
                    self.metrics_registry[registry_key] = prometheus_metric
                
                # Add system-level metrics
                self._add_system_level_metrics()
                
        except Exception as e:
            self.logger.error(f"Error updating Prometheus metrics: {e}")
    
    def _map_metric_name(self, metric_name: str, metric_type: MetricType) -> str:
        """Map internal metric name to Prometheus metric name."""
        # Standard mappings
        name_mappings = {
            'health_score': 'obsidian_component_health_score',
            'requests_processed': 'obsidian_requests_processed_total',
            'average_response_time': 'obsidian_response_time_seconds',
            'error_count': 'obsidian_error_count_total',
            'energy_consumption': 'obsidian_energy_consumption_joules',
            'taint_level': 'obsidian_taint_level',
            'consensus_failures': 'obsidian_consensus_failures_total',
            'cache_hit_rate': 'obsidian_cache_hit_rate',
            'active_sessions': 'obsidian_active_sessions',
            'total_assessments': 'obsidian_threat_assessments_total',
            'high_threats': 'obsidian_high_threats_detected_total'
        }
        
        mapped_name = name_mappings.get(metric_name)
        if mapped_name:
            return mapped_name
        
        # Generate name for unmapped metrics
        prefix = "obsidian_"
        suffix = ""
        
        if metric_type in [MetricType.SECURITY, MetricType.COMMUNICATION]:
            suffix = "_total"
        elif metric_name.endswith('_time') or metric_name.endswith('_duration'):
            suffix = "_seconds"
        elif metric_name.endswith('_count') or metric_name.endswith('_number'):
            suffix = "_total"
        elif metric_name.endswith('_rate') or metric_name.endswith('_ratio'):
            pass  # No suffix needed
        
        return f"{prefix}{metric_name.lower()}{suffix}"
    
    def _get_component_type(self, component_id: str) -> str:
        """Get component type from component ID."""
        if 'alpha' in component_id.lower():
            return 'super_ai_alpha'
        elif 'omega' in component_id.lower():
            return 'super_ai_omega'
        elif 'bridger' in component_id.lower():
            return 'bridger'
        elif 'persona' in component_id.lower():
            return 'persona'
        elif 'relay' in component_id.lower():
            return 'relay'
        elif any(comp in component_id.lower() for comp in ['sentinel', 'interpreter', 'architect']):
            return 'alpha_component'
        elif any(comp in component_id.lower() for comp in ['warden', 'chronicler', 'umbra']):
            return 'omega_component'
        else:
            return 'unknown'
    
    def _add_system_level_metrics(self) -> None:
        """Add system-level metrics to registry."""
        try:
            # Get system overview
            overview = self.system_monitor._get_system_overview()
            
            system_metrics = [
                ('obsidian_system_components_total', overview['total_components'], 'Total number of system components'),
                ('obsidian_system_healthy_components', overview['healthy_components'], 'Number of healthy components'),
                ('obsidian_system_degraded_components', overview['degraded_components'], 'Number of degraded components'),
                ('obsidian_system_failed_components', overview['failed_components'], 'Number of failed components'),
                ('obsidian_system_active_alerts', overview['active_alerts'], 'Number of active alerts'),
                ('obsidian_system_metrics_total', overview['total_metrics'], 'Total number of metrics collected')
            ]
            
            for name, value, help_text in system_metrics:
                metric = PrometheusMetric(
                    name=name,
                    metric_type=MetricFormat.GAUGE,
                    help_text=help_text,
                    labels={'system': 'obsidian_os'},
                    value=float(value),
                    timestamp=time.time()
                )
                
                registry_key = f"{name}_system"
                self.metrics_registry[registry_key] = metric
                
        except Exception as e:
            self.logger.error(f"Error adding system-level metrics: {e}")
    
    def _generate_prometheus_format(self) -> str:
        """Generate metrics in Prometheus exposition format."""
        lines = []
        
        # Group metrics by name for proper formatting
        metrics_by_name = defaultdict(list)
        
        with self.registry_lock:
            for metric in self.metrics_registry.values():
                metrics_by_name[metric.name].append(metric)
        
        # Generate output for each metric group
        for metric_name, metric_list in metrics_by_name.items():
            if not metric_list:
                continue
            
            # Add HELP and TYPE comments
            first_metric = metric_list[0]
            lines.append(f"# HELP {metric_name} {first_metric.help_text}")
            lines.append(f"# TYPE {metric_name} {first_metric.metric_type.value}")
            
            # Add metric samples
            for metric in metric_list:
                labels_str = ""
                if metric.labels:
                    label_pairs = [f'{k}="{v}"' for k, v in metric.labels.items()]
                    labels_str = "{" + ",".join(label_pairs) + "}"
                
                timestamp_str = ""
                if metric.timestamp:
                    timestamp_str = f" {int(metric.timestamp * 1000)}"
                
                lines.append(f"{metric_name}{labels_str} {metric.value}{timestamp_str}")
            
            lines.append("")  # Empty line between metric families
        
        return "\n".join(lines)
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of exported metrics."""
        with self.registry_lock:
            summary = {
                'total_metrics': len(self.metrics_registry),
                'metrics_by_type': defaultdict(int),
                'last_update': time.time(),
                'server_status': 'running' if self.server else 'stopped'
            }
            
            for metric in self.metrics_registry.values():
                summary['metrics_by_type'][metric.metric_type.value] += 1
            
            return dict(summary)


# Global Prometheus exporter instance
_prometheus_exporter: Optional[PrometheusExporter] = None


def get_prometheus_exporter(system_monitor: Optional[SystemMonitor] = None) -> PrometheusExporter:
    """Get the global Prometheus exporter instance."""
    global _prometheus_exporter
    if _prometheus_exporter is None:
        if system_monitor is None:
            from obsidian_os.utils.system_monitor import get_system_monitor
            system_monitor = get_system_monitor()
        _prometheus_exporter = PrometheusExporter(system_monitor)
    return _prometheus_exporter