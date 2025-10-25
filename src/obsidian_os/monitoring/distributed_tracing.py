"""
Distributed tracing system for ObsidianOS.

Provides comprehensive request flow analysis across all system components
with support for OpenTelemetry standards and custom trace correlation.
"""

import asyncio
import time
import uuid
from typing import Dict, List, Optional, Any, Set, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import threading
import json

from obsidian_os.utils.logging import get_component_logger


class SpanKind(Enum):
    """OpenTelemetry span kinds."""
    INTERNAL = "internal"
    SERVER = "server"
    CLIENT = "client"
    PRODUCER = "producer"
    CONSUMER = "consumer"


class SpanStatus(Enum):
    """Span status codes."""
    OK = "ok"
    ERROR = "error"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


@dataclass
class TraceContext:
    """Distributed trace context information."""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    baggage: Dict[str, str] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.trace_id:
            self.trace_id = str(uuid.uuid4())
        if not self.span_id:
            self.span_id = str(uuid.uuid4())
    
    def create_child_context(self) -> 'TraceContext':
        """Create a child trace context."""
        return TraceContext(
            trace_id=self.trace_id,
            span_id=str(uuid.uuid4()),
            parent_span_id=self.span_id,
            baggage=self.baggage.copy()
        )
    
    def to_headers(self) -> Dict[str, str]:
        """Convert to HTTP headers for propagation."""
        headers = {
            'X-Trace-Id': self.trace_id,
            'X-Span-Id': self.span_id
        }
        if self.parent_span_id:
            headers['X-Parent-Span-Id'] = self.parent_span_id
        
        # Add baggage
        if self.baggage:
            baggage_str = ','.join(f"{k}={v}" for k, v in self.baggage.items())
            headers['X-Baggage'] = baggage_str
        
        return headers
    
    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> Optional['TraceContext']:
        """Create trace context from HTTP headers."""
        trace_id = headers.get('X-Trace-Id')
        span_id = headers.get('X-Span-Id')
        
        if not trace_id or not span_id:
            return None
        
        parent_span_id = headers.get('X-Parent-Span-Id')
        
        # Parse baggage
        baggage = {}
        baggage_str = headers.get('X-Baggage', '')
        if baggage_str:
            for item in baggage_str.split(','):
                if '=' in item:
                    key, value = item.split('=', 1)
                    baggage[key.strip()] = value.strip()
        
        return cls(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            baggage=baggage
        )


@dataclass
class Span:
    """Distributed tracing span."""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: str
    component_id: str
    start_time: float
    end_time: Optional[float] = None
    duration: Optional[float] = None
    status: SpanStatus = SpanStatus.OK
    kind: SpanKind = SpanKind.INTERNAL
    tags: Dict[str, Any] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)
    
    def finish(self, status: SpanStatus = SpanStatus.OK) -> None:
        """Finish the span."""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time
        self.status = status
    
    def add_tag(self, key: str, value: Any) -> None:
        """Add a tag to the span."""
        self.tags[key] = value
    
    def add_log(self, message: str, level: str = "info", **kwargs) -> None:
        """Add a log entry to the span."""
        log_entry = {
            'timestamp': time.time(),
            'level': level,
            'message': message,
            **kwargs
        }
        self.logs.append(log_entry)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert span to dictionary format."""
        return {
            'traceId': self.trace_id,
            'spanId': self.span_id,
            'parentSpanId': self.parent_span_id,
            'operationName': self.operation_name,
            'componentId': self.component_id,
            'startTime': self.start_time,
            'endTime': self.end_time,
            'duration': self.duration,
            'status': self.status.value,
            'kind': self.kind.value,
            'tags': self.tags,
            'logs': self.logs
        }


@dataclass
class Trace:
    """Complete distributed trace."""
    trace_id: str
    spans: List[Span] = field(default_factory=list)
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    duration: Optional[float] = None
    
    def add_span(self, span: Span) -> None:
        """Add a span to the trace."""
        self.spans.append(span)
        
        # Update trace timing
        if self.start_time is None or span.start_time < self.start_time:
            self.start_time = span.start_time
        
        if span.end_time:
            if self.end_time is None or span.end_time > self.end_time:
                self.end_time = span.end_time
        
        # Calculate duration if both start and end times are available
        if self.start_time and self.end_time:
            self.duration = self.end_time - self.start_time
    
    def get_root_spans(self) -> List[Span]:
        """Get root spans (spans without parents)."""
        return [span for span in self.spans if span.parent_span_id is None]
    
    def get_children(self, parent_span_id: str) -> List[Span]:
        """Get child spans of a parent span."""
        return [span for span in self.spans if span.parent_span_id == parent_span_id]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert trace to dictionary format."""
        return {
            'traceId': self.trace_id,
            'spans': [span.to_dict() for span in self.spans],
            'startTime': self.start_time,
            'endTime': self.end_time,
            'duration': self.duration,
            'spanCount': len(self.spans)
        }


