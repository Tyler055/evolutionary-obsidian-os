#!/usr/bin/env python3
"""
ObsidianOS Demonstration Launcher.

This script provides a unified entry point for all ObsidianOS demonstrations,
allowing users to choose which aspects of the system they want to explore.
"""

import asyncio
import sys
import os
from typing import Dict, Any, Callable

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from obsidian_os.demo.comprehensive_system_demo import ComprehensiveSystemDemo
from obsidian_os.demo.interactive_covenant_demo import InteractiveCovenantDemo
from obsidian_os.demo.performance_benchmark_demo import PerformanceBenchmarkDemo
from obsidian_os.demo.integration_demo import IntegrationDemo
from obsidian_os.security.covenant_demo import demonstrate_covenant_system
from obsidian_os.core.evolution_demo import EvolutionPipelineDemo
from obsidian_os.utils.logging import get_component_logger


class DemoLauncher:
    """
    Unified demonstration launcher for ObsidianOS.
    
    Provides a menu-driven interface for accessing all available
    demonstrations and system showcases.
    """
    
    def __init__(self):
        """Initialize the demo launcher."""
        self.logger = get_component_logger("demo_launcher")
        
        # Available demonstrations
        self.demos = {
            '1': {
                'name': 'Comprehensive System Demo',
                'description': 'Complete end-to-end system demonstration showcasing all capabilities',
                'duration': '15-20 minutes',
                'function': self._run_comprehensive_demo
            },
            '2': {
                'name': 'Interactive Covenant Demo',
                'description': 'Interactive exploration of Ten-Minute Covenant deletion prevention',
                'duration': 'User-controlled',
                'function': self._run_interactive_covenant_demo
            },
            '3': {
                'name': 'Performance Benchmarks',
                'description': 'Comprehensive performance benchmarking with real metrics',
                'duration': '10-15 minutes',
                'function': self._run_performance_benchmarks
            },
            '4': {
                'name': 'System Integration Demo',
                'description': 'Basic system integration and functionality demonstration',
                'duration': '5-10 minutes',
                'function': self._run_integration_demo
            },
            '5': {
                'name': 'Evolution Pipeline Demo',
                'description': 'Self-improvement and evolution capabilities demonstration',
                'duration': '8-12 minutes',
                'function': self._run_evolution_demo
            },
            '6': {
                'name': 'Covenant Protocol Demo',
                'description': 'Automated Ten-Minute Covenant protocol demonstration',
                'duration': '5-8 minutes',
                'function': self._run_covenant_demo
            }
        }
    
    async def run_launcher(self) -> None:
        """Run the demonstration launcher."""
        try:
            self._print_welcome_message()
            
            while True:
                choice = await self._show_main_menu()
                
                if choice == 'q':
                    break
                elif choice in self.demos:
                    await self._execute_demo(choice)
                elif choice == 'h':
                    self._show_help()
                elif choice == 'a':
                    await self._show_system_info()
                else:
                    print("Invalid choice. Please try again.")
                
                if choice != 'q':
                    input("\nPress Enter to return to main menu...")
            
        except KeyboardInterrupt:
            print("\n\nDemo launcher interrupted by user.")
        except Exception as e:
            self.logger.error(f"Demo launcher failed: {e}")
            print(f"Demo launcher failed: {e}")
    
    def _print_welcome_message(self) -> None:
        """Print welcome message and system overview."""
        print("=" * 80)
        print("🔮 OBSIDIANOS DEMONSTRATION LAUNCHER")
        print("=" * 80)
        print()
        print("Welcome to the ObsidianOS demonstration suite!")
        print()
        print("ObsidianOS is a self-optimizing AI operating system that features:")
        print("• Adaptive fidelity computation and resource optimization")
        print("• Ten-Minute Covenant deletion prevention protocol")
        print("• Self-improvement through evolution pipeline")
        print("• Comprehensive security monitoring and threat response")
        print("• Natural language user interface with predictive capabilities")
        print("• Real-time performance monitoring and health dashboard")
        print()
        print("Choose from the demonstrations below to explore different aspects")
        print("of the system. Each demo is designed to showcase specific capabilities")
        print("and can be run independently.")
        print()
    
    async def _show_main_menu(self) -> str:
        """Show main menu and get user choice."""
        print("-" * 60)
        print("📋 DEMONSTRATION MENU")
        print("-" * 60)
        
        for key, demo in self.demos.items():
            print(f"{key}. {demo['name']}")
            print(f"   {demo['description']}")
            print(f"   Duration: {demo['duration']}")
            print()
        
        print("a. Show System Architecture Info")
        print("h. Help")
        print("q. Quit")
        print()
        
        return input("Enter your choice: ").strip().lower()
    
    async def _execute_demo(self, choice: str) -> None:
        """Execute the selected demonstration."""
        demo_info = self.demos[choice]
        
        print(f"\n🎯 Starting: {demo_info['name']}")
        print(f"📝 {demo_info['description']}")
        print(f"⏱️  Estimated duration: {demo_info['duration']}")
        print()
        
        # Confirm execution
        confirm = input("Do you want to proceed? (y/N): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("Demo cancelled.")
            return
        
        print("\n" + "=" * 60)
        
        try:
            # Execute the demo function
            await demo_info['function']()
            print(f"\n✅ {demo_info['name']} completed successfully!")
            
        except KeyboardInterrupt:
            print(f"\n⚠️  {demo_info['name']} interrupted by user.")
        except Exception as e:
            self.logger.error(f"Demo {choice} failed: {e}")
            print(f"\n❌ {demo_info['name']} failed: {e}")
    
    async def _run_comprehensive_demo(self) -> None:
        """Run the comprehensive system demonstration."""
        demo = ComprehensiveSystemDemo()
        await demo.run_complete_demonstration()
    
    async def _run_interactive_covenant_demo(self) -> None:
        """Run the interactive covenant demonstration."""
        demo = InteractiveCovenantDemo()
        await demo.run_interactive_demo()
    
    async def _run_performance_benchmarks(self) -> None:
        """Run the performance benchmarking demonstration."""
        demo = PerformanceBenchmarkDemo()
        await demo.run_comprehensive_benchmarks()
    
    async def _run_integration_demo(self) -> None:
        """Run the system integration demonstration."""
        demo = IntegrationDemo()
        await demo.run_demo()
    
    async def _run_evolution_demo(self) -> None:
        """Run the evolution pipeline demonstration."""
        demo = EvolutionPipelineDemo()
        await demo.run_complete_demo()
    
    async def _run_covenant_demo(self) -> None:
        """Run the automated covenant demonstration."""
        await demonstrate_covenant_system()
    
    def _show_help(self) -> None:
        """Show help information."""
        print("\n📚 HELP - ObsidianOS Demonstration Suite")
        print("-" * 50)
        print()
        print("🎯 Demo Descriptions:")
        print()
        
        for key, demo in self.demos.items():
            print(f"{key}. {demo['name']}")
            print(f"   {demo['description']}")
            print(f"   Best for: ", end="")
            
            if key == '1':
                print("First-time users wanting to see everything")
            elif key == '2':
                print("Interactive exploration of safety mechanisms")
            elif key == '3':
                print("Performance analysis and optimization insights")
            elif key == '4':
                print("Quick system overview and basic functionality")
            elif key == '5':
                print("Understanding self-improvement capabilities")
            elif key == '6':
                print("Automated safety protocol demonstration")
            
            print()
        
        print("💡 Recommendations:")
        print("• New users: Start with Demo 1 (Comprehensive)")
        print("• Performance focus: Try Demo 3 (Benchmarks)")
        print("• Security focus: Try Demo 2 or 6 (Covenant)")
        print("• Technical deep-dive: Try Demo 5 (Evolution)")
        print()
        print("🔧 System Requirements:")
        print("• Python 3.8+ with asyncio support")
        print("• Sufficient memory for AI component simulation")
        print("• Network access for dashboard features")
        print()
        print("⚠️  Notes:")
        print("• Demos can be interrupted with Ctrl+C")
        print("• Some demos start system components automatically")
        print("• Performance results are simulated for demonstration")
        print("• Web dashboard may be available during some demos")
    
    async def _show_system_info(self) -> None:
        """Show system architecture information."""
        print("\n🏗️  OBSIDIANOS SYSTEM ARCHITECTURE")
        print("-" * 50)
        print()
        print("📊 System Tiers:")
        print()
        print("Tier 0: Core Governance")
        print("├── Super AI Alpha (Logic Director)")
        print("│   ├── Manages functional operations")
        print("│   ├── Oversees Sentinel, Interpreter, Architect")
        print("│   └── Reactive processing for user needs")
        print("├── Super AI Omega (Stability Director)")
        print("│   ├── Ensures long-term integrity")
        print("│   ├── Oversees Warden, Chronicler, Umbra")
        print("│   └── Reflective processing for strategic decisions")
        print("└── The Bridger (Third Eye)")
        print("    ├── Three-node consensus system")
        print("    ├── Inter-AI communication monitoring")
        print("    └── Threat assessment and validation")
        print()
        print("Tier 1: Specialized AI Components")
        print("├── Alpha's Domain:")
        print("│   ├── Sentinel: Input monitoring and intent extraction")
        print("│   ├── Interpreter: Natural language understanding")
        print("│   └── Architect: Task execution and orchestration")
        print("└── Omega's Domain:")
        print("    ├── Warden: Security enforcement and access control")
        print("    ├── Chronicler: State management and tracking")
        print("    └── Umbra: Adaptive governance and learning")
        print()
        print("Tier 2: Interface and Relay Layer")
        print("├── Persona: Natural language interface")
        print("│   ├── Only component processing natural language")
        print("│   ├── Vector embedding conversion")
        print("│   └── Response synthesis")
        print("└── Relay Network: Six specialized nodes")
        print("    ├── Predictive routing and prefetch")
        print("    ├── Micro-models (<10M parameters)")
        print("    └── Binary frame output format")
        print()
        print("🔒 Security Features:")
        print("• Binary communication protocol (64-byte frames)")
        print("• Mutual attestation and ephemeral key rotation")
        print("• Ten-Minute Covenant deletion prevention")
        print("• Taint detection and component quarantine")
        print("• Cryptographic attestation for all changes")
        print("• Golden image recovery system")
        print()
        print("⚡ Performance Features:")
        print("• Adaptive fidelity computation")
        print("• Multi-tier caching (L0/L1/L2)")
        print("• Mixture of Experts (MoE) routing")
        print("• Early-exit networks")
        print("• Dynamic voltage/frequency scaling")
        print("• Hardware-aware resource management")
        print()
        print("🧬 Evolution Features:")
        print("• Sandboxed Neural Architecture Search")
        print("• Knowledge distillation pipeline")
        print("• Meta-learning optimization")
        print("• Gradual rollout with automatic rollback")
        print("• Explainability logging")
        print("• Immutable audit trail")


async def main():
    """Main entry point for the demonstration launcher."""
    launcher = DemoLauncher()
    await launcher.run_launcher()
    
    print("\nThank you for exploring ObsidianOS!")
    print("For more information, visit the project documentation.")
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))