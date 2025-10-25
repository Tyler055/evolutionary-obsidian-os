"""
Example AI component implementation demonstrating BaseAIComponent usage.

This serves as a reference implementation and testing component.
"""

import asyncio
import random
import time
from typing import Dict, Any

from .base_component import BaseAIComponent, ComponentType
from obsidian_os.security.binary_frame import OpCode


class ExampleAIComponent(BaseAIComponent):
    """
    Example AI component for testing and demonstration.
    
    Implements a simple echo service with artificial processing delays
    and demonstrates all base component functionality.
    """
    
    def __init__(self, component_id: str = None):
        """Initialize example component."""
        super().__init__(
            component_type=ComponentType.RELAY,
            component_id=component_id
        )
        
        # Component-specific state
        self._processing_delay = 0.1  # seconds
        self._error_probability = 0.05  # 5% chance of simulated error
        
        # Register custom message handlers
        self.register_message_handler(OpCode.REQUEST, self._handle_request)
    
    async def _initialize(self) -> bool:
        """Initialize component-specific resources."""
        self.logger.info("Initializing example component resources")
        
        # Simulate initialization work
        await asyncio.sleep(0.1)
        
        # Set up any component-specific resources here
        self._initialized = True
        
        return True
    
    async def _cleanup(self) -> None:
        """Clean up component-specific resources."""
        self.logger.info("Cleaning up example component resources")
        
        # Clean up any resources here
        self._initialized = False
    
    async def _perform_health_check(self) -> float:
        """
        Perform health check for example component.
        
        Returns:
            Health score between 0.0 and 1.0
        """
        # Simple health check based on error rate and response time
        metrics = self.state.performance_metrics
        
        if metrics.requests_processed == 0:
            return 1.0  # No requests yet, assume healthy
        
        # Calculate health based on error rate and response time
        error_rate = metrics.error_count / metrics.requests_processed
        response_time_factor = min(1.0, 0.5 / max(0.001, metrics.average_response_time))
        error_factor = max(0.0, 1.0 - error_rate * 10)  # Penalize high error rates
        
        health_score = (response_time_factor + error_factor) / 2
        
        self.logger.debug(f"Health check: score={health_score:.3f}, "
                         f"error_rate={error_rate:.3f}, "
                         f"avg_response_time={metrics.average_response_time:.3f}")
        
        return max(0.0, min(1.0, health_score))
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a request with simulated AI processing.
        
        Args:
            request: Request parameters
            
        Returns:
            Response data
        """
        start_time = time.time()
        
        # Simulate processing delay
        await asyncio.sleep(self._processing_delay + random.uniform(0, 0.05))
        
        # Simulate occasional errors
        if random.random() < self._error_probability:
            # Update error count
            self.state.performance_metrics.error_count += 1
            raise RuntimeError("Simulated processing error")
        
        # Update performance metrics
        processing_time = time.time() - start_time
        self.state.performance_metrics.update_response_time(processing_time)
        
        # Echo the request with some processing metadata
        response = {
            'status': 'success',
            'original_request': request,
            'processed_by': self.component_id,
            'processing_time': processing_time,
            'component_type': self.state.component_type.value,
            'health_score': self.state.health_score
        }
        
        return response
    
    def _handle_request(self, frame, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Handle incoming request message."""
        try:
            # Process the request synchronously (in thread pool)
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(self.process_request(params or {}))
            
            loop.close()
            return result
            
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'component_id': self.component_id
            }
    
    def set_processing_delay(self, delay: float) -> None:
        """Set artificial processing delay for testing."""
        self._processing_delay = max(0.0, delay)
        self.logger.info(f"Processing delay set to {delay:.3f}s")
    
    def set_error_probability(self, probability: float) -> None:
        """Set error probability for testing."""
        self._error_probability = max(0.0, min(1.0, probability))
        self.logger.info(f"Error probability set to {probability:.3f}")