"""
Demonstration script for the base AI component architecture.

Shows component lifecycle, communication, and taint detection in action.
"""

import asyncio
import time
from typing import Dict, Any

from .example_component import ExampleAIComponent
from obsidian_os.security.binary_frame import OpCode, FrameFlags
from obsidian_os.utils.logging import setup_logging


async def demonstrate_component_lifecycle():
    """Demonstrate basic component lifecycle operations."""
    print("\n=== Component Lifecycle Demo ===")
    
    # Create components
    component1 = ExampleAIComponent("demo-component-1")
    component2 = ExampleAIComponent("demo-component-2")
    
    # Start components
    print("Starting components...")
    success1 = await component1.startup()
    success2 = await component2.startup()
    
    print(f"Component 1 startup: {'SUCCESS' if success1 else 'FAILED'}")
    print(f"Component 2 startup: {'SUCCESS' if success2 else 'FAILED'}")
    
    # Check health status
    health1 = component1.get_health_status()
    health2 = component2.get_health_status()
    
    print(f"\nComponent 1 health: {health1['is_healthy']} (score: {health1['health_score']:.3f})")
    print(f"Component 2 health: {health2['is_healthy']} (score: {health2['health_score']:.3f})")
    
    # Shutdown components
    print("\nShutting down components...")
    await component1.shutdown()
    await component2.shutdown()
    
    print("Lifecycle demo complete")


async def demonstrate_inter_component_communication():
    """Demonstrate communication between components."""
    print("\n=== Inter-Component Communication Demo ===")
    
    # Create and start components
    sender = ExampleAIComponent("sender")
    receiver = ExampleAIComponent("receiver")
    
    await sender.startup()
    await receiver.startup()
    
    # Set up communication channel
    sender.add_communication_channel("receiver", receiver)
    
    # Send ping message
    print("Sending PING message...")
    response = await sender.send_message(receiver, OpCode.PING)
    
    if response:
        print(f"Received PONG response: {response}")
    else:
        print("No response received")
    
    # Send request message
    print("\nSending REQUEST message...")
    request_params = {"action": "process", "data": "test data"}
    response = await sender.send_message(
        receiver, 
        OpCode.REQUEST, 
        request_params,
        priority=FrameFlags.PRIORITY_HIGH
    )
    
    if response:
        print(f"Request processed successfully")
    else:
        print("Request failed")
    
    # Check performance metrics
    sender_health = sender.get_health_status()
    receiver_health = receiver.get_health_status()
    
    print(f"\nSender processed {sender_health['performance']['requests_processed']} requests")
    print(f"Receiver processed {receiver_health['performance']['requests_processed']} requests")
    
    # Cleanup
    await sender.shutdown()
    await receiver.shutdown()
    
    print("Communication demo complete")


async def demonstrate_taint_detection():
    """Demonstrate taint detection and anomaly handling."""
    print("\n=== Taint Detection Demo ===")
    
    # Create component
    component = ExampleAIComponent("taint-test")
    await component.startup()
    
    print(f"Initial taint level: {component.state.taint_level.name}")
    
    # Simulate some normal processing to establish baseline
    print("Establishing baseline metrics...")
    for i in range(10):
        try:
            await component.process_request({"iteration": i})
        except Exception:
            pass
        await asyncio.sleep(0.01)
    
    # Force baseline establishment
    component.detect_anomalies()  # This will set the baseline
    
    baseline_metrics = component.state.performance_metrics
    print(f"Baseline established: {baseline_metrics.requests_processed} requests, "
          f"avg response time: {baseline_metrics.average_response_time:.3f}s")
    
    # Simulate anomalous behavior (high error rate)
    print("\nSimulating anomalous behavior...")
    component.set_error_probability(0.8)  # 80% error rate
    component.set_processing_delay(0.5)   # Slow processing
    
    # Process requests that will trigger anomalies
    for i in range(5):
        try:
            await component.process_request({"anomaly_test": i})
        except Exception:
            pass  # Expected errors
        await asyncio.sleep(0.01)
    
    # Check if anomalies were detected
    component.detect_anomalies()
    
    print(f"Taint level after anomalies: {component.state.taint_level.name}")
    print(f"Health score: {component.state.health_score:.3f}")
    print(f"Is healthy: {component.state.is_healthy()}")
    
    # Cleanup
    await component.shutdown()
    
    print("Taint detection demo complete")


async def main():
    """Run all demonstrations."""
    print("ObsidianOS Base AI Component Architecture Demo")
    print("=" * 50)
    
    # Setup logging
    setup_logging()
    
    # Run demonstrations
    await demonstrate_component_lifecycle()
    await demonstrate_inter_component_communication()
    await demonstrate_taint_detection()
    
    print("\n" + "=" * 50)
    print("All demonstrations complete!")


if __name__ == "__main__":
    asyncio.run(main())