"""
Health Dashboard Demonstration for ObsidianOS.

Demonstrates the comprehensive health dashboard system with real-time monitoring,
alerting, historical analysis, and administrative capabilities.
"""

import asyncio
import time
import random
from typing import Dict, Any

from obsidian_os.interfaces.dashboard_integration import (
    DashboardIntegration, 
    DashboardIntegrationConfig,
    start_health_dashboard_system
)
from obsidian_os.interfaces.health_dashboard import DashboardConfig, DashboardTheme
from obsidian_os.monitoring.intelligent_alerting import (
    MLAlertRule, 
    AlertCondition, 
    NotificationChannel,
    NotificationConfig
)
from obsidian_os.utils.system_monitor import AlertSeverity, MetricType
from obsidian_os.components.base_component import BaseAIComponent, ComponentType, ComponentState
from obsidian_os.utils.logging import get_component_logger


class MockAIComponent(BaseAIComponent):
    """Mock AI component for demonstration purposes."""
    
    def __init__(self, component_id: str, component_type: ComponentType):
        """Initialize mock component."""
        state = ComponentState(
            component_id=component_id,
            component_type=component_type,
            is_active=True,
            health_score=0.9,
            last_heartbeat=time.time()
        )
        super().__init__(state)
        
        # Mock performance data
        self.requests_processed = 0
        self.error_count = 0
        self.response_times = []
        self.energy_consumption = 0.0
        
        # Simulation parameters
        self.base_health = 0.9
        self.health_variance = 0.1
        self.error_probability = 0.02
        self.performance_degradation = 0.0
    
    async def process_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a mock request."""
        start_time = time.time()
        
        # Simulate processing time
        processing_time = random.uniform(0.1, 2.0) + self.performance_degradation
        await asyncio.sleep(processing_time * 0.01)  # Scaled down for demo
        
        # Update metrics
        self.requests_processed += 1
        self.response_times.append(processing_time)
        self.energy_consumption += processing_time * 0.5  # Joules
        
        # Simulate occasional errors
        if random.random() < self.error_probability:
            self.error_count += 1
            raise Exception("Simulated processing error")
        
        # Update health score with some variance
        health_change = random.uniform(-self.health_variance, self.health_variance)
        self.state.health_score = max(0.0, min(1.0, self.base_health + health_change))
        
        return {
            'status': 'success',
            'processing_time': processing_time,
            'component_id': self.state.component_id
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get component health status."""
        avg_response_time = (
            sum(self.response_times[-100:]) / len(self.response_times[-100:])
            if self.response_times else 0.0
        )
        
        return {
            'health_score': self.state.health_score,
            'is_active': self.state.is_active,
            'last_heartbeat': self.state.last_heartbeat,
            'performance': {
                'requests_processed': self.requests_processed,
                'average_response_time': avg_response_time,
                'error_count': self.error_count,
                'energy_consumption': self.energy_consumption
            }
        }
    
    def simulate_degradation(self, severity: float = 0.3) -> None:
        """Simulate component degradation."""
        self.performance_degradation += severity
        self.base_health -= severity * 0.5
        self.error_probability += severity * 0.1
        
    def simulate_recovery(self) -> None:
        """Simulate component recovery."""
        self.performance_degradation = max(0.0, self.performance_degradation - 0.1)
        self.base_health = min(0.9, self.base_health + 0.1)
        self.error_probability = max(0.02, self.error_probability - 0.05)


