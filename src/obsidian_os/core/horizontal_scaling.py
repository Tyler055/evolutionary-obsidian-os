"""
Horizontal Scaling Capabilities for Relay Network Nodes.

Implements dynamic scaling of relay network nodes based on load,
automatic node provisioning, load balancing, and failover mechanisms.
"""

import asyncio
import time
import threading
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set, Callable
import numpy as np

from obsidian_os.interfaces.relay_network import RelayNode, NodeSpecialization, RelayNetwork
from obsidian_os.utils.logging import get_component_logger
from obsidian_os.utils.performance_monitor import PerformanceMonitor


class ScalingAction(Enum):
    """Types of scaling actions."""
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"
    MAINTAIN = "maintain"
    FAILOVER = "failover"


class NodeStatus(Enum):
    """Status of relay nodes in the scaling system."""
    ACTIVE = "active"
    STANDBY = "standby"
    PROVISIONING = "provisioning"
    DECOMMISSIONING = "decommissioning"
    FAILED = "failed"


@dataclass
class ScalingMetrics:
    """Metrics for scaling decisions."""
    timestamp: float
    node_count: int
    total_requests_per_second: float
    average_response_time_ms: float
    cpu_utilization: float
    memory_utilization: float
    error_rate: float
    
    # Load distribution
    load_imbalance_ratio: float  # 0.0 = perfect balance, 1.0 = maximum imbalance
    
    # Performance indicators
    p95_latency_ms: float
    cache_hit_rate: float
    
    def should_scale_up(self, thresholds: Dict[str, float]) -> bool:
        """Determine if scaling up is needed."""
        return (
            self.cpu_utilization > thresholds.get('max_cpu_utilization', 0.8) or
            self.memory_utilization > thresholds.get('max_memory_utilization', 0.8) or
            self.p95_latency_ms > thresholds.get('max_p95_latency_ms', 500.0) or
            self.error_rate > thresholds.get('max_error_rate', 0.05) or
            self.load_imbalance_ratio > thresholds.get('max_load_imbalance', 0.3)
        )
    
    def should_scale_down(self, thresholds: Dict[str, float]) -> bool:
        """Determine if scaling down is possible."""
        return (
            self.cpu_utilization < thresholds.get('min_cpu_utilization', 0.3) and
            self.memory_utilization < thresholds.get('min_memory_utilization', 0.3) and
            self.p95_latency_ms < thresholds.get('target_p95_latency_ms', 200.0) and
            self.error_rate < thresholds.get('target_error_rate', 0.01) and
            self.node_count > thresholds.get('min_nodes', 2)
        )


@dataclass
class NodeInstance:
    """Represents a relay node instance in the scaling system."""
    instance_id: str
    specialization: NodeSpecialization
    node: Optional[RelayNode]
    status: NodeStatus
    created_at: float
    last_health_check: float
    
    # Performance metrics
    requests_handled: int = 0
    total_response_time: float = 0.0
    error_count: int = 0
    
    # Resource usage
    cpu_usage: float = 0.0
    memory_usage_mb: int = 0
    
    @property
    def average_response_time(self) -> float:
        """Calculate average response time."""
        if self.requests_handled == 0:
            return 0.0
        return self.total_response_time / self.requests_handled
    
    @property
    def error_rate(self) -> float:
        """Calculate error rate."""
        if self.requests_handled == 0:
            return 0.0
        return self.error_count / self.requests_handled
    
    @property
    def age_seconds(self) -> float:
        """Get instance age in seconds."""
        return time.time() - self.created_at


