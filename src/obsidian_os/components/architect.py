"""
Architect AI Component - Task execution and system orchestration.

Managed by Super AI Alpha, responsible for executing tasks,
orchestrating system operations, and coordinating resource allocation.
"""

import asyncio
import time
import uuid
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum, IntEnum
import json

from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class TaskStatus(IntEnum):
    """Status of task execution."""
    PENDING = 0
    RUNNING = 1
    COMPLETED = 2
    FAILED = 3
    CANCELLED = 4
    PAUSED = 5


class TaskPriority(IntEnum):
    """Task execution priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


class ResourceType(Enum):
    """Types of system resources."""
    CPU = "cpu"
    MEMORY = "memory"
    STORAGE = "storage"
    NETWORK = "network"
    GPU = "gpu"


@dataclass
class ResourceRequirement:
    """Resource requirement specification."""
    resource_type: ResourceType
    amount: float
    duration: float  # Expected duration in seconds
    priority: TaskPriority = TaskPriority.NORMAL
    
    def __post_init__(self):
        if not 0.0 <= self.amount <= 1.0:
            raise ValueError(f"Resource amount must be 0.0-1.0, got {self.amount}")


@dataclass
class Task:
    """Task execution specification."""
    task_id: str
    operation: str
    parameters: Dict[str, Any]
    resource_requirements: List[ResourceRequirement]
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    
    @property
    def execution_time(self) -> Optional[float]:
        """Get task execution time if completed."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    def is_ready_to_execute(self, completed_tasks: Set[str]) -> bool:
        """Check if task dependencies are satisfied."""
        return all(dep_id in completed_tasks for dep_id in self.dependencies)


@dataclass
class OrchestrationMetrics:
    """Metrics for task orchestration."""
    tasks_executed: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    average_execution_time: float = 0.0
    resource_efficiency: float = 1.0
    orchestration_accuracy: float = 1.0
    
    def update_execution_time(self, execution_time: float) -> None:
        """Update average execution time."""
        if self.tasks_executed == 0:
            self.average_execution_time = execution_time
        else:
            alpha = 0.1
            self.average_execution_time = (alpha * execution_time + 
                                         (1 - alpha) * self.average_execution_time)
    
    @property
    def success_rate(self) -> float:
        """Calculate task success rate."""
        if self.tasks_executed == 0:
            return 1.0
        return self.tasks_completed / self.tasks_executed


