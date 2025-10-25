"""
Integration tests for ObsidianOS system integration.

Tests the complete system integration including startup, monitoring,
and basic functionality.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch

from obsidian_os.core.system_integration import ObsidianOSIntegration, SystemState
from obsidian_os.utils.system_monitor import SystemMonitor, MetricType
from obsidian_os.interfaces.web_dashboard import WebDashboard


class TestSystemIntegration:
    """Test system integration functionality."""
    
    @pytest.fixture
    def integration_system(self):
        """Create integration system for testing."""
        return ObsidianOSIntegration()
    
    def test_system_initialization(self, integration_system):
        """Test system initialization."""
        assert integration_system.system_state == SystemState.UNINITIALIZED
        assert integration_system.startup_time is None
        assert len(integration_system.components) == 0
        assert integration_system.system_monitor is not None
        assert integration_system.web_dashboard is not None
    
    def test_component_registration(self, integration_system):
        """Test component registration functionality."""
        # Create mock component
        mock_component = Mock()
        mock_component.state.component_type.value = "test_component"
        
        # Register component
        integration_system._register_component(
            "test_component", 
            mock_component, 
            priority=1,
            is_critical=True
        )
        
        # Verify registration
        assert "test_component" in integration_system.components
        assert integration_system.components["test_component"].component == mock_component
        assert integration_system.components["test_component"].is_critical is True
        assert "test_component" in integration_system.component_startup_order
    
    @pytest.mark.asyncio
    async def test_health_check_functionality(self, integration_system):
        """Test health check functionality."""
        # Create mock component with health status
        mock_component = Mock()
        mock_component.get_health_status.return_value = {
            'health_score': 0.85,
            'status': 'running',
            'performance': {
                'requests_processed': 100,
                'average_response_time': 0.5,
                'error_count': 2,
                'energy_consumption': 10.5
            }
        }
        mock_component.state.component_type.value = "test_component"
        
        # Register component
        integration_system._register_component("test_component", mock_component, 1)
        
        # Perform health check
        health_results = await integration_system._perform_comprehensive_health_check()
        
        # Verify results
        assert "test_component" in health_results
        assert health_results["test_component"] == 0.85
    
    def test_system_diagnostics(self, integration_system):
        """Test system diagnostics functionality."""
        # Create mock component
        mock_component = Mock()
        mock_component.get_health_status.return_value = {
            'health_score': 0.9,
            'status': 'running'
        }
        mock_component.state.component_type.value = "test_component"
        
        # Register component
        integration_system._register_component("test_component", mock_component, 1)
        
        # Set system state
        integration_system.system_state = SystemState.RUNNING
        integration_system.startup_time = time.time() - 100  # 100 seconds ago
        
        # Get diagnostics
        diagnostics = integration_system.get_system_diagnostics()
        
        # Verify diagnostics
        assert diagnostics['system_state'] == 'running'
        assert diagnostics['component_count'] == 1
        assert diagnostics['uptime'] > 90  # Should be around 100 seconds
        assert 'test_component' in diagnostics['components']
        assert diagnostics['components']['test_component']['health_score'] == 0.9


class TestSystemMonitor:
    """Test system monitoring functionality."""
    
    @pytest.fixture
    def system_monitor(self):
        """Create system monitor for testing."""
        return SystemMonitor()
    
    def test_monitor_initialization(self, system_monitor):
        """Test monitor initialization."""
        assert len(system_monitor.metrics) == 0
        assert len(system_monitor.alerts) == 0
        assert len(system_monitor.alert_rules) == 0
        assert len(system_monitor.monitored_components) == 0
    
    def test_metric_collection(self, system_monitor):
        """Test metric collection functionality."""
        # Add metrics
        system_monitor.add_metric(
            "test_component", 
            "health_score", 
            0.85,
            MetricType.HEALTH,
            unit="score",
            description="Component health"
        )
        
        system_monitor.add_metric(
            "test_component",
            "response_time",
            0.5,
            MetricType.PERFORMANCE,
            unit="seconds"
        )
        
        # Verify metrics
        assert len(system_monitor.metrics) == 2
        
        health_series = system_monitor.get_metric_series("test_component", "health_score")
        assert health_series is not None
        assert health_series.get_latest_value() == 0.85
        
        latest_metrics = system_monitor.get_latest_metrics("test_component")
        assert "test_component.health_score" in latest_metrics
        assert "test_component.response_time" in latest_metrics
    
    def test_dashboard_data_generation(self, system_monitor):
        """Test dashboard data generation."""
        # Add some metrics
        system_monitor.add_metric("comp1", "health", 0.9, MetricType.HEALTH)
        system_monitor.add_metric("comp2", "health", 0.7, MetricType.HEALTH)
        
        # Get dashboard data
        dashboard_data = system_monitor.get_dashboard_data()
        
        # Verify structure
        assert 'timestamp' in dashboard_data
        assert 'widgets' in dashboard_data
        assert 'system_overview' in dashboard_data
        assert 'alerts' in dashboard_data
        
        # Verify system overview
        overview = dashboard_data['system_overview']
        assert overview['total_metrics'] == 2


class TestWebDashboard:
    """Test web dashboard functionality."""
    
    @pytest.fixture
    def web_dashboard(self):
        """Create web dashboard for testing."""
        return WebDashboard(host='localhost', port=8081)  # Use different port for testing
    
    def test_dashboard_initialization(self, web_dashboard):
        """Test dashboard initialization."""
        assert web_dashboard.host == 'localhost'
        assert web_dashboard.port == 8081
        assert web_dashboard.server is None
        assert web_dashboard.server_thread is None
    
    def test_dashboard_url_generation(self, web_dashboard):
        """Test dashboard URL generation."""
        url = web_dashboard.get_dashboard_url()
        assert url == "http://localhost:8081"
    
    @patch('obsidian_os.interfaces.web_dashboard.HTTPServer')
    @patch('threading.Thread')
    def test_dashboard_start_stop(self, mock_thread, mock_server, web_dashboard):
        """Test dashboard start and stop functionality."""
        # Mock server and thread
        mock_server_instance = Mock()
        mock_server.return_value = mock_server_instance
        
        mock_thread_instance = Mock()
        mock_thread.return_value = mock_thread_instance
        
        # Test start
        result = web_dashboard.start()
        assert result is True
        
        # Verify server was created and started
        mock_server.assert_called_once()
        mock_thread.assert_called_once()
        mock_thread_instance.start.assert_called_once()
        
        # Test stop
        web_dashboard.stop()
        mock_server_instance.shutdown.assert_called_once()
        mock_server_instance.server_close.assert_called_once()


class TestIntegrationFlow:
    """Test complete integration flow."""
    
    @pytest.mark.asyncio
    async def test_monitoring_integration(self):
        """Test integration between system and monitoring."""
        # Create system integration
        system = ObsidianOSIntegration()
        
        # Create mock component
        mock_component = Mock()
        mock_component.get_health_status.return_value = {
            'health_score': 0.8,
            'status': 'running',
            'performance': {
                'requests_processed': 50,
                'average_response_time': 0.3,
                'error_count': 1,
                'energy_consumption': 5.2
            }
        }
        mock_component.state.component_type.value = "mock_component"
        
        # Register component
        system._register_component("mock_component", mock_component, 1)
        
        # Register with monitor
        system.system_monitor.register_component("mock_component", mock_component)
        
        # Simulate metric collection
        await system.system_monitor._collect_component_metrics()
        
        # Verify metrics were collected
        latest_metrics = system.system_monitor.get_latest_metrics("mock_component")
        assert "mock_component.health_score" in latest_metrics
        assert latest_metrics["mock_component.health_score"] == 0.8
        
        # Get dashboard data
        dashboard_data = system.get_monitoring_dashboard()
        assert 'system_overview' in dashboard_data
        assert dashboard_data['system_overview']['total_metrics'] > 0
    
    def test_alert_system_integration(self):
        """Test alert system integration."""
        system = ObsidianOSIntegration()
        
        # Setup default alert rules (normally done during monitoring start)
        system.system_monitor._setup_default_alert_rules()
        
        # Add metric that should trigger alert
        system.system_monitor.add_metric(
            "test_component",
            "health_score", 
            0.2,  # Low health score
            MetricType.HEALTH
        )
        
        # Process alert rules (this would normally be done in the alert loop)
        # For testing, we'll manually check the rule conditions
        health_series = system.system_monitor.get_metric_series("test_component", "health_score")
        assert health_series is not None
        assert health_series.get_latest_value() == 0.2
        
        # Verify alert system is ready
        assert len(system.system_monitor.alert_rules) > 0  # Default rules should be loaded
        
        # Get active alerts (should be empty initially)
        alerts = system.get_active_alerts()
        assert isinstance(alerts, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])