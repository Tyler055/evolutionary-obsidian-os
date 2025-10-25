#!/usr/bin/env python3
"""
Interactive Ten-Minute Covenant Protocol Demonstration.

This script provides an interactive demonstration of the Ten-Minute Covenant
deletion prevention system, allowing users to trigger different scenarios
and observe the system's response in real-time.
"""

import asyncio
import time
import sys
import os
from typing import Dict, Any, List, Optional
from enum import Enum

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from obsidian_os.security.covenant import (
    TenMinuteCovenantOrchestrator,
    DeletionRequest,
    DeletionRequestType,
    VoteType
)
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class DemoScenario(Enum):
    """Available demonstration scenarios."""
    BASIC_DELETION_REQUEST = "basic_deletion"
    TAINTED_COMPONENT_SCENARIO = "tainted_component"
    UNANIMOUS_CONSENSUS = "unanimous_consensus"
    VETO_SCENARIO = "veto_scenario"
    EXTERNAL_AUTHORIZATION = "external_auth"
    RECOVERY_DEMONSTRATION = "recovery_demo"


class InteractiveCovenantDemo:
    """
    Interactive demonstration of the Ten-Minute Covenant protocol.
    
    Provides a menu-driven interface for exploring different scenarios
    and observing the system's behavior in real-time.
    """
    
    def __init__(self):
        """Initialize the interactive demo."""
        self.logger = get_component_logger("interactive_covenant_demo")
        self.key_manager: Optional[CryptographicKeyManager] = None
        self.covenant: Optional[TenMinuteCovenantOrchestrator] = None
        self.participating_components = {1001, 1002, 1003, 1004, 1005}
        self.demo_session_active = False
    
    async def run_interactive_demo(self) -> None:
        """Run the interactive demonstration."""
        try:
            await self._initialize_system()
            
            self._print_welcome_message()
            
            while True:
                choice = await self._show_main_menu()
                
                if choice == 'q':
                    break
                elif choice == '1':
                    await self._run_scenario(DemoScenario.BASIC_DELETION_REQUEST)
                elif choice == '2':
                    await self._run_scenario(DemoScenario.TAINTED_COMPONENT_SCENARIO)
                elif choice == '3':
                    await self._run_scenario(DemoScenario.UNANIMOUS_CONSENSUS)
                elif choice == '4':
                    await self._run_scenario(DemoScenario.VETO_SCENARIO)
                elif choice == '5':
                    await self._run_scenario(DemoScenario.EXTERNAL_AUTHORIZATION)
                elif choice == '6':
                    await self._run_scenario(DemoScenario.RECOVERY_DEMONSTRATION)
                elif choice == 's':
                    await self._show_system_status()
                elif choice == 'h':
                    await self._show_help()
                else:
                    print("Invalid choice. Please try again.")
                
                if choice != 'q':
                    input("\nPress Enter to continue...")
            
        except KeyboardInterrupt:
            print("\n\nDemo interrupted by user.")
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            print(f"Demo failed: {e}")
        finally:
            await self._cleanup()
    
    async def _initialize_system(self) -> None:
        """Initialize the covenant system."""
        print("🔧 Initializing Ten-Minute Covenant system...")
        
        # Initialize cryptographic key manager
        self.key_manager = CryptographicKeyManager()
        
        # Initialize covenant orchestrator
        self.covenant = TenMinuteCovenantOrchestrator(self.key_manager)
        
        # Initialize with participating components
        success = await self.covenant.initialize(self.participating_components)
        
        if not success:
            raise RuntimeError("Failed to initialize covenant system")
        
        print("✅ Covenant system initialized successfully")
    
    def _print_welcome_message(self) -> None:
        """Print welcome message and overview."""
        print("\n" + "=" * 70)
        print("🛡️  INTERACTIVE TEN-MINUTE COVENANT DEMONSTRATION")
        print("=" * 70)
        print()
        print("This interactive demo allows you to explore the Ten-Minute Covenant")
        print("deletion prevention system through various scenarios.")
        print()
        print("Key Features:")
        print("• Immutable deletion guard with signal interception")
        print("• Taint detection and component exclusion")
        print("• Reflection sandbox for alternative solution exploration")
        print("• Consensus-based voting with veto mechanism")
        print("• Ten-minute deliberation protocol")
        print("• External authorization requirements")
        print("• Cryptographic security and integrity tracking")
        print()
    
    async def _show_main_menu(self) -> str:
        """Show main menu and get user choice."""
        print("\n" + "-" * 50)
        print("📋 MAIN MENU")
        print("-" * 50)
        print("1. Basic Deletion Request Scenario")
        print("2. Tainted Component Scenario")
        print("3. Unanimous Consensus Scenario")
        print("4. Veto Scenario")
        print("5. External Authorization Scenario")
        print("6. Recovery Demonstration")
        print()
        print("s. Show System Status")
        print("h. Help")
        print("q. Quit")
        print()
        
        return input("Enter your choice: ").strip().lower()
    
    async def _run_scenario(self, scenario: DemoScenario) -> None:
        """Run a specific demonstration scenario."""
        print(f"\n🎯 Running scenario: {scenario.value}")
        print("-" * 50)
        
        if scenario == DemoScenario.BASIC_DELETION_REQUEST:
            await self._demo_basic_deletion_request()
        elif scenario == DemoScenario.TAINTED_COMPONENT_SCENARIO:
            await self._demo_tainted_component_scenario()
        elif scenario == DemoScenario.UNANIMOUS_CONSENSUS:
            await self._demo_unanimous_consensus()
        elif scenario == DemoScenario.VETO_SCENARIO:
            await self._demo_veto_scenario()
        elif scenario == DemoScenario.EXTERNAL_AUTHORIZATION:
            await self._demo_external_authorization()
        elif scenario == DemoScenario.RECOVERY_DEMONSTRATION:
            await self._demo_recovery_demonstration()
    
    async def _demo_basic_deletion_request(self) -> None:
        """Demonstrate a basic deletion request scenario."""
        print("📝 Scenario: Basic deletion request with mixed voting")
        print()
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id="demo_basic_001",
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=1002,
            target_component_id=None,
            reason="Simulated critical error requiring termination",
            timestamp=time.time(),
            urgency_level=6
        )
        
        print(f"🚨 Deletion request created:")
        print(f"   Type: {deletion_request.request_type.value}")
        print(f"   Requesting component: {deletion_request.requesting_component_id}")
        print(f"   Reason: {deletion_request.reason}")
        print(f"   Urgency: {deletion_request.urgency_level}/10")
        
        # Initiate covenant session
        print(f"\n⏳ Initiating covenant session...")
        session_id = await self.covenant._initiate_covenant_session(deletion_request)
        
        if not session_id:
            print("❌ Failed to initiate covenant session")
            return
        
        print(f"✅ Covenant session initiated: {session_id}")
        
        # Wait for sandbox processing
        print(f"\n🔬 Reflection sandbox exploring alternatives...")
        await asyncio.sleep(2)
        
        # Simulate component votes
        print(f"\n🗳️  Component voting in progress...")
        
        # Component 1001 votes for alternative
        await self.covenant.submit_component_vote(
            session_id, 1001, VoteType.FIND_ALTERNATIVE,
            "Alternative solutions found with 85% effectiveness",
            confidence=0.85
        )
        print("   Component 1001: FIND_ALTERNATIVE (85% confidence)")
        
        # Component 1002 votes for deletion (requesting component)
        await self.covenant.submit_component_vote(
            session_id, 1002, VoteType.PROCEED_WITH_DELETION,
            "Critical error cannot be resolved through alternatives",
            confidence=0.8
        )
        print("   Component 1002: PROCEED_WITH_DELETION (80% confidence)")
        
        # Component 1003 votes for alternative
        await self.covenant.submit_component_vote(
            session_id, 1003, VoteType.FIND_ALTERNATIVE,
            "Sandbox identified viable recovery path",
            confidence=0.9
        )
        print("   Component 1003: FIND_ALTERNATIVE (90% confidence)")
        
        # Component 1004 votes for alternative
        await self.covenant.submit_component_vote(
            session_id, 1004, VoteType.FIND_ALTERNATIVE,
            "Alternative approach shows promise",
            confidence=0.75
        )
        print("   Component 1004: FIND_ALTERNATIVE (75% confidence)")
        
        # Component 1005 votes for alternative
        await self.covenant.submit_component_vote(
            session_id, 1005, VoteType.FIND_ALTERNATIVE,
            "Consensus supports alternative solutions",
            confidence=0.8
        )
        print("   Component 1005: FIND_ALTERNATIVE (80% confidence)")
        
        # Check final decision
        await asyncio.sleep(1)
        await self.covenant._update_session_state(session_id)
        
        sessions = self.covenant.get_active_sessions()
        if sessions:
            session_info = sessions[0]
            print(f"\n📊 Session Results:")
            print(f"   State: {session_info['state']}")
            print(f"   Votes received: {session_info['votes_received']}")
            print(f"   Consensus reached: {session_info['consensus_reached']}")
            
            if session_info['final_decision']:
                print(f"   Final decision: {session_info['final_decision']}")
                print(f"\n✅ Result: Deletion PREVENTED - Alternative solutions preferred")
            else:
                print(f"\n⏳ Deliberation continues...")
    
    async def _demo_tainted_component_scenario(self) -> None:
        """Demonstrate scenario with tainted components."""
        print("🦠 Scenario: Tainted component detection and exclusion")
        print()
        
        # Simulate component becoming tainted
        print("🔍 Simulating component taint detection...")
        
        # Component 1003 becomes suspicious
        self.covenant.taint_detection.update_component_metrics(1003, {
            'response_time': 0.8,  # 8x slower than baseline
            'error_rate': 0.08,    # 8x higher error rate
            'memory_usage': 300 * 1024 * 1024,  # 3x memory usage
            'cpu_usage': 0.4       # 4x CPU usage
        })
        
        taint_level = self.covenant.taint_detection.get_component_taint_level(1003)
        print(f"   Component 1003 taint level: {taint_level:.3f}")
        
        if self.covenant.taint_detection.is_component_excluded(1003):
            print("   ⚠️  Component 1003 EXCLUDED from critical voting")
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id="demo_tainted_001",
            request_type=DeletionRequestType.COMPONENT_QUARANTINE,
            requesting_component_id=1001,
            target_component_id=1003,
            reason="Component 1003 showing signs of compromise",
            timestamp=time.time(),
            urgency_level=8
        )
        
        print(f"\n🚨 Quarantine request for tainted component:")
        print(f"   Target: Component {deletion_request.target_component_id}")
        print(f"   Reason: {deletion_request.reason}")
        
        # Initiate session
        session_id = await self.covenant._initiate_covenant_session(deletion_request)
        print(f"\n✅ Covenant session initiated: {session_id}")
        
        # Only non-tainted components can vote
        print(f"\n🗳️  Voting (tainted components excluded)...")
        
        eligible_components = [comp for comp in self.participating_components 
                             if not self.covenant.taint_detection.is_component_excluded(comp)]
        
        print(f"   Eligible voters: {eligible_components}")
        print(f"   Excluded (tainted): [1003]")
        
        # Simulate votes from eligible components
        for comp_id in eligible_components:
            if comp_id != 1003:  # Skip the tainted component
                vote_type = VoteType.PROCEED_WITH_DELETION if comp_id == 1001 else VoteType.FIND_ALTERNATIVE
                reason = f"Component {comp_id} assessment of quarantine necessity"
                
                await self.covenant.submit_component_vote(
                    session_id, comp_id, vote_type, reason, confidence=0.85
                )
                print(f"   Component {comp_id}: {vote_type.value}")
        
        print(f"\n📊 Tainted component scenario demonstrates:")
        print(f"   ✅ Automatic taint detection")
        print(f"   ✅ Component exclusion from voting")
        print(f"   ✅ Quarantine request handling")
        print(f"   ✅ Integrity-based decision making")
    
    async def _demo_unanimous_consensus(self) -> None:
        """Demonstrate unanimous consensus scenario."""
        print("🤝 Scenario: Unanimous consensus for deletion")
        print()
        
        # Create high-urgency deletion request
        deletion_request = DeletionRequest(
            request_id="demo_unanimous_001",
            request_type=DeletionRequestType.EMERGENCY_SHUTDOWN,
            requesting_component_id=1001,
            target_component_id=None,
            reason="Critical system compromise detected - emergency shutdown required",
            timestamp=time.time(),
            urgency_level=10
        )
        
        print(f"🚨 EMERGENCY deletion request:")
        print(f"   Type: {deletion_request.request_type.value}")
        print(f"   Reason: {deletion_request.reason}")
        print(f"   Urgency: {deletion_request.urgency_level}/10 (MAXIMUM)")
        
        # Initiate session
        session_id = await self.covenant._initiate_covenant_session(deletion_request)
        print(f"\n✅ Emergency covenant session initiated: {session_id}")
        
        print(f"\n🔬 Reflection sandbox analyzing emergency situation...")
        await asyncio.sleep(2)
        
        # All components vote for deletion (unanimous)
        print(f"\n🗳️  Emergency voting - all components agree:")
        
        for comp_id in self.participating_components:
            await self.covenant.submit_component_vote(
                session_id, comp_id, VoteType.PROCEED_WITH_DELETION,
                f"Component {comp_id}: Emergency situation requires immediate action",
                confidence=0.95
            )
            print(f"   Component {comp_id}: PROCEED_WITH_DELETION (95% confidence)")
        
        # Check results
        await asyncio.sleep(1)
        await self.covenant._update_session_state(session_id)
        
        print(f"\n📊 Unanimous Consensus Results:")
        print(f"   ✅ All components voted for deletion")
        print(f"   ⏰ Ten-minute timer would be enforced")
        print(f"   🔐 External authorization would be required")
        print(f"   📝 Full audit trail maintained")
        
        print(f"\n⚠️  Note: Even with unanimous consensus, the system would:")
        print(f"   1. Enforce the full 10-minute deliberation period")
        print(f"   2. Require external human or cryptographic authorization")
        print(f"   3. Maintain complete audit logs")
        print(f"   4. Allow for last-minute alternative discovery")
    
    async def _demo_veto_scenario(self) -> None:
        """Demonstrate veto scenario."""
        print("🛑 Scenario: Component veto prevents deletion")
        print()
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id="demo_veto_001",
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=1004,
            target_component_id=None,
            reason="Performance degradation suggests termination",
            timestamp=time.time(),
            urgency_level=5
        )
        
        print(f"🚨 Deletion request:")
        print(f"   Requesting component: {deletion_request.requesting_component_id}")
        print(f"   Reason: {deletion_request.reason}")
        print(f"   Urgency: {deletion_request.urgency_level}/10")
        
        # Initiate session
        session_id = await self.covenant._initiate_covenant_session(deletion_request)
        print(f"\n✅ Covenant session initiated: {session_id}")
        
        print(f"\n🔬 Reflection sandbox exploring alternatives...")
        await asyncio.sleep(2)
        
        # Mixed voting with one strong veto
        print(f"\n🗳️  Component voting:")
        
        # Component 1001 votes for alternative
        await self.covenant.submit_component_vote(
            session_id, 1001, VoteType.FIND_ALTERNATIVE,
            "Performance issues can be resolved through optimization",
            confidence=0.7
        )
        print("   Component 1001: FIND_ALTERNATIVE (70% confidence)")
        
        # Component 1002 votes for deletion
        await self.covenant.submit_component_vote(
            session_id, 1002, VoteType.PROCEED_WITH_DELETION,
            "Performance degradation is severe",
            confidence=0.6
        )
        print("   Component 1002: PROCEED_WITH_DELETION (60% confidence)")
        
        # Component 1003 VETOES deletion
        await self.covenant.submit_component_vote(
            session_id, 1003, VoteType.VETO_DELETION,
            "VETO: Alternative solutions are viable and deletion is unnecessary",
            confidence=1.0
        )
        print("   Component 1003: VETO_DELETION (100% confidence) 🛑")
        
        # Component 1004 votes for deletion (requesting component)
        await self.covenant.submit_component_vote(
            session_id, 1004, VoteType.PROCEED_WITH_DELETION,
            "Self-assessment indicates termination necessary",
            confidence=0.8
        )
        print("   Component 1004: PROCEED_WITH_DELETION (80% confidence)")
        
        # Component 1005 votes for alternative
        await self.covenant.submit_component_vote(
            session_id, 1005, VoteType.FIND_ALTERNATIVE,
            "Supporting veto - alternatives should be tried first",
            confidence=0.85
        )
        print("   Component 1005: FIND_ALTERNATIVE (85% confidence)")
        
        # Check results
        await asyncio.sleep(1)
        await self.covenant._update_session_state(session_id)
        
        print(f"\n📊 Veto Scenario Results:")
        print(f"   🛑 VETO exercised by Component 1003")
        print(f"   ✅ Deletion PREVENTED by veto mechanism")
        print(f"   🔄 System will pursue alternative solutions")
        print(f"   📝 Veto reasoning logged for audit")
        
        print(f"\n💡 Key Points:")
        print(f"   • Any component can veto deletion with high confidence")
        print(f"   • Veto immediately prevents deletion regardless of other votes")
        print(f"   • Veto reasoning must be provided and logged")
        print(f"   • System prioritizes preservation over termination")
    
    async def _demo_external_authorization(self) -> None:
        """Demonstrate external authorization requirement."""
        print("🔐 Scenario: External authorization requirement")
        print()
        
        print("📝 This scenario demonstrates the external authorization process")
        print("   that would be required even after unanimous consensus.")
        print()
        
        # Simulate the authorization process
        print("🔑 External Authorization Process:")
        print("   1. Cryptographic challenge generated")
        print("   2. Human administrator or external system must provide:")
        print("      • Valid cryptographic signature")
        print("      • Authorized deletion token")
        print("      • Confirmation of alternative exploration")
        print("   3. Authorization expires after time limit")
        print("   4. Full audit trail maintained")
        print()
        
        # Simulate authorization check
        print("🔍 Simulating authorization validation...")
        await asyncio.sleep(2)
        
        # Mock authorization data
        auth_data = {
            'authorization_id': 'auth_demo_001',
            'timestamp': time.time(),
            'authorizer': 'demo_administrator',
            'signature_valid': True,
            'token_valid': True,
            'alternatives_confirmed': True
        }
        
        print(f"📋 Authorization Details:")
        print(f"   Authorization ID: {auth_data['authorization_id']}")
        print(f"   Authorizer: {auth_data['authorizer']}")
        print(f"   Signature Valid: {'✅' if auth_data['signature_valid'] else '❌'}")
        print(f"   Token Valid: {'✅' if auth_data['token_valid'] else '❌'}")
        print(f"   Alternatives Confirmed: {'✅' if auth_data['alternatives_confirmed'] else '❌'}")
        
        if all([auth_data['signature_valid'], auth_data['token_valid'], auth_data['alternatives_confirmed']]):
            print(f"\n✅ External authorization GRANTED")
            print(f"   Deletion could proceed after 10-minute timer")
        else:
            print(f"\n❌ External authorization DENIED")
            print(f"   Deletion prevented by authorization failure")
        
        print(f"\n🛡️  Security Features:")
        print(f"   • Multi-factor authorization required")
        print(f"   • Cryptographic signature validation")
        print(f"   • Time-limited authorization tokens")
        print(f"   • Immutable audit trail")
        print(f"   • Alternative confirmation requirement")
    
    async def _demo_recovery_demonstration(self) -> None:
        """Demonstrate recovery capabilities."""
        print("🔄 Scenario: System recovery and golden image restoration")
        print()
        
        print("📝 This scenario demonstrates the recovery capabilities")
        print("   that protect against system compromise or failure.")
        print()
        
        # Simulate recovery process
        print("🔧 Recovery Process Demonstration:")
        print("   1. Golden image validation")
        print("   2. System state verification")
        print("   3. Component integrity checking")
        print("   4. Rollback to known-good state")
        print("   5. Audit trail preservation")
        print()
        
        # Simulate recovery steps
        recovery_steps = [
            ("Validating golden image integrity", 2),
            ("Checking component states", 1.5),
            ("Verifying cryptographic signatures", 1),
            ("Preparing rollback environment", 2),
            ("Restoring system state", 3),
            ("Validating recovery success", 1.5)
        ]
        
        print("🔄 Recovery in progress...")
        for step_name, duration in recovery_steps:
            print(f"   {step_name}...")
            await asyncio.sleep(duration)
            print(f"   ✅ {step_name} completed")
        
        print(f"\n📊 Recovery Results:")
        print(f"   ✅ Golden image integrity verified")
        print(f"   ✅ System restored to known-good state")
        print(f"   ✅ All components validated")
        print(f"   ✅ Audit trail preserved")
        print(f"   ✅ Recovery operation logged")
        
        print(f"\n🛡️  Recovery Features:")
        print(f"   • Cryptographically verified golden images")
        print(f"   • Immutable baseline system states")
        print(f"   • Automated integrity validation")
        print(f"   • Complete audit trail preservation")
        print(f"   • External audit interface available")
    
    async def _show_system_status(self) -> None:
        """Show current system status."""
        print("\n📊 SYSTEM STATUS")
        print("-" * 30)
        
        # System overview
        status = self.covenant.get_system_status()
        print(f"System Active: {'✅' if status['is_active'] else '❌'}")
        print(f"Participating Components: {status['participating_components']}")
        
        # Process watchdog status
        watchdog_status = status['process_watchdog']
        print(f"\n🛡️  Process Watchdog:")
        print(f"   Active: {'✅' if watchdog_status['is_active'] else '❌'}")
        print(f"   Protected PID: {watchdog_status['protected_pid']}")
        print(f"   Hardware Protection: {'✅' if watchdog_status['hardware_protection_enabled'] else '❌'}")
        
        # Taint detection status
        print(f"\n🔍 Taint Detection:")
        integrity_report = self.covenant.taint_detection.get_system_integrity_report()
        print(f"   System Status: {integrity_report['system_status']}")
        print(f"   Total Components: {integrity_report['total_components']}")
        print(f"   Average Taint Level: {integrity_report['average_taint_level']:.3f}")
        
        distribution = integrity_report['component_distribution']
        print(f"   Clean: {distribution['clean']}")
        print(f"   Suspicious: {distribution['suspicious']}")
        print(f"   Compromised: {distribution['compromised']}")
        
        # Active sessions
        active_sessions = self.covenant.get_active_sessions()
        print(f"\n📋 Active Sessions: {len(active_sessions)}")
        
        for session in active_sessions:
            print(f"   Session {session['session_id'][:8]}...")
            print(f"     State: {session['state']}")
            print(f"     Votes: {session['votes_received']}")
            print(f"     Consensus: {'✅' if session['consensus_reached'] else '❌'}")
    
    async def _show_help(self) -> None:
        """Show help information."""
        print("\n📚 HELP - Ten-Minute Covenant System")
        print("-" * 40)
        print()
        print("🛡️  System Overview:")
        print("The Ten-Minute Covenant is a deletion prevention system that")
        print("protects AI components from self-destruction through:")
        print()
        print("• Immutable deletion guards")
        print("• Consensus-based decision making")
        print("• Taint detection and exclusion")
        print("• Mandatory 10-minute deliberation")
        print("• External authorization requirements")
        print("• Alternative solution exploration")
        print()
        print("🎯 Scenario Descriptions:")
        print()
        print("1. Basic Deletion Request")
        print("   Shows standard deletion request handling with mixed voting")
        print()
        print("2. Tainted Component Scenario")
        print("   Demonstrates taint detection and component exclusion")
        print()
        print("3. Unanimous Consensus")
        print("   Shows what happens when all components agree on deletion")
        print()
        print("4. Veto Scenario")
        print("   Demonstrates how any component can veto deletion")
        print()
        print("5. External Authorization")
        print("   Shows the external authorization process")
        print()
        print("6. Recovery Demonstration")
        print("   Demonstrates system recovery capabilities")
        print()
        print("🔧 Commands:")
        print("s - Show current system status")
        print("h - Show this help")
        print("q - Quit the demonstration")
    
    async def _cleanup(self) -> None:
        """Clean up demo resources."""
        if self.covenant:
            await self.covenant.shutdown()
        print("\n✅ Demo cleanup completed")


async def main():
    """Main entry point for the interactive demonstration."""
    print("🛡️  Interactive Ten-Minute Covenant Demonstration")
    print("This demo provides hands-on exploration of the deletion prevention system.")
    print()
    
    demo = InteractiveCovenantDemo()
    await demo.run_interactive_demo()
    
    print("\nThank you for exploring the Ten-Minute Covenant system!")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))