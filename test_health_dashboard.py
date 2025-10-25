#!/usr/bin/env python3
"""
Simple test script for the ObsidianOS Health Dashboard.

This script demonstrates the basic functionality of the health dashboard
system without requiring external dependencies.
"""

import asyncio
import time
from src.obsidian_os.interfaces.dashboard_integration import (
    DashboardIntegrationConfig, 
    DashboardIntegration
)
from src.obsidian_os.interfaces.health_dashboard import DashboardConfig, DashboardTheme
from src.obsidian_os.utils.system_monitor import SystemMonitor, MetricType
from src.obsidian_os.components.base_component import BaseAIComponent, ComponentType, ComponentState


class TestComponent(BaseAIComponent):
    """Simple test component for demonstration."""
    
    def __init__(self, component_id: str):
        state = ComponentState(
            component_id=component_id,
            component_type=ComponentType.SUPER_AI_ALPHA,
            is_active=True,
            health_score=0.85,
            last_heartbeat=time.time()
        )
        super().__init__(state)
        self.request_count = 0
        self.error_count = 0
    
    async def _initialize(self):
        """Initialize the component."""
        pass
    
    async def _cleanup(self):
        """Cleanup the component."""
        pass
    
    async def _perform_health_check(self):
        """Perform health check."""
        return {
            'health_score': self.state.health_score,
            'status': 'healthy' if self.state.health_score > 0.7 else 'degraded'
        }
    
    async def process_request(self, request_data):
        """Process a request."""
        self.request_count += 1
        return {'status': 'success', 'data': 'processed'}
    
    def get_health_status(self):
        return {
            'health_score': self.state.health_score,
            'is_active': self.state.is_active,
            'last_heartbeat': self.state.last_heartbeat,
            'performance': {
                'requests_processed': self.request_count,
                'average_response_time': 0.5,
                'error_count': self.error_count,
                'energy_consumption': self.request_count * 0.1
            }
        }


async def test_health_dashboard():
    """Test the health dashboard functionality."""
    print("🔮 Testing ObsidianOS Health Dashboard")
    print("=" * 50)
    
    # Create configuration
    config = DashboardIntegrationConfig(
        dashboard_port=8081,
        dashboard_host='localhost',
        enable_prometheus=False,  # Disable to avoid dependencies
        enable_grafana=False,
        enable_intelligent_alerting=False,
        dashboard_config=DashboardConfig(
            theme=DashboardTheme.DARK,
            refresh_interval=5.0,
            enable_auto_refresh=True
        )
    )
    
    # Initialize dashboard integration
    integration = DashboardIntegration(config)
    
    try:
        print("Starting dashboard integration...")
        await integration.start()
        
        # Create test components
        test_components = [
            TestComponent("test_alpha"),
            TestComponent("test_omega"),
            TestComponent("test_bridger")
        ]
        
        # Register components
        for component in test_components:
            await integration.register_component(component.state.component_id, component)
        
        print(f"✓ Registered {len(test_components)} test components")
        
        # Add some test metrics
        system_monitor = integration.system_monitor
        for i in range(10):
            for component in test_components:
                # Simulate some activity
                component.request_count += 1
                if i % 7 == 0:  # Occasional error
                    component.error_count += 1
                
                # Add metrics
                system_monitor.add_metric(
                    component.state.component_id,
                    "requests_processed",
                    component.request_count,
                    MetricType.PERFORMANCE
                )
                system_monitor.add_metric(
                    component.state.component_id,
                    "health_score",
                    component.state.health_score,
                    MetricType.HEALTH
                )
        
        print("✓ Added test metrics")
        
        # Get integration status
        status = integration.get_integration_status()
        print(f"✓ Integration running: {status['is_running']}")
        print(f"✓ Components active: {status['components']}")
        
        # Get dashboard URLs
        urls = integration.get_dashboard_urls()
        print("\n📊 Dashboard URLs:")
        for name, url in urls.items():
            if url:
                print(f"  {name}: {url}")
        
        # Get health metrics
        if integration.health_dashboard:
            health_metrics = integration.health_dashboard.get_health_metrics()
            print(f"\n🏥 System Health:")
            print(f"  Overall Score: {health_metrics.overall_health_score:.2f}")
            print(f"  Components: {health_metrics.component_count}")
            print(f"  Healthy: {health_metrics.healthy_components}")
            print(f"  Active Alerts: {health_metrics.active_alerts}")
        
        # Get dashboard data
        if integration.health_dashboard:
            dashboard_data = integration.health_dashboard.get_dashboard_data()
            print(f"\n📈 Dashboard Data:")
            print(f"  Timestamp: {dashboard_data.get('timestamp', 'N/A')}")
            print(f"  Metrics Count: {len(dashboard_data.get('metrics', {}).get('latest', {}))}")
            print(f"  Components: {len(dashboard_data.get('components', {}))}")
        
        print(f"\n🌐 Dashboard is running at: {urls['main_dashboard']}")
        print("Open this URL in your browser to see the health dashboard!")
        print("\nPress Ctrl+C to stop the test...")
        
        # Keep running for demonstration
        try:
            while True:
                await asyncio.sleep(5)
                
                # Update some metrics to show real-time changes
                for component in test_components:
                    component.request_count += 1
                    system_monitor.add_metric(
                        component.state.component_id,
                        "requests_processed",
                        component.request_count,
                        MetricType.PERFORMANCE
                    )
                
                print(f"📊 Updated metrics at {time.strftime('%H:%M:%S')}")
        
        except KeyboardInterrupt:
            print("\n⏹️  Test interrupted by user")
    
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print("Stopping dashboard integration...")
        await integration.stop()
        print("✓ Dashboard integration stopped")


if __name__ == "__main__":
    print("Starting ObsidianOS Health Dashboard Test")
    print("This test demonstrates the core health dashboard functionality")
    print("without requiring external dependencies like Prometheus or Grafana.\n")
    
    try:
        asyncio.run(test_health_dashboard())
    except KeyboardInterrupt:
        print("\nTest stopped by user")
    except Exception as e:
        print(f"Test error: {e}")
    
    print("\n✅ Health Dashboard test completed!")