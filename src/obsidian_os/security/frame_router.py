"""
Frame routing and addressing system for ObsidianOS inter-component communication.

Provides routing capabilities for binary frames between AI components with
support for direct routing, broadcast, and priority handling.
"""

import asyncio
import time
from typing import Dict, List, Set, Optional, Callable, Awaitable
from enum import IntEnum
from dataclasses import dataclass, field
from collections import defaultdict, deque

from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class ComponentType(IntEnum):
    """AI component types for routing."""
    PERSONA = 0x0001
    SUPER_AI_ALPHA = 0x0002
    SUPER_AI_OMEGA = 0x0003
    BRIDGER_NODE_1 = 0x0010
    BRIDGER_NODE_2 = 0x0011
    BRIDGER_NODE_3 = 0x0012
    SENTINEL = 0x0020
    INTERPRETER = 0x0021
    ARCHITECT = 0x0022
    WARDEN = 0x0023
    CHRONICLER = 0x0024
    UMBRA = 0x0025
    RELAY_NODE_1 = 0x0030
    RELAY_NODE_2 = 0x0031
    RELAY_NODE_3 = 0x0032
    RELAY_NODE_4 = 0x0033
    RELAY_NODE_5 = 0x0034
    RELAY_NODE_6 = 0x0035


@dataclass
class RouteEntry:
    """Routing table entry for a component."""
    component_id: int
    component_type: ComponentType
    handler: Callable[[BinaryFrame], Awaitable[Optional[BinaryFrame]]]
    last_seen: float = field(default_factory=time.time)
    is_active: bool = True
    taint_level: float = 0.0