class DistributedTracer:
    """
    Distributed tracing system for ObsidianOS.
    
    Provides comprehensive request flow analysis across all system components
    with automatic trace correlation and performance analysis.
    """
    
    def __init__(self, service_name: str = "obsidian_os"):
        """Initialize distributed tracer."""
        self.service_name = service_name
        self.logger = get_component_logger("distributed_tracer")
        
        # Active spans and traces
        self.active_spans: Dict[str, Span] = {}
        self.completed_traces: Dict[str, Trace] = {}
        self.trace_lock = threading.RLock()
        
        # Trace storage (in-memory with size limit)
        self.max_traces = 1000
        self.trace_queue = deque(maxlen=self.max_traces)
        
        # Sampling configuration
        self.sampling_rate = 1.0  # Sample all traces by default
        
        # Trace exporters
        self.exporters: List[Callable[[Trace], None]] = []
        
        # Background tasks
        self.export_task: Optional[asyncio.Task] = None
        self.cleanup_task: Optional[asyncio.Task] = None
        self.shutdown_event = asyncio.Event()
        
        # Performance metrics
        self.trace_stats = {
            'traces_created': 0,
            'spans_created': 0,
            'traces_exported': 0,
            'export_errors': 0
        }
        
        self.logger.info(f"Distributed tracer initialized for service: {service_name}")
    
    async def start(self) -> None:
        """Start the distributed tracer."""
        try:
            # Start background tasks
            self.export_task = asyncio.create_task(self._export_loop())
            self.cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            self.logger.info("Distributed tracer started")
            
        except Exception as e:
            self.logger.error(f"Failed to start distributed tracer: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the distributed tracer."""
        try:
            self.shutdown_event.set()
            
            # Cancel background tasks
            if self.export_task:
                self.export_task.cancel()
                try:
                    await self.export_task
                except asyncio.CancelledError:
                    pass
            
            if self.cleanup_task:
                self.cleanup_task.cancel()
                try:
                    await self.cleanup_task
                except asyncio.CancelledError:
                    pass
            
            # Export remaining traces
            await self._export_pending_traces()
            
            self.logger.info("Distributed tracer stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping distributed tracer: {e}")
    
    def start_span(self, 
                   operation_name: str,
                   component_id: str,
                   context: Optional[TraceContext] = None,
                   kind: SpanKind = SpanKind.INTERNAL,
                   tags: Optional[Dict[str, Any]] = None) -> Span:
        """Start a new span."""
        try:
            # Create trace context if not provided
            if context is None:
                context = TraceContext(
                    trace_id=str(uuid.uuid4()),
                    span_id=str(uuid.uuid4())
                )
            
            # Create span
            span = Span(
                trace_id=context.trace_id,
                span_id=context.span_id,
                parent_span_id=context.parent_span_id,
                operation_name=operation_name,
                component_id=component_id,
                start_time=time.time(),
                kind=kind,
                tags=tags or {}
            )
            
            # Add default tags
            span.add_tag('service.name', self.service_name)
            span.add_tag('component.id', component_id)
            span.add_tag('span.kind', kind.value)
            
            # Store active span
            with self.trace_lock:
                self.active_spans[span.span_id] = span
                self.trace_stats['spans_created'] += 1
            
            self.logger.debug(f"Started span: {operation_name} ({span.span_id})")
            return span
            
        except Exception as e:
            self.logger.error(f"Error starting span {operation_name}: {e}")
            raise
    
    def finish_span(self, span: Span, status: SpanStatus = SpanStatus.OK) -> None:
        """Finish a span and add it to the trace."""
        try:
            # Finish the span
            span.finish(status)
            
            with self.trace_lock:
                # Remove from active spans
                self.active_spans.pop(span.span_id, None)
                
                # Add to trace
                trace_id = span.trace_id
                if trace_id not in self.completed_traces:
                    self.completed_traces[trace_id] = Trace(trace_id=trace_id)
                    self.trace_stats['traces_created'] += 1
                
                self.completed_traces[trace_id].add_span(span)
                
                # Check if trace is complete (no more active spans for this trace)
                active_spans_for_trace = [
                    s for s in self.active_spans.values() 
                    if s.trace_id == trace_id
                ]
                
                if not active_spans_for_trace:
                    # Trace is complete, queue for export
                    completed_trace = self.completed_traces.pop(trace_id)
                    self.trace_queue.append(completed_trace)
            
            self.logger.debug(f"Finished span: {span.operation_name} ({span.span_id})")
            
        except Exception as e:
            self.logger.error(f"Error finishing span {span.span_id}: {e}")
    
    def get_active_context(self, span_id: str) -> Optional[TraceContext]:
        """Get trace context for an active span."""
        with self.trace_lock:
            span = self.active_spans.get(span_id)
            if span:
                return TraceContext(
                    trace_id=span.trace_id,
                    span_id=span.span_id,
                    parent_span_id=span.parent_span_id
                )
        return None
    
    def create_child_span(self, 
                         parent_span: Span,
                         operation_name: str,
                         component_id: str,
                         kind: SpanKind = SpanKind.INTERNAL,
                         tags: Optional[Dict[str, Any]] = None) -> Span:
        """Create a child span from a parent span."""
        context = TraceContext(
            trace_id=parent_span.trace_id,
            span_id=str(uuid.uuid4()),
            parent_span_id=parent_span.span_id
        )
        
        return self.start_span(
            operation_name=operation_name,
            component_id=component_id,
            context=context,
            kind=kind,
            tags=tags
        )
    
    def add_exporter(self, exporter: Callable[[Trace], None]) -> None:
        """Add a trace exporter."""
        self.exporters.append(exporter)
        self.logger.info(f"Added trace exporter: {exporter.__name__}")
    
    def get_trace(self, trace_id: str) -> Optional[Trace]:
        """Get a completed trace by ID."""
        # Check completed traces first
        with self.trace_lock:
            if trace_id in self.completed_traces:
                return self.completed_traces[trace_id]
        
        # Check trace queue
        for trace in self.trace_queue:
            if trace.trace_id == trace_id:
                return trace
        
        return None
    
    def get_recent_traces(self, limit: int = 100) -> List[Trace]:
        """Get recent completed traces."""
        traces = list(self.trace_queue)
        return traces[-limit:] if len(traces) > limit else traces
    
    def get_trace_statistics(self) -> Dict[str, Any]:
        """Get tracing statistics."""
        with self.trace_lock:
            active_traces = len(set(span.trace_id for span in self.active_spans.values()))
            
            return {
                **self.trace_stats,
                'active_spans': len(self.active_spans),
                'active_traces': active_traces,
                'completed_traces_queued': len(self.trace_queue),
                'exporters_count': len(self.exporters)
            }
    
    async def _export_loop(self) -> None:
        """Background loop for exporting traces."""
        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(5.0)  # Export every 5 seconds
                
                if self.shutdown_event.is_set():
                    break
                
                await self._export_pending_traces()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in export loop: {e}")
    
    async def _export_pending_traces(self) -> None:
        """Export all pending traces."""
        if not self.exporters or not self.trace_queue:
            return
        
        # Get traces to export
        traces_to_export = []
        while self.trace_queue and len(traces_to_export) < 100:  # Batch size
            traces_to_export.append(self.trace_queue.popleft())
        
        # Export traces
        for trace in traces_to_export:
            for exporter in self.exporters:
                try:
                    exporter(trace)
                    self.trace_stats['traces_exported'] += 1
                except Exception as e:
                    self.logger.error(f"Error exporting trace {trace.trace_id}: {e}")
                    self.trace_stats['export_errors'] += 1
    
    async def _cleanup_loop(self) -> None:
        """Background loop for cleaning up old data."""
        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(300.0)  # Cleanup every 5 minutes
                
                if self.shutdown_event.is_set():
                    break
                
                await self._cleanup_old_data()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in cleanup loop: {e}")
    
    async def _cleanup_old_data(self) -> None:
        """Clean up old spans and traces."""
        current_time = time.time()
        cleanup_threshold = 3600.0  # 1 hour
        
        with self.trace_lock:
            # Clean up old active spans (potential memory leak prevention)
            old_spans = [
                span_id for span_id, span in self.active_spans.items()
                if current_time - span.start_time > cleanup_threshold
            ]
            
            for span_id in old_spans:
                span = self.active_spans.pop(span_id)
                span.finish(SpanStatus.TIMEOUT)
                self.logger.warning(f"Cleaned up old active span: {span.operation_name}")
            
            # Clean up old incomplete traces
            old_traces = [
                trace_id for trace_id, trace in self.completed_traces.items()
                if trace.start_time and current_time - trace.start_time > cleanup_threshold
            ]
            
            for trace_id in old_traces:
                trace = self.completed_traces.pop(trace_id)
                self.trace_queue.append(trace)
                self.logger.warning(f"Cleaned up old incomplete trace: {trace_id}")


class SpanContext:
    """Context manager for automatic span lifecycle management."""
    
    def __init__(self, 
                 tracer: DistributedTracer,
                 operation_name: str,
                 component_id: str,
                 context: Optional[TraceContext] = None,
                 kind: SpanKind = SpanKind.INTERNAL,
                 tags: Optional[Dict[str, Any]] = None):
        """Initialize span context."""
        self.tracer = tracer
        self.operation_name = operation_name
        self.component_id = component_id
        self.context = context
        self.kind = kind
        self.tags = tags
        self.span: Optional[Span] = None
    
    def __enter__(self) -> Span:
        """Start the span."""
        self.span = self.tracer.start_span(
            operation_name=self.operation_name,
            component_id=self.component_id,
            context=self.context,
            kind=self.kind,
            tags=self.tags
        )
        return self.span
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Finish the span."""
        if self.span:
            status = SpanStatus.ERROR if exc_type else SpanStatus.OK
            if exc_type:
                self.span.add_log(f"Exception: {exc_val}", level="error")
            self.tracer.finish_span(self.span, status)


# Global distributed tracer instance
_distributed_tracer: Optional[DistributedTracer] = None


def get_distributed_tracer(service_name: str = "obsidian_os") -> DistributedTracer:
    """Get the global distributed tracer instance."""
    global _distributed_tracer
    if _distributed_tracer is None:
        _distributed_tracer = DistributedTracer(service_name)
    return _distributed_tracer


def trace_operation(operation_name: str, 
                   component_id: str,
                   kind: SpanKind = SpanKind.INTERNAL,
                   tags: Optional[Dict[str, Any]] = None):
    """Decorator for automatic operation tracing."""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            tracer = get_distributed_tracer()
            with SpanContext(tracer, operation_name, component_id, kind=kind, tags=tags) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.add_tag('success', True)
                    return result
                except Exception as e:
                    span.add_tag('success', False)
                    span.add_tag('error', str(e))
                    raise
        
        def sync_wrapper(*args, **kwargs):
            tracer = get_distributed_tracer()
            with SpanContext(tracer, operation_name, component_id, kind=kind, tags=tags) as span:
                try:
                    result = func(*args, **kwargs)
                    span.add_tag('success', True)
                    return result
                except Exception as e:
                    span.add_tag('success', False)
                    span.add_tag('error', str(e))
                    raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator