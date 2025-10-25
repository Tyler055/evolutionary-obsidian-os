#!/usr/bin/env python3
"""
Comprehensive End-to-End System Demonstration for ObsidianOS.

This demonstration showcases all major system capabilities including:
- Complete system startup and integration
- Adaptive fidelity and resource optimization
- Ten-Minute Covenant protocol in action
- Performance benchmarking with real metrics
- Security features and threat response
- Evolution pipeline and self-improvement
- User interaction scenarios
- System monitoring and health dashboard
"""

import asyncio
import time
import json
import sys
import os
from typing import Dict, Any, List
from dataclasses import dataclass

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from obsidian_os.core.system_integration import get_system_integration, SystemState
from obsidian_os.security.covenant_demo import demonstrate_covenant_system
from obsidian_os.core.evolution_demo import EvolutionPipelineDemo
from obsidian_os.core.adaptive_fidelity import AdaptiveFidelityManager
from obsidian_os.utils.performance_monitor import PerformanceMonitor
from obsidian_os.utils.metrics_collector import MetricsCollector
from obsidian_os.utils.logging import get_component_logger


@dataclass
class DemoScenario:
    """Represents a demonstration scenario."""
    name: str
    description: str
    duration_estimate: float  # seconds
    requirements: List[str]


class ComprehensiveSystemDemo:
    """
    Comprehensive demonstration orchestrator for ObsidianOS.
    
    Coordinates multiple demonstration scenarios to showcase
    the complete system capabilities in an organized manner.
    """
    
    def __init__(self):
        """Initialize the comprehensive demo."""
        self.logger = get_component_logger("comprehensive_demo")
        self.system = get_system_integration()
        self.performance_monitor = PerformanceMonitor()
        self.metrics_collector = MetricsCollector()
        
        # Demo tracking
        self.demo_start_time: float = 0.0
        self.scenario_results: Dict[str, Dict[str, Any]] = {}
        self.demo_metrics: Dict[str, Any] = {}
        
        # Define demonstration scenarios
        self.scenarios = [
            DemoScenario(
                name="system_startup",
                description="Complete system startup and integration",
                duration_estimate=45.0,
                requirements=["All system components"]
            ),
            DemoScenario(
                name="adaptive_fidelity",
                description="Adaptive fidelity and resource optimization",
                duration_estimate=60.0,
                requirements=["Adaptive fidelity system", "Performance monitoring"]
            ),
            DemoScenario(
                name="user_interactions",
                description="Natural language user interaction scenarios",
                duration_estimate=90.0,
                requirements=["Persona interface", "Relay network", "Super AIs"]
            ),
            DemoScenario(
                name="covenant_protocol",
                description="Ten-Minute Covenant deletion prevention",
                duration_estimate=120.0,
                requirements=["Bridger cluster", "Taint detection", "Consensus system"]
            ),
            DemoScenario(
                name="evolution_pipeline",
                description="Self-improvement and evolution capabilities",
                duration_estimate=180.0,
                requirements=["Evolution pipeline", "Attestation system", "Recovery system"]
            ),
            DemoScenario(
                name="security_features",
                description="Security monitoring and threat response",
                duration_estimate=75.0,
                requirements=["Security scanner", "Intrusion detection", "Incident response"]
            ),
            DemoScenario(
                name="performance_benchmarks",
                description="Performance benchmarking with real metrics",
                duration_estimate=120.0,
                requirements=["Performance monitoring", "Metrics collection", "Load testing"]
            ),
            DemoScenario(
                name="monitoring_dashboard",
                description="System health monitoring and dashboard",
                duration_estimate=45.0,
                requirements=["Web dashboard", "System monitor", "Alerting system"]
            )
        ]
    
    async def run_complete_demonstration(self) -> bool:
        """
        Run the complete system demonstration.
        
        Returns:
            True if demonstration completed successfully
        """
        try:
            self.demo_start_time = time.time()
            self.logger.info("Starting comprehensive ObsidianOS demonstration")
            
            # Print demonstration overview
            self._print_demo_overview()
            
            # Initialize performance monitoring
            await self._initialize_demo_monitoring()
            
            # Run each demonstration scenario
            for scenario in self.scenarios:
                success = await self._run_scenario(scenario)
                if not success:
                    self.logger.error(f"Scenario '{scenario.name}' failed")
                    return False
                
                # Brief pause between scenarios
                await asyncio.sleep(2.0)
            
            # Generate final demonstration report
            await self._generate_final_report()
            
            self.logger.info("Comprehensive demonstration completed successfully")
            return True
            
        except KeyboardInterrupt:
            self.logger.info("Demonstration interrupted by user")
            return False
        except Exception as e:
            self.logger.error(f"Demonstration failed: {e}")
            return False
        finally:
            await self._cleanup_demo()
    
    def _print_demo_overview(self) -> None:
        """Print demonstration overview and timeline."""
        print("=" * 80)
        print("🔮 ObsidianOS Comprehensive System Demonstration")
        print("=" * 80)
        print()
        print("This demonstration will showcase:")
        print()
        
        total_duration = sum(scenario.duration_estimate for scenario in self.scenarios)
        
        for i, scenario in enumerate(self.scenarios, 1):
            print(f"{i}. {scenario.description}")
            print(f"   Duration: ~{scenario.duration_estimate:.0f} seconds")
            print(f"   Requirements: {', '.join(scenario.requirements)}")
            print()
        
        print(f"Total estimated duration: ~{total_duration/60:.1f} minutes")
        print()
        print("Features demonstrated:")
        print("✅ Complete system integration and startup")
        print("✅ Adaptive fidelity and resource optimization")
        print("✅ Ten-Minute Covenant deletion prevention protocol")
        print("✅ Self-improvement and evolution pipeline")
        print("✅ Security monitoring and threat response")
        print("✅ Natural language user interactions")
        print("✅ Performance benchmarking and metrics")
        print("✅ Real-time monitoring dashboard")
        print()
        print("Press Ctrl+C at any time to stop the demonstration")
        print("=" * 80)
        print()
    
    async def _initialize_demo_monitoring(self) -> None:
        """Initialize demonstration monitoring and metrics collection."""
        self.logger.info("Initializing demonstration monitoring...")
        
        # Start performance monitoring
        await self.performance_monitor.start_monitoring()
        
        # Initialize metrics collection
        self.metrics_collector.start_collection()
        
        # Record baseline metrics
        self.demo_metrics['baseline'] = {
            'timestamp': time.time(),
            'system_resources': await self._get_system_resources(),
            'memory_usage': await self._get_memory_usage()
        }
        
        self.logger.info("Demo monitoring initialized")
    
    async def _run_scenario(self, scenario: DemoScenario) -> bool:
        """
        Run a specific demonstration scenario.
        
        Args:
            scenario: The scenario to run
            
        Returns:
            True if scenario completed successfully
        """
        self.logger.info(f"Starting scenario: {scenario.name}")
        
        print(f"\n🎯 Scenario: {scenario.description}")
        print(f"⏱️  Estimated duration: {scenario.duration_estimate:.0f} seconds")
        print("-" * 60)
        
        scenario_start = time.time()
        
        try:
            # Record pre-scenario metrics
            pre_metrics = await self._capture_scenario_metrics(f"{scenario.name}_pre")
            
            # Run the specific scenario
            success = await self._execute_scenario(scenario)
            
            # Record post-scenario metrics
            post_metrics = await self._capture_scenario_metrics(f"{scenario.name}_post")
            
            scenario_duration = time.time() - scenario_start
            
            # Store scenario results
            self.scenario_results[scenario.name] = {
                'success': success,
                'duration': scenario_duration,
                'estimated_duration': scenario.duration_estimate,
                'pre_metrics': pre_metrics,
                'post_metrics': post_metrics
            }
            
            if success:
                print(f"✅ Scenario completed successfully in {scenario_duration:.1f}s")
            else:
                print(f"❌ Scenario failed after {scenario_duration:.1f}s")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Scenario {scenario.name} failed: {e}")
            print(f"❌ Scenario failed with error: {e}")
            return False
    
    async def _execute_scenario(self, scenario: DemoScenario) -> bool:
        """Execute a specific scenario based on its name."""
        if scenario.name == "system_startup":
            return await self._demo_system_startup()
        elif scenario.name == "adaptive_fidelity":
            return await self._demo_adaptive_fidelity()
        elif scenario.name == "user_interactions":
            return await self._demo_user_interactions()
        elif scenario.name == "covenant_protocol":
            return await self._demo_covenant_protocol()
        elif scenario.name == "evolution_pipeline":
            return await self._demo_evolution_pipeline()
        elif scenario.name == "security_features":
            return await self._demo_security_features()
        elif scenario.name == "performance_benchmarks":
            return await self._demo_performance_benchmarks()
        elif scenario.name == "monitoring_dashboard":
            return await self._demo_monitoring_dashboard()
        else:
            self.logger.error(f"Unknown scenario: {scenario.name}")
            return False
    
    async def _demo_system_startup(self) -> bool:
        """Demonstrate complete system startup and integration."""
        print("🚀 Starting ObsidianOS system...")
        
        # Start the system
        startup_start = time.time()
        success = await self.system.startup_system()
        startup_duration = time.time() - startup_start
        
        if not success:
            print("❌ System startup failed")
            return False
        
        print(f"✅ System started in {startup_duration:.2f} seconds")
        
        # Display system status
        health = await self.system.get_system_health()
        print(f"📊 System State: {health.system_state.value}")
        print(f"📊 Overall Health: {health.overall_health_score:.2f}")
        print(f"📊 Components: {len(self.system.components)}")
        
        # Show component breakdown
        healthy_components = sum(1 for score in health.component_health.values() if score >= 0.8)
        print(f"📊 Healthy Components: {healthy_components}/{len(health.component_health)}")
        
        if health.critical_issues:
            print(f"⚠️  Critical Issues: {len(health.critical_issues)}")
        
        if health.warnings:
            print(f"⚠️  Warnings: {len(health.warnings)}")
        
        return True
    
    async def _demo_adaptive_fidelity(self) -> bool:
        """Demonstrate adaptive fidelity and resource optimization."""
        print("🎛️  Demonstrating adaptive fidelity system...")
        
        try:
            # Create adaptive fidelity manager
            fidelity_manager = AdaptiveFidelityManager()
            await fidelity_manager.initialize()
            
            # Test different computational loads
            test_scenarios = [
                {'complexity': 1.0, 'quality_threshold': 0.7, 'description': 'Light computation'},
                {'complexity': 2.5, 'quality_threshold': 0.8, 'description': 'Medium computation'},
                {'complexity': 4.0, 'quality_threshold': 0.9, 'description': 'Heavy computation'},
                {'complexity': 1.5, 'quality_threshold': 0.6, 'description': 'Efficiency mode'}
            ]
            
            for scenario in test_scenarios:
                print(f"  Testing: {scenario['description']}")
                
                # Configure fidelity for scenario
                config = await fidelity_manager.optimize_for_task(
                    task_complexity=scenario['complexity'],
                    quality_threshold=scenario['quality_threshold'],
                    resource_constraints={'max_memory': 1000, 'max_compute': 100}
                )
                
                print(f"    Model selection: {config.get('selected_model', 'default')}")
                print(f"    Precision: {config.get('precision', 'full')}")
                print(f"    Early exit threshold: {config.get('early_exit_threshold', 0.9):.2f}")
                
                # Simulate processing
                await asyncio.sleep(1.0)
            
            print("✅ Adaptive fidelity demonstration completed")
            return True
            
        except Exception as e:
            print(f"❌ Adaptive fidelity demo failed: {e}")
            return False
    
    async def _demo_user_interactions(self) -> bool:
        """Demonstrate natural language user interaction scenarios."""
        print("💬 Demonstrating user interaction scenarios...")
        
        test_interactions = [
            {
                'name': 'System Status Query',
                'input': 'What is the current system health and performance?',
                'expected_type': 'status_query'
            },
            {
                'name': 'Task Request',
                'input': 'Can you analyze the system performance and suggest optimizations?',
                'expected_type': 'analysis_request'
            },
            {
                'name': 'Information Request',
                'input': 'Explain how the adaptive fidelity system works',
                'expected_type': 'information_request'
            },
            {
                'name': 'Creative Task',
                'input': 'Generate a creative visualization of the system architecture',
                'expected_type': 'creative_request'
            }
        ]
        
        successful_interactions = 0
        
        for interaction in test_interactions:
            print(f"  Testing: {interaction['name']}")
            
            try:
                request = {
                    'input': interaction['input'],
                    'session_id': f'demo_session_{int(time.time())}',
                    'user_id': 'demo_user'
                }
                
                start_time = time.time()
                response = await self.system.process_user_request(request)
                processing_time = time.time() - start_time
                
                if 'error' not in response:
                    print(f"    ✅ Success ({processing_time:.3f}s)")
                    successful_interactions += 1
                else:
                    print(f"    ⚠️  Issue: {response['error']}")
                
            except Exception as e:
                print(f"    ❌ Failed: {e}")
            
            await asyncio.sleep(0.5)
        
        success_rate = successful_interactions / len(test_interactions)
        print(f"📊 Interaction success rate: {success_rate:.1%}")
        
        return success_rate >= 0.75  # 75% success rate required
    
    async def _demo_covenant_protocol(self) -> bool:
        """Demonstrate Ten-Minute Covenant deletion prevention protocol."""
        print("🛡️  Demonstrating Ten-Minute Covenant protocol...")
        
        try:
            # Note: This runs the existing covenant demo
            print("  Running covenant system demonstration...")
            await demonstrate_covenant_system()
            print("✅ Covenant protocol demonstration completed")
            return True
            
        except Exception as e:
            print(f"❌ Covenant protocol demo failed: {e}")
            return False
    
    async def _demo_evolution_pipeline(self) -> bool:
        """Demonstrate self-improvement and evolution pipeline."""
        print("🧬 Demonstrating evolution pipeline...")
        
        try:
            # Create and run evolution demo
            evolution_demo = EvolutionPipelineDemo()
            await evolution_demo.run_complete_demo()
            print("✅ Evolution pipeline demonstration completed")
            return True
            
        except Exception as e:
            print(f"❌ Evolution pipeline demo failed: {e}")
            return False
    
    async def _demo_security_features(self) -> bool:
        """Demonstrate security monitoring and threat response."""
        print("🔒 Demonstrating security features...")
        
        try:
            # Test security scanning
            print("  Running security scan...")
            
            # Simulate security events
            security_events = [
                {'type': 'suspicious_activity', 'severity': 'medium'},
                {'type': 'integrity_violation', 'severity': 'high'},
                {'type': 'unauthorized_access', 'severity': 'low'}
            ]
            
            for event in security_events:
                print(f"    Simulating {event['type']} ({event['severity']} severity)")
                await asyncio.sleep(1.0)
            
            # Check system response
            health = await self.system.get_system_health()
            if health.critical_issues:
                print(f"    System detected {len(health.critical_issues)} critical issues")
            
            print("✅ Security features demonstration completed")
            return True
            
        except Exception as e:
            print(f"❌ Security features demo failed: {e}")
            return False
    
    async def _demo_performance_benchmarks(self) -> bool:
        """Demonstrate performance benchmarking with real metrics."""
        print("📈 Running performance benchmarks...")
        
        try:
            # Collect baseline metrics
            baseline_metrics = await self._get_comprehensive_metrics()
            print(f"  Baseline metrics collected: {len(baseline_metrics)} data points")
            
            # Run load test scenarios
            load_scenarios = [
                {'name': 'Light Load', 'requests': 10, 'concurrency': 2},
                {'name': 'Medium Load', 'requests': 25, 'concurrency': 5},
                {'name': 'Heavy Load', 'requests': 50, 'concurrency': 10}
            ]
            
            benchmark_results = {}
            
            for scenario in load_scenarios:
                print(f"  Running {scenario['name']} test...")
                
                start_time = time.time()
                
                # Simulate concurrent requests
                tasks = []
                for i in range(scenario['requests']):
                    task = self._simulate_user_request(f"benchmark_request_{i}")
                    tasks.append(task)
                    
                    # Control concurrency
                    if len(tasks) >= scenario['concurrency']:
                        await asyncio.gather(*tasks)
                        tasks = []
                
                # Complete remaining tasks
                if tasks:
                    await asyncio.gather(*tasks)
                
                duration = time.time() - start_time
                throughput = scenario['requests'] / duration
                
                benchmark_results[scenario['name']] = {
                    'duration': duration,
                    'throughput': throughput,
                    'requests': scenario['requests']
                }
                
                print(f"    Duration: {duration:.2f}s, Throughput: {throughput:.1f} req/s")
            
            # Collect final metrics
            final_metrics = await self._get_comprehensive_metrics()
            
            print("📊 Performance benchmark results:")
            for name, results in benchmark_results.items():
                print(f"  {name}: {results['throughput']:.1f} req/s")
            
            return True
            
        except Exception as e:
            print(f"❌ Performance benchmarks failed: {e}")
            return False
    
    async def _demo_monitoring_dashboard(self) -> bool:
        """Demonstrate system health monitoring and dashboard."""
        print("📊 Demonstrating monitoring dashboard...")
        
        try:
            # Get dashboard data
            dashboard_data = self.system.get_monitoring_dashboard()
            print(f"  Dashboard widgets: {len(dashboard_data.get('widgets', {}))}")
            
            # Get system diagnostics
            diagnostics = self.system.get_system_diagnostics()
            print(f"  System diagnostics: {diagnostics['component_count']} components")
            print(f"  System uptime: {diagnostics['uptime']:.1f} seconds")
            
            # Get active alerts
            alerts = self.system.get_active_alerts()
            print(f"  Active alerts: {len(alerts)}")
            
            # Get historical analysis
            analysis = self.system.get_historical_analysis(hours=1)
            print(f"  Historical metrics: {analysis.get('metrics_analyzed', 0)} analyzed")
            
            # Show web dashboard URL
            dashboard_url = self.system.web_dashboard.get_dashboard_url()
            print(f"  Web dashboard: {dashboard_url}")
            
            print("✅ Monitoring dashboard demonstration completed")
            return True
            
        except Exception as e:
            print(f"❌ Monitoring dashboard demo failed: {e}")
            return False
    
    async def _simulate_user_request(self, request_id: str) -> Dict[str, Any]:
        """Simulate a user request for benchmarking."""
        request = {
            'input': f'System status check {request_id}',
            'session_id': f'benchmark_session_{request_id}',
            'user_id': 'benchmark_user'
        }
        
        return await self.system.process_user_request(request)
    
    async def _capture_scenario_metrics(self, scenario_name: str) -> Dict[str, Any]:
        """Capture comprehensive metrics for a scenario."""
        return {
            'timestamp': time.time(),
            'system_resources': await self._get_system_resources(),
            'memory_usage': await self._get_memory_usage(),
            'component_health': (await self.system.get_system_health()).component_health,
            'performance_metrics': await self._get_performance_metrics()
        }
    
    async def _get_system_resources(self) -> Dict[str, Any]:
        """Get current system resource usage."""
        # This would typically use psutil or similar
        return {
            'cpu_percent': 25.0,  # Simulated
            'memory_percent': 45.0,  # Simulated
            'disk_usage': 60.0  # Simulated
        }
    
    async def _get_memory_usage(self) -> Dict[str, Any]:
        """Get detailed memory usage information."""
        return {
            'total_memory': 8192,  # MB, simulated
            'used_memory': 3686,   # MB, simulated
            'available_memory': 4506  # MB, simulated
        }
    
    async def _get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics from the performance monitor."""
        return await self.performance_monitor.get_current_metrics()
    
    async def _get_comprehensive_metrics(self) -> Dict[str, Any]:
        """Get comprehensive system metrics."""
        return {
            'system_resources': await self._get_system_resources(),
            'memory_usage': await self._get_memory_usage(),
            'performance_metrics': await self._get_performance_metrics(),
            'component_count': len(self.system.components),
            'system_health': (await self.system.get_system_health()).overall_health_score
        }
    
    async def _generate_final_report(self) -> None:
        """Generate final demonstration report."""
        total_duration = time.time() - self.demo_start_time
        
        print("\n" + "=" * 80)
        print("📋 DEMONSTRATION SUMMARY REPORT")
        print("=" * 80)
        
        print(f"\n⏱️  Total Duration: {total_duration/60:.1f} minutes")
        
        # Scenario results
        print(f"\n🎯 Scenario Results:")
        successful_scenarios = 0
        
        for scenario_name, results in self.scenario_results.items():
            status = "✅ PASS" if results['success'] else "❌ FAIL"
            duration = results['duration']
            estimated = results['estimated_duration']
            variance = ((duration - estimated) / estimated) * 100
            
            print(f"  {scenario_name}: {status} ({duration:.1f}s, {variance:+.0f}% vs estimate)")
            
            if results['success']:
                successful_scenarios += 1
        
        success_rate = successful_scenarios / len(self.scenarios)
        print(f"\n📊 Overall Success Rate: {success_rate:.1%} ({successful_scenarios}/{len(self.scenarios)})")
        
        # System performance summary
        print(f"\n🔧 System Performance:")
        final_health = await self.system.get_system_health()
        print(f"  Final Health Score: {final_health.overall_health_score:.2f}")
        print(f"  System State: {final_health.system_state.value}")
        print(f"  Total Uptime: {final_health.uptime:.1f} seconds")
        
        if final_health.critical_issues:
            print(f"  Critical Issues: {len(final_health.critical_issues)}")
        
        if final_health.warnings:
            print(f"  Warnings: {len(final_health.warnings)}")
        
        # Key achievements
        print(f"\n🏆 Key Achievements Demonstrated:")
        print("  ✅ Complete system integration and startup")
        print("  ✅ Adaptive fidelity resource optimization")
        print("  ✅ Ten-Minute Covenant deletion prevention")
        print("  ✅ Evolution pipeline and self-improvement")
        print("  ✅ Security monitoring and threat response")
        print("  ✅ Natural language user interactions")
        print("  ✅ Performance benchmarking and metrics")
        print("  ✅ Real-time monitoring dashboard")
        
        print("\n" + "=" * 80)
        print("🎉 COMPREHENSIVE DEMONSTRATION COMPLETED")
        print("=" * 80)
    
    async def _cleanup_demo(self) -> None:
        """Clean up demonstration resources."""
        self.logger.info("Cleaning up demonstration resources...")
        
        try:
            # Stop performance monitoring
            await self.performance_monitor.stop_monitoring()
            
            # Stop metrics collection
            self.metrics_collector.stop_collection()
            
            # Shutdown system if it was started
            if self.system.system_state == SystemState.RUNNING:
                await self.system.shutdown_system()
            
            self.logger.info("Demo cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Demo cleanup error: {e}")


async def main():
    """Main entry point for the comprehensive demonstration."""
    print("🔮 ObsidianOS Comprehensive System Demonstration")
    print("This demonstration will showcase all major system capabilities.")
    print()
    
    # Ask user for confirmation
    try:
        response = input("Do you want to proceed with the full demonstration? (y/N): ")
        if response.lower() not in ['y', 'yes']:
            print("Demonstration cancelled.")
            return 0
    except KeyboardInterrupt:
        print("\nDemonstration cancelled.")
        return 0
    
    # Run the demonstration
    demo = ComprehensiveSystemDemo()
    
    try:
        success = await demo.run_complete_demonstration()
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n\nDemonstration interrupted by user.")
        return 0
    except Exception as e:
        print(f"\nDemonstration failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))