class LoadBalancer:
    """
    Advanced load balancer for horizontally scaled relay nodes.
    
    Implements multiple load balancing algorithms with health-aware
    routing and automatic failover capabilities.
    """
    
    def __init__(self):
        self.logger = get_component_logger("load_balancer")
        
        # Load balancing algorithms
        self.algorithms = {
            'round_robin': self._round_robin_select,
            'least_connections': self._least_connections_select,
            'weighted_response_time': self._weighted_response_time_select,
            'resource_aware': self._resource_aware_select
        }
        
        # Current algorithm
        self.current_algorithm = 'resource_aware'
        
        # Round robin state
        self._round_robin_index = 0
        
        # Connection tracking
        self._active_connections: Dict[str, int] = {}
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def select_node(self, 
                   available_nodes: List[NodeInstance],
                   request_metadata: Optional[Dict[str, Any]] = None) -> Optional[NodeInstance]:
        """
        Select optimal node for request routing.
        
        Args:
            available_nodes: List of available node instances
            request_metadata: Optional request metadata for routing decisions
            
        Returns:
            Selected node instance or None if no suitable node
        """
        with self.lock:
            # Filter healthy nodes
            healthy_nodes = [
                node for node in available_nodes 
                if node.status == NodeStatus.ACTIVE and self._is_node_healthy(node)
            ]
            
            if not healthy_nodes:
                return None
            
            # Apply load balancing algorithm
            algorithm_func = self.algorithms.get(self.current_algorithm, self._round_robin_select)
            selected_node = algorithm_func(healthy_nodes, request_metadata)
            
            # Update connection tracking
            if selected_node:
                self._active_connections[selected_node.instance_id] = (
                    self._active_connections.get(selected_node.instance_id, 0) + 1
                )
            
            return selected_node
    
    def release_connection(self, instance_id: str) -> None:
        """Release connection from node."""
        with self.lock:
            if instance_id in self._active_connections:
                self._active_connections[instance_id] = max(
                    0, self._active_connections[instance_id] - 1
                )
    
    def _is_node_healthy(self, node: NodeInstance) -> bool:
        """Check if node is healthy for routing."""
        # Health check based on error rate and response time
        if node.error_rate > 0.1:  # 10% error rate threshold
            return False
        
        if node.average_response_time > 1000.0:  # 1 second threshold
            return False
        
        # Check if node is responsive (recent health check)
        if time.time() - node.last_health_check > 30.0:  # 30 seconds
            return False
        
        return True
    
    def _round_robin_select(self, nodes: List[NodeInstance], metadata: Optional[Dict[str, Any]]) -> NodeInstance:
        """Round robin selection algorithm."""
        if not nodes:
            return None
        
        selected_node = nodes[self._round_robin_index % len(nodes)]
        self._round_robin_index = (self._round_robin_index + 1) % len(nodes)
        
        return selected_node
    
    def _least_connections_select(self, nodes: List[NodeInstance], metadata: Optional[Dict[str, Any]]) -> NodeInstance:
        """Least connections selection algorithm."""
        if not nodes:
            return None
        
        # Select node with fewest active connections
        min_connections = float('inf')
        selected_node = None
        
        for node in nodes:
            connections = self._active_connections.get(node.instance_id, 0)
            if connections < min_connections:
                min_connections = connections
                selected_node = node
        
        return selected_node
    
    def _weighted_response_time_select(self, nodes: List[NodeInstance], metadata: Optional[Dict[str, Any]]) -> NodeInstance:
        """Weighted response time selection algorithm."""
        if not nodes:
            return None
        
        # Calculate weights based on inverse response time
        weights = []
        for node in nodes:
            avg_response_time = max(node.average_response_time, 1.0)  # Avoid division by zero
            weight = 1.0 / avg_response_time
            weights.append(weight)
        
        # Normalize weights
        total_weight = sum(weights)
        if total_weight == 0:
            return self._round_robin_select(nodes, metadata)
        
        normalized_weights = [w / total_weight for w in weights]
        
        # Select based on weighted random choice
        import random
        rand_val = random.random()
        cumulative_weight = 0.0
        
        for i, weight in enumerate(normalized_weights):
            cumulative_weight += weight
            if rand_val <= cumulative_weight:
                return nodes[i]
        
        return nodes[-1]  # Fallback
    
    def _resource_aware_select(self, nodes: List[NodeInstance], metadata: Optional[Dict[str, Any]]) -> NodeInstance:
        """Resource-aware selection algorithm."""
        if not nodes:
            return None
        
        # Score nodes based on multiple factors
        best_score = float('-inf')
        selected_node = None
        
        for node in nodes:
            # Calculate composite score
            cpu_score = 1.0 - node.cpu_usage  # Lower CPU usage = higher score
            memory_score = 1.0 - (node.memory_usage_mb / 8192.0)  # Assume 8GB max
            response_time_score = 1.0 / max(node.average_response_time, 1.0)
            error_score = 1.0 - node.error_rate
            connection_score = 1.0 / max(self._active_connections.get(node.instance_id, 0) + 1, 1.0)
            
            # Weighted composite score
            composite_score = (
                0.3 * cpu_score +
                0.2 * memory_score +
                0.2 * response_time_score +
                0.2 * error_score +
                0.1 * connection_score
            )
            
            if composite_score > best_score:
                best_score = composite_score
                selected_node = node
        
        return selected_node
    
    def get_load_distribution(self, nodes: List[NodeInstance]) -> Dict[str, Any]:
        """Get current load distribution statistics."""
        with self.lock:
            if not nodes:
                return {'load_imbalance_ratio': 0.0, 'connection_distribution': {}}
            
            # Calculate connection distribution
            connections = [self._active_connections.get(node.instance_id, 0) for node in nodes]
            
            if not connections or max(connections) == 0:
                load_imbalance_ratio = 0.0
            else:
                # Calculate coefficient of variation as imbalance measure
                mean_connections = sum(connections) / len(connections)
                variance = sum((c - mean_connections) ** 2 for c in connections) / len(connections)
                std_dev = variance ** 0.5
                load_imbalance_ratio = std_dev / max(mean_connections, 1.0)
            
            return {
                'load_imbalance_ratio': min(1.0, load_imbalance_ratio),
                'connection_distribution': {
                    node.instance_id: self._active_connections.get(node.instance_id, 0)
                    for node in nodes
                },
                'total_connections': sum(connections),
                'average_connections_per_node': sum(connections) / len(connections) if connections else 0.0
            }


