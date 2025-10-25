"""
Integration Demo for ObsidianOS System.

Demonstrates the complete system integration including startup, monitoring,
and basic functionality testing.
"""

import asyncio
import time
from typing import Dict, Any

from obsidian_os.core.system_integration import get_system_integration
from obsidian_os.utils.logging import get_component_logger


class IntegrationDemo:
    """Demo class for testing ObsidianOS integration."""
    
    def __init__(self):
        """Initialize integration demo."""
        self.logger = get_component_logger("integration_demo")
        self.system = get_system_integration()
    
    async def run_demo(self) -> bool:
        """Run the complete integration demo."""
        try:
            self.logger.info("Starting ObsidianOS Integration Demo...")
            
            # Step 1: Start the system
            if not await self._demo_system_startup():
                return False
            
            # Step 2: Test basic functionality
            if not await self._demo_basic_functionality():
                return False
            
            # Step 3: Demonstrate monitoring
            await self._demo_monitoring_capabilities()
            
            # Step 4: Test user interactions
            await self._demo_user_interactions()
            
            # Step 5: Show system diagnostics
            await self._demo_system_diagnostics()
            
            # Keep system running for a while to show monitoring
            self.logger.info("System running... Check web dashboard at http://localhost:8080")
            self.logger.info("Press Ctrl+C to shutdown")
            
            # Wait for shutdown signal
            await self.system.shutdown_event.wait()
            
            return True
            
        except KeyboardInterrupt:
            self.logger.info("Demo interrupted by user")
            return True
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            return False
        finally:
            # Ensure clean shutdown
            await self.system.shutdown_system()
    
    async def _demo_system_startup(self) -> bool:
        """Demonstrate system startup sequence."""
        self.logger.info("=== System Startup Demo ===")
        
        start_time = time.time()
        success = await self.system.startup_system()
        startup_duration = time.time() - start_time
        
        if success:
            self.logger.info(f"✅ System started successfully in {startup_duration:.2f} seconds")
            
            # Show system state
            health = await self.system.get_system_health()
            self.logger.info(f"System state: {health.system_state.value}")
            self.logger.info(f"Overall health: {health.overall_health_score:.2f}")
            self.logger.info(f"Components: {len(self.system.components)}")
            
            return True
        else:
            self.logger.error("❌ System startup failed")
            return False
    
    async def _demo_basic_functionality(self) -> bool:
        """Test basic system functionality."""
        self.logger.info("=== Basic Functionality Demo ===")
        
        try:
            # Test user request processing
            test_request = {
                'input': 'Hello, can you help me understand the system status?',
                'session_id': 'demo_session_001',
                'user_id': 'demo_user'
            }
            
            self.logger.info("Testing user request processing...")
            response = await self.system.process_user_request(test_request)
            
            if 'error' not in response:
                self.logger.info("✅ User request processed successfully")
                self.logger.info(f"Response session: {response.get('session_id')}")
                self.logger.info(f"Processing time: {response.get('processing_time', 0):.3f}s")
            else:
                self.logger.warning(f"⚠️ User request had issues: {response['error']}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Basic functionality test failed: {e}")
            return False
    
    async def _demo_monitoring_capabilities(self) -> None:
        """Demonstrate monitoring and metrics collection."""
        self.logger.info("=== Monitoring Capabilities Demo ===")
        
        try:
            # Get dashboard data
            dashboard_data = self.system.get_monitoring_dashboard()
            self.logger.info("📊 Dashboard data collected:")
            self.logger.info(f"  - Widgets: {len(dashboard_data.get('widgets', {}))}")
            self.logger.info(f"  - System overview available: {'system_overview' in dashboard_data}")
            
            # Get active alerts
            alerts = self.system.get_active_alerts()
            self.logger.info(f"🚨 Active alerts: {len(alerts)}")
            
            if alerts:
                for alert in alerts[:3]:  # Show first 3 alerts
                    self.logger.info(f"  - {alert['severity'].upper()}: {alert['message']}")
            
            # Get historical analysis
            analysis = self.system.get_historical_analysis(hours=1)
            self.logger.info(f"📈 Historical analysis:")
            self.logger.info(f"  - Metrics analyzed: {analysis.get('metrics_analyzed', 0)}")
            self.logger.info(f"  - Trends tracked: {len(analysis.get('trends', {}))}")
            self.logger.info(f"  - Anomalies detected: {len(analysis.get('anomalies', []))}")
            
        except Exception as e:
            self.logger.error(f"Monitoring demo error: {e}")
    
    async def _demo_user_interactions(self) -> None:
        """Demonstrate various user interaction scenarios."""
        self.logger.info("=== User Interaction Demo ===")
        
        test_scenarios = [
            {
                'name': 'Information Query',
                'request': {
                    'input': 'What is the current system health?',
                    'session_id': 'demo_session_002'
                }
            },
            {
                'name': 'Task Request',
                'request': {
                    'input': 'Can you analyze the system performance?',
                    'session_id': 'demo_session_003'
                }
            },
            {
                'name': 'System Control',
                'request': {
                    'input': 'Show me the component status',
                    'session_id': 'demo_session_004'
                }
            }
        ]
        
        for scenario in test_scenarios:
            try:
                self.logger.info(f"Testing: {scenario['name']}")
                
                start_time = time.time()
                response = await self.system.process_user_request(scenario['request'])
                processing_time = time.time() - start_time
                
                if 'error' not in response:
                    self.logger.info(f"  ✅ Success ({processing_time:.3f}s)")
                else:
                    self.logger.warning(f"  ⚠️ Issue: {response['error']}")
                
                # Small delay between requests
                await asyncio.sleep(0.5)
                
            except Exception as e:
                self.logger.error(f"  ❌ Failed: {e}")
    
    async def _demo_system_diagnostics(self) -> None:
        """Show comprehensive system diagnostics."""
        self.logger.info("=== System Diagnostics Demo ===")
        
        try:
            diagnostics = self.system.get_system_diagnostics()
            
            self.logger.info("🔍 System Diagnostics:")
            self.logger.info(f"  - System State: {diagnostics['system_state']}")
            self.logger.info(f"  - Uptime: {diagnostics['uptime']:.1f} seconds")
            self.logger.info(f"  - Component Count: {diagnostics['component_count']}")
            
            health_status = diagnostics.get('health_status', {})
            self.logger.info(f"  - Overall Health: {health_status.get('overall_score', 0):.2f}")
            self.logger.info(f"  - Critical Issues: {health_status.get('critical_issues', 0)}")
            self.logger.info(f"  - Warnings: {health_status.get('warnings', 0)}")
            
            # Show component breakdown
            components = diagnostics.get('components', {})
            healthy_count = sum(1 for comp in components.values() 
                              if comp.get('health_score', 0) >= 0.8)
            
            self.logger.info(f"  - Healthy Components: {healthy_count}/{len(components)}")
            
            # Show any problematic components
            for name, info in components.items():
                health_score = info.get('health_score', 0)
                if health_score < 0.7:
                    self.logger.warning(f"  ⚠️ {name}: {health_score:.2f} health")
            
        except Exception as e:
            self.logger.error(f"Diagnostics demo error: {e}")


async def main():
    """Main demo entry point."""
    demo = IntegrationDemo()
    
    print("🔮 ObsidianOS Integration Demo")
    print("=" * 50)
    print("This demo will:")
    print("1. Start the complete ObsidianOS system")
    print("2. Test basic functionality")
    print("3. Demonstrate monitoring capabilities")
    print("4. Show user interaction scenarios")
    print("5. Display system diagnostics")
    print("6. Launch web dashboard at http://localhost:8080")
    print()
    print("Press Ctrl+C to stop the demo")
    print("=" * 50)
    
    success = await demo.run_demo()
    
    if success:
        print("\n✅ Demo completed successfully!")
    else:
        print("\n❌ Demo encountered errors")
    
    return 0 if success else 1


if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(main()))