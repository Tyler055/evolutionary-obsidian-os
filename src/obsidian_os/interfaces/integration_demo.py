"""
Integration demo for Persona interface and relay network.

Demonstrates the complete flow from natural language input through
the relay network to cached responses.
"""

import asyncio
import time
from typing import Dict, Any

from obsidian_os.interfaces.persona import Persona
from obsidian_os.interfaces.relay_network import RelayNetwork, NodeSpecialization
from obsidian_os.utils.caching import MultiTierCacheSystem
from obsidian_os.utils.logging import get_component_logger


async def demo_persona_relay_integration():
    """Demonstrate Persona and relay network integration."""
    logger = get_component_logger("integration_demo")
    
    try:
        # Initialize components
        logger.info("Initializing Persona interface...")
        persona = Persona()
        await persona.startup()
        
        logger.info("Initializing relay network...")
        relay_network = RelayNetwork()
        await relay_network.initialize()
        
        logger.info("Initializing multi-tier cache system...")
        cache_system = MultiTierCacheSystem()
        
        # Connect Persona to relay network
        for spec, node in relay_network.nodes.items():
            persona.add_relay_channel(f"relay_{spec.value}", node)
        
        # Test user interactions
        test_requests = [
            {
                'input': 'Hello, how can you help me today?',
                'session_id': 'demo_session_1',
                'user_id': 'demo_user'
            },
            {
                'input': 'What is the weather like?',
                'session_id': 'demo_session_1',
                'user_id': 'demo_user'
            },
            {
                'input': 'Create a new document for me',
                'session_id': 'demo_session_1',
                'user_id': 'demo_user'
            }
        ]
        
        logger.info("Processing test requests...")
        
        for i, request in enumerate(test_requests, 1):
            logger.info(f"Processing request {i}: {request['input']}")
            
            start_time = time.time()
            response = await persona.process_request(request)
            processing_time = time.time() - start_time
            
            logger.info(f"Response {i}: {response.get('response', 'No response')}")
            logger.info(f"Processing time: {processing_time:.3f}s")
            
            # Cache the interaction
            cache_key = f"interaction_{request['session_id']}_{i}"
            await cache_system.put(cache_key, response, request['session_id'])
            
            # Small delay between requests
            await asyncio.sleep(0.5)
        
        # Test cache retrieval
        logger.info("Testing cache retrieval...")
        cached_response = await cache_system.get("interaction_demo_session_1_1", "demo_session_1")
        if cached_response:
            logger.info("Successfully retrieved cached response")
        else:
            logger.warning("Failed to retrieve cached response")
        
        # Display statistics
        logger.info("=== Component Statistics ===")
        
        # Persona statistics
        persona_health = persona.get_health_status()
        logger.info(f"Persona health score: {persona_health['health_score']:.2f}")
        logger.info(f"Persona requests processed: {persona_health['performance']['requests_processed']}")
        
        # Relay network statistics
        network_status = relay_network.get_network_status()
        logger.info(f"Relay network active nodes: {network_status['active_nodes']}")
        logger.info(f"Network routing efficiency: {network_status['metrics']['routing_efficiency']:.2f}")
        
        # Cache statistics
        cache_stats = cache_system.get_system_statistics()
        logger.info(f"L0 cache hit rate: {cache_stats['l0_cache']['statistics']['hit_rate']:.2f}")
        logger.info(f"L1 cache entries: {cache_stats['l1_cache']['entries']}")
        
        # Node-specific statistics
        for spec in NodeSpecialization:
            node = relay_network.get_node(spec)
            if node:
                node_stats = node.get_node_statistics()
                logger.info(f"{spec.value} node - Models: {node_stats['micro_models']}, "
                          f"Sessions: {node_stats['active_sessions']}")
        
        logger.info("Integration demo completed successfully!")
        
    except Exception as e:
        logger.error(f"Integration demo failed: {e}")
        raise
    
    finally:
        # Cleanup
        logger.info("Cleaning up components...")
        
        try:
            await persona.shutdown()
            await relay_network.shutdown()
            await cache_system.cleanup()
        except Exception as e:
            logger.error(f"Cleanup error: {e}")


async def demo_caching_performance():
    """Demonstrate caching system performance."""
    logger = get_component_logger("cache_demo")
    
    cache_system = MultiTierCacheSystem()
    
    # Test data
    test_data = {
        f"key_{i}": f"value_{i}" * 100  # Create some substantial data
        for i in range(100)
    }
    
    logger.info("Testing cache performance...")
    
    # Test puts
    start_time = time.time()
    for key, value in test_data.items():
        await cache_system.put(key, value, "test_session")
    put_time = time.time() - start_time
    
    logger.info(f"Put 100 items in {put_time:.3f}s ({100/put_time:.1f} ops/sec)")
    
    # Test gets (should hit L1 cache)
    start_time = time.time()
    hit_count = 0
    for key in test_data.keys():
        result = await cache_system.get(key, "test_session")
        if result is not None:
            hit_count += 1
    get_time = time.time() - start_time
    
    logger.info(f"Got {hit_count}/100 items in {get_time:.3f}s ({100/get_time:.1f} ops/sec)")
    
    # Display cache statistics
    stats = cache_system.get_system_statistics()
    logger.info(f"L1 hit rate: {stats['l1_cache']['statistics']['hit_rate']:.2f}")
    logger.info(f"L1 entries: {stats['l1_cache']['entries']}")


if __name__ == "__main__":
    # Run the integration demo
    asyncio.run(demo_persona_relay_integration())
    
    print("\n" + "="*50 + "\n")
    
    # Run the caching performance demo
    asyncio.run(demo_caching_performance())