class HealthDashboardDemo:
    """
    Comprehensive demonstration of the ObsidianOS Health Dashboard.
    
    Shows real-time monitoring, alerting, historical analysis,
    and administrative capabilities.
    """
    
    def __init__(self):
        """Initialize health dashboard demo."""
        self.logger = get_component_logger("health_dashboard_demo")
        
        # Demo configuration
        self.demo_config = DashboardIntegrationConfig(
            dashboard_port=8081,
            dashboard_host='localhost',
            prometheus_port=9090,
            enable_prometheus=True,
            enable_grafana=False,  # Disable for demo (requires Grafana server)
            enable_intelligent_alerting=True,
            dashboard_config=DashboardConfig(
                theme=DashboardTheme.DARK,
                refresh_interval=5.0,
                enable_sound_alerts=True,
                show_historical_trends=True,
                max_alerts_display=20,
                enable_auto_refresh=True
            )
        )
        
        # Demo components
        self.mock_components = {}
        self.dashboard_integration: Optional[DashboardIntegration] = None
        
        # Demo scenarios
        self.demo_scenarios = [
            self._scenario_normal_operation,
            self._scenario_component_degradation,
            self._scenario_high_load_simulation,
            self._scenario_error_spike,
            self._scenario_recovery_demonstration
        ]
        self.current_scenario = 0
        
        self.logger.info("Health dashboard demo initialized")
    
    async def start_demo(self) -> None:
        """Start the health dashboard demonstration."""
        try:
            self.logger.info("Starting ObsidianOS Health Dashboard Demo")
            
            # Start dashboard integration
            self.dashboard_integration = await start_health_dashboard_system(self.demo_config)
            
            # Create mock components
            await self._create_mock_components()
            
            # Setup custom alert rules
            await self._setup_custom_alert_rules()
            
            # Setup notification channels
            await self._setup_notification_channels()
            
            # Display demo information
            self._display_demo_info()
            
            # Run demo scenarios
            await self._run_demo_scenarios()
            
        except Exception as e:
            self.logger.error(f"Demo startup failed: {e}")
            raise
    
    async def stop_demo(self) -> None:
        """Stop the health dashboard demonstration."""
        try:
            if self.dashboard_integration:
                await self.dashboard_integration.stop()
            
            self.logger.info("Health dashboard demo stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping demo: {e}")
    
    async def _create_mock_components(self) -> None:
        """Create mock AI components for demonstration."""
        component_configs = [
            ("super_ai_alpha", ComponentType.SUPER_AI_ALPHA),
            ("super_ai_omega", ComponentType.SUPER_AI_OMEGA),
            ("bridger_node_1", ComponentType.BRIDGER),
            ("bridger_node_2", ComponentType.BRIDGER),
            ("bridger_node_3", ComponentType.BRIDGER),
            ("persona_interface", ComponentType.PERSONA),
            ("relay_node_1", ComponentType.RELAY),
            ("relay_node_2", ComponentType.RELAY),
            ("relay_node_3", ComponentType.RELAY),
            ("sentinel_component", ComponentType.SENTINEL),
            ("interpreter_component", ComponentType.INTERPRETER),
            ("architect_component", ComponentType.ARCHITECT),
            ("warden_component", ComponentType.WARDEN),
            ("chronicler_component", ComponentType.CHRONICLER),
            ("umbra_component", ComponentType.UMBRA)
        ]
        
        for component_id, component_type in component_configs:
            component = MockAIComponent(component_id, component_type)
            self.mock_components[component_id] = component
            
            # Register with dashboard
            await self.dashboard_integration.register_component(component_id, component)
        
        self.logger.info(f"Created {len(self.mock_components)} mock components")
    
    async def _setup_custom_alert_rules(self) -> None:
        """Setup custom alert rules for demonstration."""
        custom_rules = [
            MLAlertRule(
                rule_id="demo_health_critical",
                name="Demo Critical Health Alert",
                description="Triggers when any component health drops below 30%",
                condition_type=AlertCondition.THRESHOLD,
                metric_patterns=["*.health_score"],
                severity=AlertSeverity.CRITICAL,
                notification_channels=[NotificationChannel.CONSOLE, NotificationChannel.WEBHOOK]
            ),
            MLAlertRule(
                rule_id="demo_response_time_anomaly",
                name="Demo Response Time Anomaly",
                description="Detects unusual response time patterns",
                condition_type=AlertCondition.ANOMALY,
                metric_patterns=["*.average_response_time"],
                severity=AlertSeverity.WARNING,
                anomaly_threshold=2.0,
                notification_channels=[NotificationChannel.CONSOLE]
            ),
            MLAlertRule(
                rule_id="demo_error_trend",
                name="Demo Error Rate Trend",
                description="Monitors increasing error rate trends",
                condition_type=AlertCondition.TREND,
                metric_patterns=["*.error_count"],
                severity=AlertSeverity.ERROR,
                trend_window_minutes=10,
                notification_channels=[NotificationChannel.CONSOLE]
            )
        ]
        
        for rule in custom_rules:
            await self.dashboard_integration.add_custom_alert_rule(rule)
        
        self.logger.info(f"Setup {len(custom_rules)} custom alert rules")
    
    async def _setup_notification_channels(self) -> None:
        """Setup notification channels for demonstration."""
        # Console notification (already setup by default)
        
        # Webhook notification for demo
        webhook_config = NotificationConfig(
            channel=NotificationChannel.WEBHOOK,
            enabled=True,
            webhook_url="http://localhost:8082/webhook",  # Demo webhook endpoint
            webhook_headers={"Content-Type": "application/json"}
        )
        
        await self.dashboard_integration.configure_notification_channel(webhook_config)
        
        self.logger.info("Setup notification channels")
    
    def _display_demo_info(self) -> None:
        """Display demonstration information."""
        urls = self.dashboard_integration.get_dashboard_urls()
        
        print("\n" + "="*60)
        print("🔮 ObsidianOS Health Dashboard Demo")
        print("="*60)
        print(f"Main Dashboard: {urls['main_dashboard']}")
        print(f"API Health: {urls['api_health']}")
        print(f"API Dashboard: {urls['api_dashboard']}")
        print(f"API Alerts: {urls['api_alerts']}")
        
        if urls['prometheus_metrics']:
            print(f"Prometheus Metrics: {urls['prometheus_metrics']}")
        
        print("\n📊 Features Demonstrated:")
        print("• Real-time system health monitoring")
        print("• Component status tracking")
        print("• Intelligent alerting with ML-based rules")
        print("• Historical trend analysis")
        print("• Interactive web dashboard")
        print("• Prometheus metrics export")
        print("• Alert management and notifications")
        
        print("\n🎯 Demo Scenarios:")
        print("1. Normal Operation - Baseline system behavior")
        print("2. Component Degradation - Simulated performance issues")
        print("3. High Load Simulation - Stress testing")
        print("4. Error Spike - Error handling demonstration")
        print("5. Recovery Demonstration - System recovery")
        
        print("\n🌐 Open the dashboard URL in your browser to see real-time monitoring!")
        print("="*60 + "\n")
    
    async def _run_demo_scenarios(self) -> None:
        """Run demonstration scenarios."""
        try:
            while True:
                scenario_name = self.demo_scenarios[self.current_scenario].__name__
                self.logger.info(f"Running scenario: {scenario_name}")
                
                # Run current scenario
                await self.demo_scenarios[self.current_scenario]()
                
                # Move to next scenario
                self.current_scenario = (self.current_scenario + 1) % len(self.demo_scenarios)
                
                # Wait between scenarios
                await asyncio.sleep(30)
                
        except KeyboardInterrupt:
            self.logger.info("Demo interrupted by user")
        except Exception as e:
            self.logger.error(f"Demo scenario error: {e}")
    
    async def _scenario_normal_operation(self) -> None:
        """Scenario 1: Normal operation baseline."""
        self.logger.info("Scenario: Normal Operation")
        
        # Simulate normal request processing
        for _ in range(20):
            # Process requests on random components
            component = random.choice(list(self.mock_components.values()))
            
            try:
                await component.process_request({'data': 'test_request'})
            except Exception:
                pass  # Expected occasional errors
            
            await asyncio.sleep(0.5)
    
    async def _scenario_component_degradation(self) -> None:
        """Scenario 2: Component degradation simulation."""
        self.logger.info("Scenario: Component Degradation")
        
        # Select a component to degrade
        component_id = random.choice(list(self.mock_components.keys()))
        component = self.mock_components[component_id]
        
        self.logger.warning(f"Simulating degradation in {component_id}")
        component.simulate_degradation(0.4)
        
        # Continue processing with degraded component
        for _ in range(15):
            try:
                await component.process_request({'data': 'degraded_request'})
            except Exception:
                pass
            
            await asyncio.sleep(0.7)
    
    async def _scenario_high_load_simulation(self) -> None:
        """Scenario 3: High load simulation."""
        self.logger.info("Scenario: High Load Simulation")
        
        # Process many requests simultaneously
        tasks = []
        for _ in range(50):
            component = random.choice(list(self.mock_components.values()))
            task = asyncio.create_task(component.process_request({'data': 'high_load_request'}))
            tasks.append(task)
        
        # Wait for all requests to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = sum(1 for r in results if not isinstance(r, Exception))
        error_count = len(results) - success_count
        
        self.logger.info(f"High load test: {success_count} success, {error_count} errors")
    
    async def _scenario_error_spike(self) -> None:
        """Scenario 4: Error spike demonstration."""
        self.logger.info("Scenario: Error Spike")
        
        # Temporarily increase error probability
        original_error_probs = {}
        for component_id, component in self.mock_components.items():
            original_error_probs[component_id] = component.error_probability
            component.error_probability = 0.3  # 30% error rate
        
        # Process requests with high error rate
        for _ in range(20):
            component = random.choice(list(self.mock_components.values()))
            
            try:
                await component.process_request({'data': 'error_spike_request'})
            except Exception:
                pass  # Expected high error rate
            
            await asyncio.sleep(0.3)
        
        # Restore original error probabilities
        for component_id, component in self.mock_components.items():
            component.error_probability = original_error_probs[component_id]
    
    async def _scenario_recovery_demonstration(self) -> None:
        """Scenario 5: Recovery demonstration."""
        self.logger.info("Scenario: Recovery Demonstration")
        
        # Recover all degraded components
        for component in self.mock_components.values():
            component.simulate_recovery()
        
        # Process requests to show recovery
        for _ in range(15):
            component = random.choice(list(self.mock_components.values()))
            
            try:
                await component.process_request({'data': 'recovery_request'})
            except Exception:
                pass
            
            await asyncio.sleep(0.4)
        
        self.logger.info("System recovery completed")


async def run_health_dashboard_demo():
    """Run the health dashboard demonstration."""
    demo = HealthDashboardDemo()
    
    try:
        await demo.start_demo()
    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
    except Exception as e:
        print(f"Demo error: {e}")
    finally:
        await demo.stop_demo()


if __name__ == "__main__":
    print("Starting ObsidianOS Health Dashboard Demo...")
    print("Press Ctrl+C to stop the demo")
    
    try:
        asyncio.run(run_health_dashboard_demo())
    except KeyboardInterrupt:
        print("\nDemo stopped by user")
    except Exception as e:
        print(f"Demo failed: {e}")