class HorizontalScaler:
    """
    Horizontal scaling manager for relay network nodes.
    
    Automatically scales relay nodes up or down based on load metrics,
    manages node lifecycle, and provides failover capabilities.
    """
    
    def __init__(self, performance_monitor: PerformanceMonitor):
        self.logger = get_component_logger("horizontal_scaler")
        self.performance_monitor = performance_monitor
        
        # Node instances by specialization
        self.node_instances: Dict[NodeSpecialization, List[NodeInstance]] = {
            spec: [] for spec in NodeSpecialization
        }
        
        # Load balancers per specialization
        self.load_balancers: Dict[NodeSpecialization, LoadBalancer] = {
            spec: LoadBalancer() for spec in NodeSpecialization
        }
        
        # Scaling configuration
        self.scaling_config = {
            'min_nodes_per_specialization': 1,
            'max_nodes_per_specialization': 10,
            'scale_up_cooldown_seconds': 300,  # 5 minutes
            'scale_down_cooldown_seconds': 600,  # 10 minutes
            'health_check_interval_seconds': 30,
            'metrics_collection_interval_seconds': 60
        }
        
        # Scaling thresholds
        self.scaling_thresholds = {
            'max_cpu_utilization': 0.8,
            'max_memory_utilization': 0.8,
            'max_p95_latency_ms': 500.0,
            'max_error_rate': 0.05,
            'max_load_imbalance': 0.3,
            'min_cpu_utilization': 0.3,
            'min_memory_utilization': 0.3,
            'target_p95_latency_ms': 200.0,
            'target_error_rate': 0.01,
            'min_nodes': 1
        }
        
        # Scaling state
        self.last_scale_action: Dict[NodeSpecialization, Tuple[ScalingAction, float]] = {}
        
        # Monitoring
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # Metrics history
        self.metrics_history: List[ScalingMetrics] = []
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    async def initialize(self) -> bool:
        """Initialize horizontal scaler with initial node instances."""
        try:
            # Create initial node instances for each specialization
            for specialization in NodeSpecialization:
                await self._provision_node(specialization)
            
            # Start monitoring
            await self.start_monitoring()
            
            self.logger.info("Horizontal scaler initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Horizontal scaler initialization failed: {e}")
            return False
    
    async def start_monitoring(self) -> None:
        """Start scaling monitoring and decision loop."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("Started horizontal scaling monitoring")
    
    async def stop_monitoring(self) -> None:
        """Stop scaling monitoring."""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Stopped horizontal scaling monitoring")
    
    async def route_request(self, 
                           specialization: NodeSpecialization,
                           request_data: Dict[str, Any],
                           session_id: str) -> Optional[Dict[str, Any]]:
        """
        Route request to appropriate node instance with load balancing.
        
        Args:
            specialization: Target node specialization
            request_data: Request data
            session_id: Session identifier
            
        Returns:
            Response from selected node or None if routing failed
        """
        with self.lock:
            instances = self.node_instances.get(specialization, [])
            load_balancer = self.load_balancers[specialization]
            
            # Select node using load balancer
            selected_instance = load_balancer.select_node(instances, request_data)
            
            if not selected_instance or not selected_instance.node:
                self.logger.warning(f"No available node for specialization {specialization.value}")
                return None
        
        # Route request to selected node
        start_time = time.time()
        try:
            response = await selected_instance.node.process_request(request_data)
            
            # Update instance metrics
            processing_time = time.time() - start_time
            await self._update_instance_metrics(selected_instance, processing_time, success=True)
            
            # Add routing metadata
            response['routing_metadata'] = {
                'instance_id': selected_instance.instance_id,
                'specialization': specialization.value,
                'processing_time_ms': processing_time * 1000
            }
            
            return response
            
        except Exception as e:
            processing_time = time.time() - start_time
            await self._update_instance_metrics(selected_instance, processing_time, success=False)
            
            self.logger.error(f"Request routing failed for {specialization.value}: {e}")
            return None
        
        finally:
            # Release connection
            load_balancer.release_connection(selected_instance.instance_id)
    
    async def _provision_node(self, specialization: NodeSpecialization) -> Optional[NodeInstance]:
        """Provision new node instance for specialization."""
        instance_id = f"{specialization.value}_{uuid.uuid4().hex[:8]}"
        
        try:
            # Create node instance record
            instance = NodeInstance(
                instance_id=instance_id,
                specialization=specialization,
                node=None,
                status=NodeStatus.PROVISIONING,
                created_at=time.time(),
                last_health_check=time.time()
            )
            
            # Create and initialize relay node
            relay_node = RelayNode(specialization=specialization, node_id=instance_id)
            
            if await relay_node.startup():
                instance.node = relay_node
                instance.status = NodeStatus.ACTIVE
                
                # Add to instances
                with self.lock:
                    self.node_instances[specialization].append(instance)
                
                self.logger.info(f"Provisioned node instance {instance_id}")
                return instance
            else:
                self.logger.error(f"Failed to start relay node {instance_id}")
                return None
                
        except Exception as e:
            self.logger.error(f"Node provisioning failed for {instance_id}: {e}")
            return None
    
    async def _decommission_node(self, instance: NodeInstance) -> bool:
        """Decommission node instance."""
        try:
            instance.status = NodeStatus.DECOMMISSIONING
            
            # Shutdown relay node
            if instance.node:
                await instance.node.shutdown()
            
            # Remove from instances
            with self.lock:
                if instance in self.node_instances[instance.specialization]:
                    self.node_instances[instance.specialization].remove(instance)
            
            self.logger.info(f"Decommissioned node instance {instance.instance_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Node decommissioning failed for {instance.instance_id}: {e}")
            instance.status = NodeStatus.FAILED
            return False
    
    async def _update_instance_metrics(self, instance: NodeInstance, processing_time: float, success: bool) -> None:
        """Update performance metrics for node instance."""
        with self.lock:
            instance.requests_handled += 1
            instance.total_response_time += processing_time
            
            if not success:
                instance.error_count += 1
            
            # Update resource usage (simplified simulation)
            import psutil
            instance.cpu_usage = psutil.cpu_percent(interval=0.1) / 100.0
            instance.memory_usage_mb = int(psutil.virtual_memory().used / 1024 / 1024)
            
            instance.last_health_check = time.time()
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring and scaling decision loop."""
        while self.monitoring_active:
            try:
                # Collect metrics
                metrics = await self._collect_scaling_metrics()
                
                # Make scaling decisions for each specialization
                for specialization in NodeSpecialization:
                    await self._evaluate_scaling_decision(specialization, metrics)
                
                # Perform health checks
                await self._perform_health_checks()
                
                # Sleep until next monitoring cycle
                await asyncio.sleep(self.scaling_config['metrics_collection_interval_seconds'])
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(5.0)
    
    async def _collect_scaling_metrics(self) -> ScalingMetrics:
        """Collect current scaling metrics."""
        with self.lock:
            # Aggregate metrics across all instances
            total_nodes = sum(len(instances) for instances in self.node_instances.values())
            total_requests = sum(
                instance.requests_handled 
                for instances in self.node_instances.values()
                for instance in instances
            )
            
            # Calculate average response time
            total_response_time = sum(
                instance.total_response_time
                for instances in self.node_instances.values()
                for instance in instances
            )
            avg_response_time = (total_response_time / max(total_requests, 1)) * 1000  # Convert to ms
            
            # Calculate error rate
            total_errors = sum(
                instance.error_count
                for instances in self.node_instances.values()
                for instance in instances
            )
            error_rate = total_errors / max(total_requests, 1)
            
            # Calculate resource utilization
            cpu_utilizations = [
                instance.cpu_usage
                for instances in self.node_instances.values()
                for instance in instances
                if instance.status == NodeStatus.ACTIVE
            ]
            avg_cpu_utilization = sum(cpu_utilizations) / max(len(cpu_utilizations), 1)
            
            memory_utilizations = [
                instance.memory_usage_mb / 8192.0  # Assume 8GB max
                for instances in self.node_instances.values()
                for instance in instances
                if instance.status == NodeStatus.ACTIVE
            ]
            avg_memory_utilization = sum(memory_utilizations) / max(len(memory_utilizations), 1)
            
            # Calculate load imbalance
            load_imbalances = []
            for specialization, instances in self.node_instances.items():
                if instances:
                    load_balancer = self.load_balancers[specialization]
                    load_dist = load_balancer.get_load_distribution(instances)
                    load_imbalances.append(load_dist['load_imbalance_ratio'])
            
            avg_load_imbalance = sum(load_imbalances) / max(len(load_imbalances), 1)
            
            # Get P95 latency from performance monitor
            latency_stats = self.performance_monitor.latency_profiler.get_latency_percentiles()
            p95_latency = latency_stats.get('p95_ms', 0.0)
            
            # Get cache hit rate
            prefetch_stats = self.performance_monitor.prefetch_analyzer.get_hit_rate_analysis()
            cache_hit_rate = prefetch_stats.get('overall_hit_rate', 0.0)
            
            # Estimate requests per second (simplified)
            requests_per_second = total_requests / max(time.time() - 3600, 1)  # Last hour
            
            metrics = ScalingMetrics(
                timestamp=time.time(),
                node_count=total_nodes,
                total_requests_per_second=requests_per_second,
                average_response_time_ms=avg_response_time,
                cpu_utilization=avg_cpu_utilization,
                memory_utilization=avg_memory_utilization,
                error_rate=error_rate,
                load_imbalance_ratio=avg_load_imbalance,
                p95_latency_ms=p95_latency,
                cache_hit_rate=cache_hit_rate
            )
            
            # Store in history
            self.metrics_history.append(metrics)
            if len(self.metrics_history) > 1000:
                self.metrics_history = self.metrics_history[-500:]
            
            return metrics
    
    async def _evaluate_scaling_decision(self, specialization: NodeSpecialization, metrics: ScalingMetrics) -> None:
        """Evaluate and execute scaling decision for specialization."""
        with self.lock:
            instances = self.node_instances[specialization]
            current_count = len([i for i in instances if i.status == NodeStatus.ACTIVE])
            
            # Check cooldown periods
            last_action = self.last_scale_action.get(specialization)
            if last_action:
                action, timestamp = last_action
                cooldown = (
                    self.scaling_config['scale_up_cooldown_seconds'] 
                    if action == ScalingAction.SCALE_UP 
                    else self.scaling_config['scale_down_cooldown_seconds']
                )
                
                if time.time() - timestamp < cooldown:
                    return  # Still in cooldown
            
            # Determine scaling action
            action = ScalingAction.MAINTAIN
            
            if metrics.should_scale_up(self.scaling_thresholds):
                if current_count < self.scaling_config['max_nodes_per_specialization']:
                    action = ScalingAction.SCALE_UP
            elif metrics.should_scale_down(self.scaling_thresholds):
                if current_count > self.scaling_config['min_nodes_per_specialization']:
                    action = ScalingAction.SCALE_DOWN
        
        # Execute scaling action
        if action == ScalingAction.SCALE_UP:
            await self._scale_up(specialization)
        elif action == ScalingAction.SCALE_DOWN:
            await self._scale_down(specialization)
    
    async def _scale_up(self, specialization: NodeSpecialization) -> None:
        """Scale up nodes for specialization."""
        self.logger.info(f"Scaling up {specialization.value}")
        
        new_instance = await self._provision_node(specialization)
        if new_instance:
            with self.lock:
                self.last_scale_action[specialization] = (ScalingAction.SCALE_UP, time.time())
            self.logger.info(f"Successfully scaled up {specialization.value}")
        else:
            self.logger.error(f"Failed to scale up {specialization.value}")
    
    async def _scale_down(self, specialization: NodeSpecialization) -> None:
        """Scale down nodes for specialization."""
        with self.lock:
            instances = self.node_instances[specialization]
            active_instances = [i for i in instances if i.status == NodeStatus.ACTIVE]
            
            if len(active_instances) <= self.scaling_config['min_nodes_per_specialization']:
                return
            
            # Select instance to decommission (oldest with lowest load)
            load_balancer = self.load_balancers[specialization]
            load_dist = load_balancer.get_load_distribution(active_instances)
            
            # Find instance with lowest connections and oldest age
            best_candidate = None
            best_score = float('inf')
            
            for instance in active_instances:
                connections = load_dist['connection_distribution'].get(instance.instance_id, 0)
                age_factor = instance.age_seconds / 3600.0  # Normalize to hours
                score = connections - age_factor  # Lower is better
                
                if score < best_score:
                    best_score = score
                    best_candidate = instance
        
        if best_candidate:
            self.logger.info(f"Scaling down {specialization.value}, decommissioning {best_candidate.instance_id}")
            
            if await self._decommission_node(best_candidate):
                with self.lock:
                    self.last_scale_action[specialization] = (ScalingAction.SCALE_DOWN, time.time())
                self.logger.info(f"Successfully scaled down {specialization.value}")
            else:
                self.logger.error(f"Failed to decommission node {best_candidate.instance_id}")
    
    async def _perform_health_checks(self) -> None:
        """Perform health checks on all node instances."""
        for specialization, instances in self.node_instances.items():
            for instance in instances:
                if instance.status == NodeStatus.ACTIVE:
                    await self._health_check_instance(instance)
    
    async def _health_check_instance(self, instance: NodeInstance) -> None:
        """Perform health check on specific instance."""
        try:
            if instance.node:
                health_score = await instance.node._perform_health_check()
                
                if health_score < 0.3:  # Unhealthy threshold
                    self.logger.warning(f"Instance {instance.instance_id} is unhealthy (score: {health_score})")
                    
                    # Consider failover if consistently unhealthy
                    if instance.error_rate > 0.2:  # 20% error rate
                        await self._initiate_failover(instance)
                
                instance.last_health_check = time.time()
                
        except Exception as e:
            self.logger.error(f"Health check failed for {instance.instance_id}: {e}")
            instance.status = NodeStatus.FAILED
    
    async def _initiate_failover(self, failed_instance: NodeInstance) -> None:
        """Initiate failover for failed instance."""
        self.logger.warning(f"Initiating failover for {failed_instance.instance_id}")
        
        # Mark instance as failed
        failed_instance.status = NodeStatus.FAILED
        
        # Provision replacement instance
        replacement = await self._provision_node(failed_instance.specialization)
        
        if replacement:
            self.logger.info(f"Failover complete: {failed_instance.instance_id} -> {replacement.instance_id}")
            
            # Schedule decommissioning of failed instance
            asyncio.create_task(self._decommission_node(failed_instance))
        else:
            self.logger.error(f"Failover failed for {failed_instance.instance_id}")
    
    def get_scaling_status(self) -> Dict[str, Any]:
        """Get comprehensive scaling status."""
        with self.lock:
            status = {
                'total_instances': sum(len(instances) for instances in self.node_instances.values()),
                'instances_by_specialization': {},
                'load_balancer_stats': {},
                'recent_metrics': self.metrics_history[-10:] if self.metrics_history else [],
                'scaling_config': self.scaling_config,
                'scaling_thresholds': self.scaling_thresholds
            }
            
            for specialization, instances in self.node_instances.items():
                status['instances_by_specialization'][specialization.value] = {
                    'total': len(instances),
                    'active': len([i for i in instances if i.status == NodeStatus.ACTIVE]),
                    'provisioning': len([i for i in instances if i.status == NodeStatus.PROVISIONING]),
                    'failed': len([i for i in instances if i.status == NodeStatus.FAILED]),
                    'instances': [
                        {
                            'instance_id': i.instance_id,
                            'status': i.status.value,
                            'age_seconds': i.age_seconds,
                            'requests_handled': i.requests_handled,
                            'error_rate': i.error_rate,
                            'avg_response_time_ms': i.average_response_time * 1000
                        }
                        for i in instances
                    ]
                }
                
                # Load balancer stats
                load_balancer = self.load_balancers[specialization]
                load_dist = load_balancer.get_load_distribution(instances)
                status['load_balancer_stats'][specialization.value] = load_dist
            
            return status
    
    async def shutdown(self) -> None:
        """Shutdown horizontal scaler and all instances."""
        await self.stop_monitoring()
        
        # Decommission all instances
        decommission_tasks = []
        for instances in self.node_instances.values():
            for instance in instances:
                if instance.status in [NodeStatus.ACTIVE, NodeStatus.STANDBY]:
                    decommission_tasks.append(self._decommission_node(instance))
        
        if decommission_tasks:
            await asyncio.gather(*decommission_tasks, return_exceptions=True)
        
        self.logger.info("Horizontal scaler shutdown complete")