class ArchitectComponent(BaseAIComponent):
    """
    Architect AI Component for task execution and system orchestration.
    
    Responsibilities:
    - Execute tasks based on interpreted user requests
    - Orchestrate system operations and resource allocation
    - Manage task dependencies and execution order
    - Monitor resource utilization and optimize allocation
    - Coordinate with other system components
    """
    
    def __init__(self, component_id: Optional[str] = None):
        """Initialize Architect component."""
        super().__init__(ComponentType.ARCHITECT, component_id)
        
        # Task management
        self.task_queue: asyncio.Queue = asyncio.Queue()
        self.active_tasks: Dict[str, Task] = {}
        self.completed_tasks: Set[str] = set()
        self.task_history: List[Task] = []
        self.max_concurrent_tasks = 5
        
        # Resource management
        self.resource_pool: Dict[ResourceType, float] = {
            ResourceType.CPU: 1.0,
            ResourceType.MEMORY: 1.0,
            ResourceType.STORAGE: 1.0,
            ResourceType.NETWORK: 1.0,
            ResourceType.GPU: 1.0
        }
        self.allocated_resources: Dict[ResourceType, float] = {
            resource: 0.0 for resource in ResourceType
        }
        
        # Orchestration metrics
        self.orchestration_metrics = OrchestrationMetrics()
        
        # Execution workers
        self.worker_tasks: List[asyncio.Task] = []
        self.shutdown_workers = False
        
        # Operation handlers
        self.operation_handlers = self._initialize_operation_handlers()
        
        self.logger.info("Architect component initialized")
    
    async def _initialize(self) -> bool:
        """Initialize Architect-specific resources."""
        try:
            # Register message handlers
            self.register_message_handler(OpCode.REQUEST, self._handle_execution_request)
            
            # Start worker tasks
            for i in range(self.max_concurrent_tasks):
                worker = asyncio.create_task(self._task_worker(f"worker_{i}"))
                self.worker_tasks.append(worker)
            
            # Start resource monitor
            self.resource_monitor_task = asyncio.create_task(self._resource_monitor())
            
            self.logger.info("Architect initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Architect initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Architect-specific resources."""
        try:
            # Shutdown workers
            self.shutdown_workers = True
            
            # Cancel all worker tasks
            for worker in self.worker_tasks:
                worker.cancel()
            
            # Wait for workers to finish
            if self.worker_tasks:
                await asyncio.gather(*self.worker_tasks, return_exceptions=True)
            
            # Cancel resource monitor
            if hasattr(self, 'resource_monitor_task'):
                self.resource_monitor_task.cancel()
                try:
                    await self.resource_monitor_task
                except asyncio.CancelledError:
                    pass
            
            self.logger.info("Architect cleanup complete")
            
        except Exception as e:
            self.logger.error(f"Architect cleanup failed: {e}")
    
    async def _perform_health_check(self) -> float:
        """Perform Architect-specific health check."""
        try:
            # Check task execution success rate
            success_rate = self.orchestration_metrics.success_rate
            
            # Check resource utilization efficiency
            total_allocated = sum(self.allocated_resources.values())
            total_available = sum(self.resource_pool.values())
            utilization_efficiency = 1.0 - (total_allocated / max(1.0, total_available))
            
            # Check worker health
            active_workers = sum(1 for worker in self.worker_tasks if not worker.done())
            worker_health = active_workers / len(self.worker_tasks) if self.worker_tasks else 0.0
            
            # Calculate overall health
            health_score = (0.4 * success_rate + 0.3 * utilization_efficiency + 0.3 * worker_health)
            
            self.logger.debug(f"Architect health: success_rate={success_rate:.3f}, "
                            f"utilization={utilization_efficiency:.3f}, "
                            f"workers={worker_health:.3f}, overall={health_score:.3f}")
            
            return health_score
            
        except Exception as e:
            self.logger.error(f"Architect health check failed: {e}")
            return 0.0
    
    # Core Execution Functions
    
    async def execute_task(self, 
                          request: Dict[str, Any], 
                          context: Dict[str, Any], 
                          resource_requirements: Dict[str, float]) -> Dict[str, Any]:
        """
        Execute task based on request and context.
        
        Args:
            request: Task request to execute
            context: Context from Interpreter
            resource_requirements: Required resources
            
        Returns:
            Execution result
        """
        try:
            self.logger.debug("Executing task request")
            
            # Create task from request
            task = await self._create_task_from_request(request, context, resource_requirements)
            
            # Validate resource availability
            if not await self._validate_resource_availability(task):
                return {
                    'error': 'Insufficient resources available',
                    'task_id': task.task_id,
                    'status': 'rejected'
                }
            
            # Queue task for execution
            await self.task_queue.put(task)
            
            self.logger.info(f"Task {task.task_id} queued for execution")
            
            return {
                'task_id': task.task_id,
                'status': 'queued',
                'estimated_execution_time': self._estimate_execution_time(task),
                'resource_requirements': [
                    {
                        'type': req.resource_type.value,
                        'amount': req.amount,
                        'duration': req.duration
                    } for req in task.resource_requirements
                ]
            }
            
        except Exception as e:
            self.logger.error(f"Task execution failed: {e}")
            return {
                'error': str(e),
                'status': 'error'
            }
    
    async def _create_task_from_request(self, 
                                      request: Dict[str, Any], 
                                      context: Dict[str, Any], 
                                      resource_requirements: Dict[str, float]) -> Task:
        """Create task object from request parameters."""
        try:
            task_id = str(uuid.uuid4())
            operation = request.get('operation', 'general_task')
            
            # Convert resource requirements
            resource_reqs = []
            for resource_name, amount in resource_requirements.items():
                try:
                    resource_type = ResourceType(resource_name.lower())
                    resource_req = ResourceRequirement(
                        resource_type=resource_type,
                        amount=min(1.0, max(0.0, amount)),  # Clamp to valid range
                        duration=60.0,  # Default 1 minute
                        priority=TaskPriority.NORMAL
                    )
                    resource_reqs.append(resource_req)
                except ValueError:
                    self.logger.warning(f"Unknown resource type: {resource_name}")
            
            # Determine task priority
            priority = TaskPriority.NORMAL
            if request.get('urgent', False):
                priority = TaskPriority.HIGH
            elif request.get('background', False):
                priority = TaskPriority.LOW
            
            # Extract dependencies
            dependencies = request.get('dependencies', [])
            
            task = Task(
                task_id=task_id,
                operation=operation,
                parameters=request.copy(),
                resource_requirements=resource_reqs,
                priority=priority,
                dependencies=dependencies
            )
            
            return task
            
        except Exception as e:
            self.logger.error(f"Task creation failed: {e}")
            raise
    
    async def _validate_resource_availability(self, task: Task) -> bool:
        """Validate that required resources are available."""
        try:
            for req in task.resource_requirements:
                available = (self.resource_pool[req.resource_type] - 
                           self.allocated_resources[req.resource_type])
                
                if available < req.amount:
                    self.logger.warning(f"Insufficient {req.resource_type.value}: "
                                      f"need {req.amount}, available {available}")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Resource validation failed: {e}")
            return False
    
    def _estimate_execution_time(self, task: Task) -> float:
        """Estimate task execution time based on requirements."""
        try:
            # Base time from resource requirements
            base_time = max(req.duration for req in task.resource_requirements) if task.resource_requirements else 30.0
            
            # Adjust based on operation complexity
            complexity_multiplier = 1.0
            if task.operation in ['data_analysis', 'content_generation']:
                complexity_multiplier = 1.5
            elif task.operation in ['system_control', 'security_operation']:
                complexity_multiplier = 2.0
            
            # Adjust based on priority
            priority_multiplier = 1.0
            if task.priority == TaskPriority.HIGH:
                priority_multiplier = 0.8  # High priority tasks get more resources
            elif task.priority == TaskPriority.LOW:
                priority_multiplier = 1.2  # Low priority tasks get fewer resources
            
            return base_time * complexity_multiplier * priority_multiplier
            
        except Exception as e:
            self.logger.error(f"Execution time estimation failed: {e}")
            return 60.0  # Default 1 minute
    
    # Task Worker System
    
    async def _task_worker(self, worker_name: str) -> None:
        """Worker coroutine for executing tasks."""
        self.logger.debug(f"Task worker {worker_name} started")
        
        while not self.shutdown_workers:
            try:
                # Get task from queue with timeout
                try:
                    task = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                
                # Check if task is ready to execute
                if not task.is_ready_to_execute(self.completed_tasks):
                    # Put task back in queue
                    await self.task_queue.put(task)
                    await asyncio.sleep(0.1)  # Brief delay to prevent busy waiting
                    continue
                
                # Execute task
                await self._execute_single_task(task, worker_name)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Worker {worker_name} error: {e}")
                await asyncio.sleep(1.0)  # Brief recovery delay
        
        self.logger.debug(f"Task worker {worker_name} stopped")
    
    async def _execute_single_task(self, task: Task, worker_name: str) -> None:
        """Execute a single task."""
        try:
            self.logger.info(f"Worker {worker_name} executing task {task.task_id}")
            
            # Allocate resources
            if not await self._allocate_resources(task):
                task.status = TaskStatus.FAILED
                task.error = "Resource allocation failed"
                return
            
            # Update task status
            task.status = TaskStatus.RUNNING
            task.started_at = time.time()
            self.active_tasks[task.task_id] = task
            
            # Execute operation
            try:
                result = await self._execute_operation(task)
                task.result = result
                task.status = TaskStatus.COMPLETED
                self.orchestration_metrics.tasks_completed += 1
                
            except Exception as e:
                task.error = str(e)
                task.status = TaskStatus.FAILED
                self.orchestration_metrics.tasks_failed += 1
                self.logger.error(f"Task {task.task_id} execution failed: {e}")
            
            # Update completion time and metrics
            task.completed_at = time.time()
            if task.execution_time:
                self.orchestration_metrics.update_execution_time(task.execution_time)
            
            # Release resources
            await self._release_resources(task)
            
            # Move to completed
            if task.task_id in self.active_tasks:
                del self.active_tasks[task.task_id]
            
            if task.status == TaskStatus.COMPLETED:
                self.completed_tasks.add(task.task_id)
            
            # Store in history
            self.task_history.append(task)
            if len(self.task_history) > 1000:  # Limit history size
                self.task_history = self.task_history[-1000:]
            
            # Update metrics
            self.orchestration_metrics.tasks_executed += 1
            
            self.logger.info(f"Task {task.task_id} completed with status {task.status.name}")
            
        except Exception as e:
            self.logger.error(f"Task execution error: {e}")
            task.status = TaskStatus.FAILED
            task.error = str(e)
    
    async def _allocate_resources(self, task: Task) -> bool:
        """Allocate resources for task execution."""
        try:
            # Check availability again (resources might have changed)
            for req in task.resource_requirements:
                available = (self.resource_pool[req.resource_type] - 
                           self.allocated_resources[req.resource_type])
                
                if available < req.amount:
                    return False
            
            # Allocate resources
            for req in task.resource_requirements:
                self.allocated_resources[req.resource_type] += req.amount
            
            self.logger.debug(f"Resources allocated for task {task.task_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Resource allocation failed: {e}")
            return False
    
    async def _release_resources(self, task: Task) -> None:
        """Release resources after task completion."""
        try:
            for req in task.resource_requirements:
                self.allocated_resources[req.resource_type] = max(
                    0.0, self.allocated_resources[req.resource_type] - req.amount
                )
            
            self.logger.debug(f"Resources released for task {task.task_id}")
            
        except Exception as e:
            self.logger.error(f"Resource release failed: {e}")
    
    async def _execute_operation(self, task: Task) -> Dict[str, Any]:
        """Execute the specific operation for a task."""
        try:
            operation = task.operation
            
            if operation in self.operation_handlers:
                handler = self.operation_handlers[operation]
                return await handler(task)
            else:
                # Default operation handler
                return await self._default_operation_handler(task)
                
        except Exception as e:
            self.logger.error(f"Operation execution failed: {e}")
            raise
    
    # Operation Handlers
    
    def _initialize_operation_handlers(self) -> Dict[str, Any]:
        """Initialize operation handler functions."""
        return {
            'information_retrieval': self._handle_information_retrieval,
            'content_generation': self._handle_content_generation,
            'data_analysis': self._handle_data_analysis,
            'system_control': self._handle_system_control,
            'security_operation': self._handle_security_operation,
        }
    
    async def _default_operation_handler(self, task: Task) -> Dict[str, Any]:
        """Default handler for unknown operations."""
        # Simulate processing time
        processing_time = self._estimate_execution_time(task) * 0.1  # 10% of estimated time
        await asyncio.sleep(processing_time)
        
        return {
            'operation': task.operation,
            'status': 'completed',
            'processing_time': processing_time,
            'result': 'Operation completed successfully'
        }
    
    async def _handle_information_retrieval(self, task: Task) -> Dict[str, Any]:
        """Handle information retrieval operations."""
        await asyncio.sleep(0.5)  # Simulate processing
        
        query = task.parameters.get('content', '')
        return {
            'operation': 'information_retrieval',
            'query': query,
            'results_found': 42,  # Simulated
            'processing_time': 0.5,
            'status': 'completed'
        }
    
    async def _handle_content_generation(self, task: Task) -> Dict[str, Any]:
        """Handle content generation operations."""
        await asyncio.sleep(1.0)  # Simulate processing
        
        content_type = task.parameters.get('type', 'text')
        return {
            'operation': 'content_generation',
            'content_type': content_type,
            'generated_length': 1024,  # Simulated
            'processing_time': 1.0,
            'status': 'completed'
        }
    
    async def _handle_data_analysis(self, task: Task) -> Dict[str, Any]:
        """Handle data analysis operations."""
        await asyncio.sleep(2.0)  # Simulate processing
        
        data_size = task.parameters.get('data_size', 1000)
        return {
            'operation': 'data_analysis',
            'data_points_analyzed': data_size,
            'insights_generated': 5,  # Simulated
            'processing_time': 2.0,
            'status': 'completed'
        }
    
    async def _handle_system_control(self, task: Task) -> Dict[str, Any]:
        """Handle system control operations."""
        await asyncio.sleep(0.3)  # Simulate processing
        
        action = task.parameters.get('action', 'status')
        return {
            'operation': 'system_control',
            'action': action,
            'system_status': 'operational',
            'processing_time': 0.3,
            'status': 'completed'
        }
    
    async def _handle_security_operation(self, task: Task) -> Dict[str, Any]:
        """Handle security operations."""
        await asyncio.sleep(1.5)  # Simulate processing
        
        security_action = task.parameters.get('security_action', 'scan')
        return {
            'operation': 'security_operation',
            'action': security_action,
            'threats_detected': 0,  # Simulated
            'security_level': 'high',
            'processing_time': 1.5,
            'status': 'completed'
        }
    
    # Resource Monitoring
    
    async def _resource_monitor(self) -> None:
        """Monitor resource utilization and optimize allocation."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(10.0)  # Monitor every 10 seconds
                
                if self._shutdown_event.is_set():
                    break
                
                # Calculate resource efficiency
                total_allocated = sum(self.allocated_resources.values())
                total_available = sum(self.resource_pool.values())
                
                if total_available > 0:
                    utilization_rate = total_allocated / total_available
                    self.orchestration_metrics.resource_efficiency = max(0.0, 1.0 - utilization_rate)
                
                # Log resource status
                self.logger.debug(f"Resource utilization: {utilization_rate:.3f}, "
                                f"active_tasks: {len(self.active_tasks)}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Resource monitoring error: {e}")
    
    # Message Handlers
    
    def _handle_execution_request(self, 
                                frame: BinaryFrame, 
                                params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle execution requests from Super AI Alpha."""
        try:
            if not params:
                return None
            
            operation = params.get('operation', '')
            
            if operation == 'execute_task':
                # Task execution request
                request_data = params.get('request', {})
                context = params.get('context', {})
                resource_requirements = params.get('resource_requirements', {})
                
                # Process execution asynchronously
                asyncio.create_task(self._process_execution_request(
                    request_data, context, resource_requirements
                ))
                
                # Send immediate acknowledgment
                return BinaryFrame(
                    source_id=self.source_id,
                    task_id=frame.task_id,
                    opcode=OpCode.RESPONSE,
                    confidence=255
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Execution request handling failed: {e}")
            return None
    
    async def _process_execution_request(self, 
                                       request_data: Dict[str, Any], 
                                       context: Dict[str, Any], 
                                       resource_requirements: Dict[str, float]) -> None:
        """Process execution request asynchronously."""
        try:
            result = await self.execute_task(request_data, context, resource_requirements)
            
            self.logger.info(f"Task execution request processed: "
                           f"task_id={result.get('task_id', 'unknown')}, "
                           f"status={result.get('status', 'unknown')}")
            
        except Exception as e:
            self.logger.error(f"Execution request processing failed: {e}")
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process component-specific request (implements abstract method)."""
        try:
            operation = request.get('operation', 'execute_task')
            
            if operation == 'execute_task':
                context = request.get('context', {})
                resource_requirements = request.get('resource_requirements', {})
                return await self.execute_task(request, context, resource_requirements)
            
            elif operation == 'get_metrics':
                return {
                    'tasks_executed': self.orchestration_metrics.tasks_executed,
                    'tasks_completed': self.orchestration_metrics.tasks_completed,
                    'tasks_failed': self.orchestration_metrics.tasks_failed,
                    'success_rate': self.orchestration_metrics.success_rate,
                    'average_execution_time': self.orchestration_metrics.average_execution_time,
                    'resource_efficiency': self.orchestration_metrics.resource_efficiency
                }
            
            elif operation == 'get_status':
                return {
                    'active_tasks': len(self.active_tasks),
                    'queued_tasks': self.task_queue.qsize(),
                    'completed_tasks': len(self.completed_tasks),
                    'resource_utilization': self.allocated_resources.copy(),
                    'worker_status': len([w for w in self.worker_tasks if not w.done()])
                }
            
            else:
                return {'error': f'Unknown operation: {operation}'}
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {'error': str(e)}
    
    def get_orchestration_status(self) -> Dict[str, Any]:
        """Get current orchestration status."""
        return {
            'active_tasks': len(self.active_tasks),
            'queued_tasks': self.task_queue.qsize(),
            'completed_tasks': len(self.completed_tasks),
            'total_tasks_processed': self.orchestration_metrics.tasks_executed,
            'success_rate': self.orchestration_metrics.success_rate,
            'resource_utilization': {
                resource.value: allocated 
                for resource, allocated in self.allocated_resources.items()
            },
            'available_resources': {
                resource.value: (pool - allocated)
                for resource, pool, allocated in zip(
                    self.resource_pool.keys(),
                    self.resource_pool.values(),
                    self.allocated_resources.values()
                )
            },
            'worker_count': len(self.worker_tasks),
            'active_workers': len([w for w in self.worker_tasks if not w.done()])
        }