class FrameRouter:
    """
    Central routing system for binary frames between AI components.
    
    Handles frame delivery, priority queuing, broadcast routing, and
    component health monitoring.
    """
    
    def __init__(self, max_queue_size: int = 1000):
        """
        Initialize the frame router.
        
        Args:
            max_queue_size: Maximum frames per priority queue
        """
        self.logger = get_component_logger("frame_router")
        self.max_queue_size = max_queue_size
        
        # Routing table: component_id -> RouteEntry
        self.routing_table: Dict[int, RouteEntry] = {}
        
        # Priority queues for frame delivery
        self.priority_queues: Dict[int, deque] = {
            FrameFlags.PRIORITY_CRITICAL: deque(maxlen=max_queue_size),
            FrameFlags.PRIORITY_HIGH: deque(maxlen=max_queue_size),
            FrameFlags.PRIORITY_NORMAL: deque(maxlen=max_queue_size),
            FrameFlags.PRIORITY_LOW: deque(maxlen=max_queue_size)
        }
        
        # Broadcast groups: component_type -> set of component_ids
        self.broadcast_groups: Dict[ComponentType, Set[int]] = defaultdict(set)
        
        # Statistics
        self.stats = {
            'frames_routed': 0,
            'frames_dropped': 0,
            'routing_errors': 0,
            'broadcast_count': 0
        }
        
        # Router state
        self.is_running = False
        self.router_task: Optional[asyncio.Task] = None
    
    def register_component(self, 
                          component_id: int, 
                          component_type: ComponentType,
                          handler: Callable[[BinaryFrame], Awaitable[Optional[BinaryFrame]]]) -> bool:
        """
        Register a component with the router.
        
        Args:
            component_id: Unique component identifier
            component_type: Type of AI component
            handler: Async function to handle incoming frames
            
        Returns:
            True if registration successful, False otherwise
        """
        if component_id in self.routing_table:
            self.logger.warning(f"Component {component_id} already registered")
            return False
        
        route_entry = RouteEntry(
            component_id=component_id,
            component_type=component_type,
            handler=handler
        )
        
        self.routing_table[component_id] = route_entry
        self.broadcast_groups[component_type].add(component_id)
        
        self.logger.info(f"Registered component {component_id} ({component_type.name})")
        return True
    
    def unregister_component(self, component_id: int) -> bool:
        """
        Unregister a component from the router.
        
        Args:
            component_id: Component to unregister
            
        Returns:
            True if unregistration successful, False otherwise
        """
        if component_id not in self.routing_table:
            return False
        
        route_entry = self.routing_table[component_id]
        self.broadcast_groups[route_entry.component_type].discard(component_id)
        del self.routing_table[component_id]
        
        self.logger.info(f"Unregistered component {component_id}")
        return True
    
    def update_component_taint(self, component_id: int, taint_level: float) -> bool:
        """
        Update the taint level of a component.
        
        Args:
            component_id: Component to update
            taint_level: New taint level (0.0 = clean, 1.0 = fully tainted)
            
        Returns:
            True if update successful, False otherwise
        """
        if component_id not in self.routing_table:
            return False
        
        self.routing_table[component_id].taint_level = taint_level
        
        # Deactivate highly tainted components
        if taint_level > 0.8:
            self.routing_table[component_id].is_active = False
            self.logger.warning(f"Component {component_id} deactivated due to high taint level: {taint_level}")
        
        return True
    
    async def route_frame(self, frame: BinaryFrame, target_id: Optional[int] = None) -> bool:
        """
        Route a frame to its destination(s).
        
        Args:
            frame: Frame to route
            target_id: Specific target component (overrides frame routing)
            
        Returns:
            True if frame was queued successfully, False otherwise
        """
        try:
            # Validate frame
            if not frame.validate():
                self.logger.error(f"Invalid frame rejected: {frame}")
                self.stats['frames_dropped'] += 1
                return False
            
            # Determine routing strategy
            if target_id is not None:
                # Direct routing to specific component
                return await self._route_direct(frame, target_id)
            elif frame.is_broadcast():
                # Broadcast routing
                return await self._route_broadcast(frame)
            else:
                # Default routing based on frame content
                return await self._route_default(frame)
                
        except Exception as e:
            self.logger.error(f"Routing error for frame {frame}: {e}")
            self.stats['routing_errors'] += 1
            return False
    
    async def _route_direct(self, frame: BinaryFrame, target_id: int) -> bool:
        """Route frame directly to a specific component."""
        if target_id not in self.routing_table:
            self.logger.error(f"Target component {target_id} not found")
            return False
        
        route_entry = self.routing_table[target_id]
        
        # Check if component is active and not too tainted
        if not route_entry.is_active or route_entry.taint_level > 0.9:
            self.logger.warning(f"Dropping frame to inactive/tainted component {target_id}")
            self.stats['frames_dropped'] += 1
            return False
        
        # Add to appropriate priority queue
        priority = frame.flags & 0x03
        if len(self.priority_queues[priority]) >= self.max_queue_size:
            self.logger.warning(f"Priority queue {priority} full, dropping frame")
            self.stats['frames_dropped'] += 1
            return False
        
        self.priority_queues[priority].append((frame, target_id))
        self.stats['frames_routed'] += 1
        return True
    
    async def _route_broadcast(self, frame: BinaryFrame) -> bool:
        """Route frame to all components of relevant types."""
        # Determine broadcast targets based on opcode
        target_types = self._get_broadcast_targets(frame.opcode)
        
        routed_count = 0
        for component_type in target_types:
            for component_id in self.broadcast_groups[component_type]:
                if await self._route_direct(frame, component_id):
                    routed_count += 1
        
        if routed_count > 0:
            self.stats['broadcast_count'] += 1
            return True
        
        return False
    
    async def _route_default(self, frame: BinaryFrame) -> bool:
        """Default routing logic based on frame opcode."""
        # Route based on operation type
        if frame.opcode in [OpCode.CONSENSUS_VOTE, OpCode.CONSENSUS_RESULT]:
            # Route to Bridger nodes
            bridger_nodes = [
                ComponentType.BRIDGER_NODE_1,
                ComponentType.BRIDGER_NODE_2,
                ComponentType.BRIDGER_NODE_3
            ]
            for node_type in bridger_nodes:
                for component_id in self.broadcast_groups[node_type]:
                    await self._route_direct(frame, component_id)
            return True
        
        elif frame.opcode == OpCode.TAINT_ALERT:
            # Route to security components
            security_components = [ComponentType.WARDEN, ComponentType.SUPER_AI_OMEGA]
            for comp_type in security_components:
                for component_id in self.broadcast_groups[comp_type]:
                    await self._route_direct(frame, component_id)
            return True
        
        else:
            # Route to Super AI Alpha for general operations
            for component_id in self.broadcast_groups[ComponentType.SUPER_AI_ALPHA]:
                return await self._route_direct(frame, component_id)
        
        return False
    
    def _get_broadcast_targets(self, opcode: OpCode) -> List[ComponentType]:
        """Get target component types for broadcast based on opcode."""
        if opcode == OpCode.SHUTDOWN:
            # Shutdown broadcasts to all components
            return list(ComponentType)
        elif opcode in [OpCode.CONSENSUS_VOTE, OpCode.CONSENSUS_RESULT]:
            # Consensus messages to Bridger nodes
            return [ComponentType.BRIDGER_NODE_1, ComponentType.BRIDGER_NODE_2, ComponentType.BRIDGER_NODE_3]
        elif opcode == OpCode.TAINT_ALERT:
            # Security alerts to security components
            return [ComponentType.WARDEN, ComponentType.SUPER_AI_OMEGA]
        else:
            # Default broadcast to Super AIs
            return [ComponentType.SUPER_AI_ALPHA, ComponentType.SUPER_AI_OMEGA]
    
    async def start_router(self) -> None:
        """Start the frame router processing loop."""
        if self.is_running:
            return
        
        self.is_running = True
        self.router_task = asyncio.create_task(self._router_loop())
        self.logger.info("Frame router started")
    
    async def stop_router(self) -> None:
        """Stop the frame router processing loop."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.router_task:
            self.router_task.cancel()
            try:
                await self.router_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Frame router stopped")
    
    async def _router_loop(self) -> None:
        """Main router processing loop."""
        while self.is_running:
            try:
                # Process frames in priority order
                frame_processed = False
                
                for priority in [FrameFlags.PRIORITY_CRITICAL, FrameFlags.PRIORITY_HIGH,
                               FrameFlags.PRIORITY_NORMAL, FrameFlags.PRIORITY_LOW]:
                    
                    if self.priority_queues[priority]:
                        frame, target_id = self.priority_queues[priority].popleft()
                        await self._deliver_frame(frame, target_id)
                        frame_processed = True
                        break
                
                # If no frames to process, sleep briefly
                if not frame_processed:
                    await asyncio.sleep(0.001)  # 1ms
                
            except Exception as e:
                self.logger.error(f"Router loop error: {e}")
                await asyncio.sleep(0.1)
    
    async def _deliver_frame(self, frame: BinaryFrame, target_id: int) -> None:
        """Deliver a frame to its target component."""
        try:
            route_entry = self.routing_table[target_id]
            route_entry.last_seen = time.time()
            
            # Call the component's handler
            response = await route_entry.handler(frame)
            
            # If handler returns a response frame, route it back
            if response:
                await self.route_frame(response)
                
        except Exception as e:
            self.logger.error(f"Frame delivery error to component {target_id}: {e}")
            self.stats['routing_errors'] += 1
    
    def get_routing_stats(self) -> Dict[str, int]:
        """Get routing statistics."""
        return self.stats.copy()
    
    def get_component_status(self) -> Dict[int, Dict[str, any]]:
        """Get status of all registered components."""
        status = {}
        current_time = time.time()
        
        for component_id, route_entry in self.routing_table.items():
            status[component_id] = {
                'type': route_entry.component_type.name,
                'active': route_entry.is_active,
                'taint_level': route_entry.taint_level,
                'last_seen': route_entry.last_seen,
                'seconds_since_seen': current_time - route_entry.last_seen
            }
        
        return status