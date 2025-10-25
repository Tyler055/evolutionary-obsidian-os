"""
Grafana dashboard integration for ObsidianOS.

Provides automated dashboard creation, management, and real-time
data source configuration for comprehensive system visualization.
"""

import asyncio
import json
import time
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import aiohttp

from obsidian_os.utils.logging import get_component_logger


class PanelType(Enum):
    """Grafana panel types."""
    GRAPH = "graph"
    STAT = "stat"
    GAUGE = "gauge"
    TABLE = "table"
    HEATMAP = "heatmap"
    ALERT_LIST = "alertlist"
    TEXT = "text"


class DataSourceType(Enum):
    """Grafana data source types."""
    PROMETHEUS = "prometheus"
    INFLUXDB = "influxdb"
    ELASTICSEARCH = "elasticsearch"


@dataclass
class GrafanaPanel:
    """Grafana dashboard panel configuration."""
    id: int
    title: str
    panel_type: PanelType
    targets: List[Dict[str, Any]]
    grid_pos: Dict[str, int]
    options: Dict[str, Any] = field(default_factory=dict)
    field_config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GrafanaDashboard:
    """Grafana dashboard configuration."""
    uid: str
    title: str
    tags: List[str]
    panels: List[GrafanaPanel]
    time_range: Dict[str, str] = field(default_factory=lambda: {"from": "now-1h", "to": "now"})
    refresh: str = "5s"
    editable: bool = True


