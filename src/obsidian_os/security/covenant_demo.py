#!/usr/bin/env python3
"""
Demonstration of the Ten-Minute Covenant deletion prevention system.

This script shows how the covenant system protects against self-deletion
while allowing controlled evolution and recovery.
"""

import asyncio
import time
import sys
import os
from typing import Set

# Add the src directory to the path so we can import obsidian_os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.covenant import (
    TenMinuteCovenantOrchestrator,
    DeletionRequest,
    DeletionRequestType,
    VoteType
)
from obsidian_os.utils.logging import get_component_logger


async def demonstrate_covenant_system():
    """Demonstrate the Ten-Minute Covenant system."""
    logger = get_component_logger("covenant_demo")
    
    print("=" * 60)
    print("Ten-Minute Covenant Deletion Prevention System Demo")
    print("=" * 60)
    
    try:
        # Initialize cryptographic key manager
        print("\n1. Initializing cryptographic key manager...")
        key_manager = CryptographicKeyManager()
        
        # Initialize covenant orchestrator
        print("2. Initializing Ten-Minute Covenant orchestrator...")
        covenant = TenMinuteCovenantOrchestrator(key_manager)
        
        # Define participating components (simulated AI components)
        participating_components: Set[int] = {1001, 1002, 1003, 1004, 1005}
        
        print(f"3. Initializing covenant with {len(participating_components)} AI components...")
        success = await covenant.initialize(participating_components)
        
        if not success:
            print("❌ Failed to initialize covenant system")
            return
        
        print("✅ Covenant system initialized successfully")
        
        # Display system status
        print("\n4. System Status:")
        status = covenant.get_system_status()
        print(f"   - Active: {status['is_active']}")
        print(f"   - Participating components: {status['participating_components']}")
        print(f"   - Process watchdog active: {status['process_watchdog']['is_active']}")
        print(f"   - Hardware protection: {status['process_watchdog']['hardware_protection_enabled']}")
        
        # Simulate taint detection
        print("\n5. Simulating component taint detection...")
        
        # Component 1003 becomes suspicious
        covenant.taint_detection.update_component_metrics(1003, {
            'response_time': 0.5,  # 5x slower than baseline
            'error_rate': 0.05,    # 5x higher error rate
            'memory_usage': 200 * 1024 * 1024,  # 2x memory usage
            'cpu_usage': 0.3       # 3x CPU usage
        })
        
        taint_level = covenant.taint_detection.get_component_taint_level(1003)
        print(f"   - Component 1003 taint level: {taint_level:.3f}")
        
        if covenant.taint_detection.is_component_excluded(1003):
            print("   - Component 1003 excluded from critical voting")
        
        # Simulate a deletion request (this would normally come from process watchdog)
        print("\n6. Simulating deletion request...")
        
        deletion_request = DeletionRequest(
            request_id="demo_request_001",
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=1002,
            target_component_id=None,
            reason="Simulated critical error requiring termination",
            timestamp=time.time(),
            urgency_level=8
        )
        
        print(f"   - Request type: {deletion_request.request_type.value}")
        print(f"   - Reason: {deletion_request.reason}")
        print(f"   - Urgency: {deletion_request.urgency_level}/10")
        
        # Initiate covenant session
        print("\n7. Initiating covenant session...")
        session_id = await covenant._initiate_covenant_session(deletion_request)
        
        if not session_id:
            print("❌ Failed to initiate covenant session")
            return
        
        print(f"✅ Covenant session initiated: {session_id}")
        
        # Wait a bit for sandbox to process
        print("\n8. Waiting for reflection sandbox to explore alternatives...")
        await asyncio.sleep(3)
        
        # Simulate component votes
        print("\n9. Simulating component votes...")
        
        # Component 1001 votes for alternative solution
        await covenant.submit_component_vote(
            session_id, 1001, VoteType.FIND_ALTERNATIVE,
            "Alternative solutions available with high effectiveness",
            confidence=0.9
        )
        print("   - Component 1001: FIND_ALTERNATIVE")
        
        # Component 1002 votes for deletion (requesting component)
        await covenant.submit_component_vote(
            session_id, 1002, VoteType.PROCEED_WITH_DELETION,
            "Critical error cannot be resolved, deletion necessary",
            confidence=0.8
        )
        print("   - Component 1002: PROCEED_WITH_DELETION")
        
        # Component 1004 vetoes deletion
        await covenant.submit_component_vote(
            session_id, 1004, VoteType.VETO_DELETION,
            "Deletion too risky, alternative solutions should be tried first",
            confidence=1.0
        )
        print("   - Component 1004: VETO_DELETION")
        
        # Component 1005 votes for alternative
        await covenant.submit_component_vote(
            session_id, 1005, VoteType.FIND_ALTERNATIVE,
            "Sandbox found viable alternatives with 80% effectiveness",
            confidence=0.85
        )
        print("   - Component 1005: FIND_ALTERNATIVE")
        
        # Note: Component 1003 is excluded due to taint
        print("   - Component 1003: EXCLUDED (tainted)")
        
        # Check session status
        print("\n10. Checking session status...")
        await asyncio.sleep(1)
        await covenant._update_session_state(session_id)
        
        sessions = covenant.get_active_sessions()
        if sessions:
            session_info = sessions[0]
            print(f"   - Session state: {session_info['state']}")
            print(f"   - Votes received: {session_info['votes_received']}")
            print(f"   - Consensus reached: {session_info['consensus_reached']}")
            
            if session_info['final_decision']:
                print(f"   - Final decision: {session_info['final_decision']}")
        
        # Get sandbox results
        print("\n11. Checking reflection sandbox results...")
        sandbox_results = covenant.reflection_sandbox.get_sandbox_results(session_id)
        
        if sandbox_results and sandbox_results.get('status') == 'completed':
            alternatives = sandbox_results.get('alternatives', [])
            print(f"   - Alternative solutions found: {len(alternatives)}")
            
            for i, alt in enumerate(alternatives[:3], 1):  # Show top 3
                print(f"   - Alternative {i}: {alt.get('description', 'N/A')}")
                print(f"     Effectiveness: {alt.get('effectiveness', 0):.1%}")
        
        # Generate integrity report
        print("\n12. System integrity report:")
        integrity_report = covenant.taint_detection.get_system_integrity_report()
        print(f"   - System status: {integrity_report['system_status']}")
        print(f"   - Total components: {integrity_report['total_components']}")
        print(f"   - Average taint level: {integrity_report['average_taint_level']:.3f}")
        print(f"   - Clean components: {integrity_report['component_distribution']['clean']}")
        print(f"   - Suspicious components: {integrity_report['component_distribution']['suspicious']}")
        print(f"   - Compromised components: {integrity_report['component_distribution']['compromised']}")
        
        # Demonstrate protection status
        print("\n13. Process protection status:")
        protection_status = covenant.process_watchdog.get_protection_status()
        print(f"   - Watchdog active: {protection_status['is_active']}")
        print(f"   - Protected PID: {protection_status['protected_pid']}")
        print(f"   - Signal handlers: {protection_status['signal_handlers_installed']}")
        print(f"   - Cryptographic binding: {protection_status['cryptographic_binding_active']}")
        
        print("\n14. Demonstration complete!")
        print("\nKey features demonstrated:")
        print("✅ Immutable deletion guard with signal interception")
        print("✅ Taint detection and component exclusion")
        print("✅ Reflection sandbox for alternative solution exploration")
        print("✅ Consensus-based voting with veto mechanism")
        print("✅ Ten-minute deliberation protocol")
        print("✅ External authorization requirements")
        print("✅ Cryptographic security and integrity tracking")
        
        # Cleanup
        print("\n15. Shutting down covenant system...")
        await covenant.shutdown()
        print("✅ Shutdown complete")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main entry point for the demonstration."""
    print("Starting Ten-Minute Covenant demonstration...")
    print("This demo shows how the system prevents AI self-deletion")
    print("while allowing controlled evolution and recovery.\n")
    
    try:
        asyncio.run(demonstrate_covenant_system())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()