class GrafanaDashboardManager:
    """
    Grafana dashboard manager for ObsidianOS.
    
    Provides automated dashboard creation, updates, and management
    for comprehensive system monitoring and visualization.
    """
    
    def __init__(self, 
                 grafana_url: str = "http://localhost:3000",
                 api_key: Optional[str] = None,
                 username: str = "admin",
                 password: str = "admin"):
        """Initialize Grafana dashboard manager."""
        self.grafana_url = grafana_url.rstrip('/')
        self.api_key = api_key
        self.username = username
        self.password = password
        self.logger = get_component_logger("grafana_manager")
        
        # HTTP session for API calls
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Dashboard templates
        self.dashboard_templates = {
            'system_overview': self._create_system_overview_dashboard,
            'component_health': self._create_component_health_dashboard,
            'security_monitoring': self._create_security_monitoring_dashboard,
            'performance_analysis': self._create_performance_analysis_dashboard,
            'resource_utilization': self._create_resource_utilization_dashboard
        }
        
        self.logger.info(f"Grafana dashboard manager initialized for {grafana_url}")
    
    async def initialize(self) -> None:
        """Initialize Grafana connection and setup."""
        try:
            # Create HTTP session
            connector = aiohttp.TCPConnector(limit=10)
            timeout = aiohttp.ClientTimeout(total=30)
            
            headers = {}
            auth = None
            
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            else:
                auth = aiohttp.BasicAuth(self.username, self.password)
            
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers=headers,
                auth=auth
            )
            
            # Test connection
            await self._test_connection()
            
            # Setup data sources
            await self._setup_data_sources()
            
            self.logger.info("Grafana dashboard manager initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Grafana manager: {e}")
            raise
    
    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def _test_connection(self) -> None:
        """Test connection to Grafana API."""
        try:
            async with self.session.get(f"{self.grafana_url}/api/health") as response:
                if response.status == 200:
                    health_data = await response.json()
                    self.logger.info(f"Grafana connection successful: {health_data}")
                else:
                    raise Exception(f"Grafana health check failed: {response.status}")
        except Exception as e:
            self.logger.error(f"Grafana connection test failed: {e}")
            raise
    
    async def _setup_data_sources(self) -> None:
        """Setup required data sources in Grafana."""
        try:
            # Prometheus data source
            prometheus_config = {
                "name": "ObsidianOS-Prometheus",
                "type": "prometheus",
                "url": "http://localhost:9090",
                "access": "proxy",
                "isDefault": True,
                "jsonData": {
                    "httpMethod": "POST",
                    "queryTimeout": "60s",
                    "timeInterval": "5s"
                }
            }
            
            await self._create_or_update_data_source(prometheus_config)
            
            self.logger.info("Data sources setup completed")
            
        except Exception as e:
            self.logger.error(f"Failed to setup data sources: {e}")
    
    async def _create_or_update_data_source(self, config: Dict[str, Any]) -> None:
        """Create or update a data source."""
        try:
            # Check if data source exists
            async with self.session.get(f"{self.grafana_url}/api/datasources/name/{config['name']}") as response:
                if response.status == 200:
                    # Update existing data source
                    existing = await response.json()
                    config['id'] = existing['id']
                    
                    async with self.session.put(
                        f"{self.grafana_url}/api/datasources/{existing['id']}", 
                        json=config
                    ) as update_response:
                        if update_response.status == 200:
                            self.logger.info(f"Updated data source: {config['name']}")
                        else:
                            error_text = await update_response.text()
                            self.logger.error(f"Failed to update data source: {error_text}")
                else:
                    # Create new data source
                    async with self.session.post(
                        f"{self.grafana_url}/api/datasources", 
                        json=config
                    ) as create_response:
                        if create_response.status == 200:
                            self.logger.info(f"Created data source: {config['name']}")
                        else:
                            error_text = await create_response.text()
                            self.logger.error(f"Failed to create data source: {error_text}")
                            
        except Exception as e:
            self.logger.error(f"Error managing data source {config['name']}: {e}")
    
    async def create_dashboard(self, dashboard_type: str, **kwargs) -> Optional[str]:
        """Create a dashboard of specified type."""
        try:
            if dashboard_type not in self.dashboard_templates:
                raise ValueError(f"Unknown dashboard type: {dashboard_type}")
            
            # Generate dashboard configuration
            dashboard_func = self.dashboard_templates[dashboard_type]
            dashboard = dashboard_func(**kwargs)
            
            # Create dashboard in Grafana
            dashboard_json = {
                "dashboard": self._dashboard_to_dict(dashboard),
                "overwrite": True,
                "message": f"Created {dashboard_type} dashboard for ObsidianOS"
            }
            
            async with self.session.post(
                f"{self.grafana_url}/api/dashboards/db",
                json=dashboard_json
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    dashboard_url = f"{self.grafana_url}/d/{result['uid']}"
                    self.logger.info(f"Created dashboard: {dashboard_url}")
                    return dashboard_url
                else:
                    error_text = await response.text()
                    self.logger.error(f"Failed to create dashboard: {error_text}")
                    return None
                    
        except Exception as e:
            self.logger.error(f"Error creating dashboard {dashboard_type}: {e}")
            return None
    
    async def update_dashboard(self, dashboard_uid: str, dashboard: GrafanaDashboard) -> bool:
        """Update an existing dashboard."""
        try:
            dashboard_json = {
                "dashboard": self._dashboard_to_dict(dashboard),
                "overwrite": True,
                "message": f"Updated dashboard {dashboard_uid}"
            }
            
            async with self.session.post(
                f"{self.grafana_url}/api/dashboards/db",
                json=dashboard_json
            ) as response:
                if response.status == 200:
                    self.logger.info(f"Updated dashboard: {dashboard_uid}")
                    return True
                else:
                    error_text = await response.text()
                    self.logger.error(f"Failed to update dashboard: {error_text}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Error updating dashboard {dashboard_uid}: {e}")
            return False
    
    async def delete_dashboard(self, dashboard_uid: str) -> bool:
        """Delete a dashboard."""
        try:
            async with self.session.delete(
                f"{self.grafana_url}/api/dashboards/uid/{dashboard_uid}"
            ) as response:
                if response.status == 200:
                    self.logger.info(f"Deleted dashboard: {dashboard_uid}")
                    return True
                else:
                    error_text = await response.text()
                    self.logger.error(f"Failed to delete dashboard: {error_text}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Error deleting dashboard {dashboard_uid}: {e}")
            return False
    
    async def list_dashboards(self) -> List[Dict[str, Any]]:
        """List all dashboards."""
        try:
            async with self.session.get(f"{self.grafana_url}/api/search?type=dash-db") as response:
                if response.status == 200:
                    dashboards = await response.json()
                    return dashboards
                else:
                    self.logger.error(f"Failed to list dashboards: {response.status}")
                    return []
                    
        except Exception as e:
            self.logger.error(f"Error listing dashboards: {e}")
            return []
    
    def _dashboard_to_dict(self, dashboard: GrafanaDashboard) -> Dict[str, Any]:
        """Convert dashboard object to Grafana JSON format."""
        return {
            "uid": dashboard.uid,
            "title": dashboard.title,
            "tags": dashboard.tags,
            "timezone": "browser",
            "panels": [self._panel_to_dict(panel) for panel in dashboard.panels],
            "time": dashboard.time_range,
            "refresh": dashboard.refresh,
            "schemaVersion": 30,
            "version": 1,
            "editable": dashboard.editable
        }
    
    def _panel_to_dict(self, panel: GrafanaPanel) -> Dict[str, Any]:
        """Convert panel object to Grafana JSON format."""
        return {
            "id": panel.id,
            "title": panel.title,
            "type": panel.panel_type.value,
            "targets": panel.targets,
            "gridPos": panel.grid_pos,
            "options": panel.options,
            "fieldConfig": panel.field_config
        }
    
    def _create_system_overview_dashboard(self, **kwargs) -> GrafanaDashboard:
        """Create system overview dashboard."""
        panels = [
            # System health gauge
            GrafanaPanel(
                id=1,
                title="System Health Score",
                panel_type=PanelType.GAUGE,
                targets=[{
                    "expr": "avg(obsidian_component_health_score)",
                    "legendFormat": "Health Score"
                }],
                grid_pos={"h": 8, "w": 6, "x": 0, "y": 0},
                options={
                    "reduceOptions": {"values": False, "calcs": ["lastNotNull"]},
                    "orientation": "auto",
                    "textMode": "auto",
                    "colorMode": "value"
                },
                field_config={
                    "defaults": {
                        "min": 0,
                        "max": 1,
                        "thresholds": {
                            "steps": [
                                {"color": "red", "value": 0},
                                {"color": "yellow", "value": 0.5},
                                {"color": "green", "value": 0.8}
                            ]
                        }
                    }
                }
            ),
            
            # Active components
            GrafanaPanel(
                id=2,
                title="Active Components",
                panel_type=PanelType.STAT,
                targets=[{
                    "expr": "obsidian_system_components_total",
                    "legendFormat": "Total"
                }, {
                    "expr": "obsidian_system_healthy_components",
                    "legendFormat": "Healthy"
                }],
                grid_pos={"h": 8, "w": 6, "x": 6, "y": 0}
            ),
            
            # Request rate
            GrafanaPanel(
                id=3,
                title="Request Rate",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "rate(obsidian_requests_processed_total[5m])",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 12, "x": 12, "y": 0}
            ),
            
            # Response time
            GrafanaPanel(
                id=4,
                title="Response Time",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "obsidian_response_time_seconds",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 12, "x": 0, "y": 8}
            ),
            
            # Error rate
            GrafanaPanel(
                id=5,
                title="Error Rate",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "rate(obsidian_error_count_total[5m])",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 12, "x": 12, "y": 8}
            )
        ]
        
        return GrafanaDashboard(
            uid="obsidian-system-overview",
            title="ObsidianOS - System Overview",
            tags=["obsidian", "overview", "system"],
            panels=panels
        )
    
    def _create_component_health_dashboard(self, **kwargs) -> GrafanaDashboard:
        """Create component health monitoring dashboard."""
        panels = [
            # Component health heatmap
            GrafanaPanel(
                id=1,
                title="Component Health Heatmap",
                panel_type=PanelType.HEATMAP,
                targets=[{
                    "expr": "obsidian_component_health_score",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 24, "x": 0, "y": 0}
            ),
            
            # Taint levels
            GrafanaPanel(
                id=2,
                title="Component Taint Levels",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "obsidian_taint_level",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 12, "x": 0, "y": 8}
            ),
            
            # Component status table
            GrafanaPanel(
                id=3,
                title="Component Status",
                panel_type=PanelType.TABLE,
                targets=[{
                    "expr": "obsidian_component_health_score",
                    "legendFormat": "{{component}}",
                    "format": "table"
                }],
                grid_pos={"h": 8, "w": 12, "x": 12, "y": 8}
            )
        ]
        
        return GrafanaDashboard(
            uid="obsidian-component-health",
            title="ObsidianOS - Component Health",
            tags=["obsidian", "health", "components"],
            panels=panels
        )
    
    def _create_security_monitoring_dashboard(self, **kwargs) -> GrafanaDashboard:
        """Create security monitoring dashboard."""
        panels = [
            # Threat assessments
            GrafanaPanel(
                id=1,
                title="Threat Assessments",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "rate(obsidian_threat_assessments_total[5m])",
                    "legendFormat": "Assessments/sec"
                }],
                grid_pos={"h": 8, "w": 12, "x": 0, "y": 0}
            ),
            
            # High threats detected
            GrafanaPanel(
                id=2,
                title="High Threats Detected",
                panel_type=PanelType.STAT,
                targets=[{
                    "expr": "obsidian_high_threats_detected_total",
                    "legendFormat": "High Threats"
                }],
                grid_pos={"h": 8, "w": 12, "x": 12, "y": 0}
            ),
            
            # Consensus failures
            GrafanaPanel(
                id=3,
                title="Consensus Failures",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "obsidian_consensus_failures_total",
                    "legendFormat": "Failures"
                }],
                grid_pos={"h": 8, "w": 24, "x": 0, "y": 8}
            )
        ]
        
        return GrafanaDashboard(
            uid="obsidian-security-monitoring",
            title="ObsidianOS - Security Monitoring",
            tags=["obsidian", "security", "threats"],
            panels=panels
        )
    
    def _create_performance_analysis_dashboard(self, **kwargs) -> GrafanaDashboard:
        """Create performance analysis dashboard."""
        panels = [
            # Energy consumption
            GrafanaPanel(
                id=1,
                title="Energy Consumption",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "obsidian_energy_consumption_joules",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 12, "x": 0, "y": 0}
            ),
            
            # Cache hit rates
            GrafanaPanel(
                id=2,
                title="Cache Hit Rates",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "obsidian_cache_hit_rate",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 12, "x": 12, "y": 0}
            ),
            
            # Active sessions
            GrafanaPanel(
                id=3,
                title="Active Sessions",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "obsidian_active_sessions",
                    "legendFormat": "{{component}}"
                }],
                grid_pos={"h": 8, "w": 24, "x": 0, "y": 8}
            )
        ]
        
        return GrafanaDashboard(
            uid="obsidian-performance-analysis",
            title="ObsidianOS - Performance Analysis",
            tags=["obsidian", "performance", "analysis"],
            panels=panels
        )
    
    def _create_resource_utilization_dashboard(self, **kwargs) -> GrafanaDashboard:
        """Create resource utilization dashboard."""
        panels = [
            # CPU usage
            GrafanaPanel(
                id=1,
                title="CPU Usage",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "cpu_usage_percent",
                    "legendFormat": "CPU %"
                }],
                grid_pos={"h": 8, "w": 8, "x": 0, "y": 0}
            ),
            
            # Memory usage
            GrafanaPanel(
                id=2,
                title="Memory Usage",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "memory_usage_percent",
                    "legendFormat": "Memory %"
                }],
                grid_pos={"h": 8, "w": 8, "x": 8, "y": 0}
            ),
            
            # Network I/O
            GrafanaPanel(
                id=3,
                title="Network I/O",
                panel_type=PanelType.GRAPH,
                targets=[{
                    "expr": "rate(network_bytes_total[5m])",
                    "legendFormat": "{{direction}}"
                }],
                grid_pos={"h": 8, "w": 8, "x": 16, "y": 0}
            )
        ]
        
        return GrafanaDashboard(
            uid="obsidian-resource-utilization",
            title="ObsidianOS - Resource Utilization",
            tags=["obsidian", "resources", "utilization"],
            panels=panels
        )
    
    async def setup_default_dashboards(self) -> List[str]:
        """Setup all default dashboards."""
        dashboard_urls = []
        
        for dashboard_type in self.dashboard_templates.keys():
            try:
                url = await self.create_dashboard(dashboard_type)
                if url:
                    dashboard_urls.append(url)
            except Exception as e:
                self.logger.error(f"Failed to create {dashboard_type} dashboard: {e}")
        
        self.logger.info(f"Created {len(dashboard_urls)} dashboards")
        return dashboard_urls


# Global Grafana dashboard manager instance
_grafana_manager: Optional[GrafanaDashboardManager] = None


def get_grafana_manager(**kwargs) -> GrafanaDashboardManager:
    """Get the global Grafana dashboard manager instance."""
    global _grafana_manager
    if _grafana_manager is None:
        _grafana_manager = GrafanaDashboardManager(**kwargs)
    return _grafana_manager