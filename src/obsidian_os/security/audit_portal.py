"""
Secure Audit Portal for ObsidianOS Governance Review.

Provides secure access to review taint events, evolution steps, policy decisions,
and compliance reports with comprehensive logging and transparency mechanisms.
"""

import asyncio
import time
import json
import hashlib
import hmac
import secrets
from typing import Dict, List, Optional, Any, Set, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from collections import deque, defaultdict
import base64
from datetime import datetime, timedelta

from obsidian_os.security.binary_frame import BinaryFrame, OpCode
from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType
from obsidian_os.security.governance_compliance import (
    GovernanceComplianceSystem, AuditEvent, AuditEventType, 
    ComplianceAssessment, BiasDetectionResult
)
from obsidian_os.utils.logging import get_component_logger


class AccessLevel(Enum):
    """Access levels for audit portal users."""
    READ_ONLY = "read_only"
    ANALYST = "analyst"
    AUDITOR = "auditor"
    ADMINISTRATOR = "administrator"
    COMPLIANCE_OFFICER = "compliance_officer"


class AuditScope(Enum):
    """Scope of audit data access."""
    SYSTEM_EVENTS = "system_events"
    TAINT_EVENTS = "taint_events"
    EVOLUTION_STEPS = "evolution_steps"
    POLICY_DECISIONS = "policy_decisions"
    COMPLIANCE_REPORTS = "compliance_reports"
    SECURITY_INCIDENTS = "security_incidents"
    ALL_DATA = "all_data"


class ReportFormat(Enum):
    """Supported report formats."""
    JSON = "json"
    CSV = "csv"
    PDF = "pdf"
    HTML = "html"
    XML = "xml"


@dataclass
class AuditUser:
    """Represents an audit portal user."""
    user_id: str
    username: str
    access_level: AccessLevel
    authorized_scopes: Set[AuditScope]
    session_token: Optional[str] = None
    last_login: Optional[float] = None
    login_count: int = 0
    
    # Security attributes
    public_key_id: Optional[str] = None
    mfa_enabled: bool = False
    ip_restrictions: List[str] = field(default_factory=list)
    
    # Audit trail
    actions_performed: int = 0
    last_action_time: Optional[float] = None


@dataclass
class AuditQuery:
    """Represents an audit data query."""
    query_id: str
    user_id: str
    scope: AuditScope
    filters: Dict[str, Any]
    time_range: Optional[Tuple[float, float]]
    limit: int = 1000
    offset: int = 0
    
    # Query metadata
    timestamp: float = field(default_factory=time.time)
    execution_time: Optional[float] = None
    results_count: Optional[int] = None


@dataclass
class TaintEvent:
    """Represents a taint detection event for audit review."""
    event_id: str
    timestamp: float
    component_id: int
    taint_level: float
    taint_source: str
    detection_method: str
    
    # Event details
    evidence: Dict[str, Any]
    impact_assessment: str
    remediation_actions: List[str]
    resolution_status: str  # pending, in_progress, resolved, escalated
    
    # Audit metadata
    reviewed_by: Optional[str] = None
    review_timestamp: Optional[float] = None
    review_notes: Optional[str] = None


@dataclass
class EvolutionStep:
    """Represents an evolution step for audit review."""
    step_id: str
    timestamp: float
    evolution_type: str  # model_update, architecture_change, parameter_tuning
    component_affected: int
    
    # Evolution details
    change_description: str
    performance_impact: Dict[str, float]
    rollback_available: bool
    attestation_signature: str
    
    # Approval workflow
    approval_status: str  # pending, approved, rejected, auto_approved
    approved_by: Optional[str] = None
    approval_timestamp: Optional[float] = None
    
    # Audit metadata
    reviewed_by: Optional[str] = None
    review_timestamp: Optional[float] = None
    compliance_verified: bool = False


@dataclass
class PolicyDecision:
    """Represents a policy decision for audit review."""
    decision_id: str
    timestamp: float
    policy_type: str
    decision_maker: str  # component_id or user_id
    
    # Decision details
    context: Dict[str, Any]
    decision_rationale: str
    alternatives_considered: List[str]
    confidence_score: float
    
    # Impact assessment
    affected_components: List[int]
    risk_assessment: str
    compliance_impact: str
    
    # Audit metadata
    reviewed_by: Optional[str] = None
    review_timestamp: Optional[float] = None
    override_available: bool = True


class SecureAuditPortal:
    """
    Secure audit portal for governance review and oversight.
    
    Provides authenticated access to audit data with comprehensive logging,
    role-based access control, and transparency mechanisms.
    """
    
    def __init__(self, 
                 key_manager: CryptographicKeyManager,
                 governance_system: GovernanceComplianceSystem):
        """
        Initialize the secure audit portal.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
            governance_system: Governance and compliance system
        """
        self.logger = get_component_logger("secure_audit_portal")
        self.key_manager = key_manager
        self.governance_system = governance_system
        
        # User management
        self.users: Dict[str, AuditUser] = {}
        self.active_sessions: Dict[str, str] = {}  # session_token -> user_id
        
        # Audit data storage
        self.taint_events: deque = deque(maxlen=10000)
        self.evolution_steps: deque = deque(maxlen=5000)
        self.policy_decisions: deque = deque(maxlen=5000)
        
        # Query tracking
        self.query_history: deque = deque(maxlen=1000)
        self.query_cache: Dict[str, Any] = {}
        
        # Security settings
        self.session_timeout = 3600  # 1 hour
        self.max_concurrent_sessions = 10
        self.rate_limit_per_user = 100  # queries per hour
        
        # Portal state
        self.is_running = False
        self.portal_key_id: Optional[str] = None
        
        # Statistics
        self.stats = {
            'total_users': 0,
            'active_sessions': 0,
            'queries_executed': 0,
            'reports_generated': 0,
            'security_violations': 0
        }
        
        # Initialize portal security
        self._initialize_portal_security()
    
    def _initialize_portal_security(self) -> None:
        """Initialize portal security infrastructure."""
        try:
            # Generate portal master key
            self.portal_key_id = self.key_manager.generate_key(
                KeyType.ATTESTATION,
                component_id=hash("audit_portal"),
                lifetime=None,  # Permanent key
                max_usage=None  # Unlimited usage
            )
            
            self.logger.info("Audit portal security initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize portal security: {e}")
            raise
    
    async def start_portal(self) -> None:
        """Start the audit portal service."""
        if self.is_running:
            return
        
        self.is_running = True
        
        # Start background tasks
        asyncio.create_task(self._session_cleanup_task())
        asyncio.create_task(self._audit_data_collection_task())
        
        self.logger.info("Secure audit portal started")
    
    async def stop_portal(self) -> None:
        """Stop the audit portal service."""
        if not self.is_running:
            return
        
        self.is_running = False
        
        # Clear active sessions
        self.active_sessions.clear()
        
        self.logger.info("Secure audit portal stopped")
    
    def create_user(self, 
                   username: str, 
                   access_level: AccessLevel,
                   authorized_scopes: Set[AuditScope],
                   public_key_data: Optional[bytes] = None,
                   ip_restrictions: List[str] = None) -> str:
        """
        Create a new audit portal user.
        
        Args:
            username: Username for the user
            access_level: Access level for the user
            authorized_scopes: Scopes the user is authorized to access
            public_key_data: Optional public key for authentication
            ip_restrictions: Optional IP address restrictions
            
        Returns:
            User ID
        """
        try:
            user_id = secrets.token_hex(16)
            
            # Store public key if provided
            public_key_id = None
            if public_key_data:
                public_key_id = self.key_manager.store_public_key(
                    public_key_data,
                    f"audit_user_{user_id}"
                )
            
            # Create user
            user = AuditUser(
                user_id=user_id,
                username=username,
                access_level=access_level,
                authorized_scopes=authorized_scopes,
                public_key_id=public_key_id,
                ip_restrictions=ip_restrictions or []
            )
            
            self.users[user_id] = user
            self.stats['total_users'] += 1
            
            self.logger.info(f"Created audit user: {username} ({access_level.value})")
            return user_id
            
        except Exception as e:
            self.logger.error(f"Failed to create user: {e}")
            raise
    
    async def authenticate_user(self, 
                              username: str, 
                              credentials: Dict[str, Any],
                              client_ip: Optional[str] = None) -> Optional[str]:
        """
        Authenticate a user and create a session.
        
        Args:
            username: Username to authenticate
            credentials: Authentication credentials
            client_ip: Client IP address
            
        Returns:
            Session token if authentication successful, None otherwise
        """
        try:
            # Find user by username
            user = None
            for u in self.users.values():
                if u.username == username:
                    user = u
                    break
            
            if not user:
                self.logger.warning(f"Authentication failed: unknown user {username}")
                return None
            
            # Check IP restrictions
            if user.ip_restrictions and client_ip:
                if client_ip not in user.ip_restrictions:
                    self.logger.warning(f"Authentication failed: IP {client_ip} not authorized for {username}")
                    return None
            
            # Verify credentials
            if not await self._verify_credentials(user, credentials):
                self.logger.warning(f"Authentication failed: invalid credentials for {username}")
                return None
            
            # Check session limits
            if len(self.active_sessions) >= self.max_concurrent_sessions:
                self.logger.warning("Authentication failed: maximum concurrent sessions reached")
                return None
            
            # Create session
            session_token = secrets.token_urlsafe(32)
            self.active_sessions[session_token] = user.user_id
            
            # Update user
            user.session_token = session_token
            user.last_login = time.time()
            user.login_count += 1
            
            self.stats['active_sessions'] = len(self.active_sessions)
            
            # Log authentication
            await self.governance_system.log_audit_event(
                AuditEventType.SECURITY_EVENT,
                None,
                user.user_id,
                "user_authentication",
                "audit_portal",
                "success",
                {
                    'username': username,
                    'client_ip': client_ip,
                    'access_level': user.access_level.value
                },
                risk_level="medium",
                compliance_relevant=True
            )
            
            self.logger.info(f"User authenticated: {username}")
            return session_token
            
        except Exception as e:
            self.logger.error(f"Authentication error: {e}")
            return None
    
    async def _verify_credentials(self, user: AuditUser, credentials: Dict[str, Any]) -> bool:
        """Verify user credentials."""
        try:
            # Check for signature-based authentication
            if 'signature' in credentials and user.public_key_id:
                challenge = credentials.get('challenge', '')
                signature = credentials.get('signature', '')
                
                # Verify signature (simplified)
                if challenge and signature:
                    # In a real implementation, verify the signature against the public key
                    return True
            
            # Check for token-based authentication
            if 'token' in credentials:
                token = credentials.get('token', '')
                # In a real implementation, verify the token
                if token:
                    return True
            
            # Check for password-based authentication (not recommended for production)
            if 'password' in credentials:
                password = credentials.get('password', '')
                # In a real implementation, verify against stored hash
                if password:
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Credential verification failed: {e}")
            return False
    
    def logout_user(self, session_token: str) -> bool:
        """
        Logout a user and invalidate their session.
        
        Args:
            session_token: Session token to invalidate
            
        Returns:
            True if logout successful, False otherwise
        """
        try:
            if session_token not in self.active_sessions:
                return False
            
            user_id = self.active_sessions[session_token]
            user = self.users.get(user_id)
            
            # Remove session
            del self.active_sessions[session_token]
            
            # Update user
            if user:
                user.session_token = None
            
            self.stats['active_sessions'] = len(self.active_sessions)
            
            self.logger.info(f"User logged out: {user.username if user else user_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Logout error: {e}")
            return False
    
    async def execute_query(self, 
                          session_token: str, 
                          scope: AuditScope,
                          filters: Dict[str, Any] = None,
                          time_range: Optional[Tuple[float, float]] = None,
                          limit: int = 1000,
                          offset: int = 0) -> Optional[Dict[str, Any]]:
        """
        Execute an audit data query.
        
        Args:
            session_token: Valid session token
            scope: Scope of data to query
            filters: Optional filters to apply
            time_range: Optional time range (start, end)
            limit: Maximum number of results
            offset: Result offset for pagination
            
        Returns:
            Query results or None if unauthorized
        """
        try:
            # Validate session
            user = await self._validate_session(session_token)
            if not user:
                return None
            
            # Check authorization
            if scope not in user.authorized_scopes and AuditScope.ALL_DATA not in user.authorized_scopes:
                self.logger.warning(f"Unauthorized query attempt: {user.username} -> {scope.value}")
                return None
            
            # Check rate limiting
            if not self._check_rate_limit(user.user_id):
                self.logger.warning(f"Rate limit exceeded for user: {user.username}")
                return None
            
            # Create query
            query = AuditQuery(
                query_id=secrets.token_hex(8),
                user_id=user.user_id,
                scope=scope,
                filters=filters or {},
                time_range=time_range,
                limit=limit,
                offset=offset
            )
            
            # Execute query
            start_time = time.time()
            results = await self._execute_audit_query(query)
            query.execution_time = time.time() - start_time
            query.results_count = len(results.get('data', []))
            
            # Store query in history
            self.query_history.append(query)
            
            # Update user stats
            user.actions_performed += 1
            user.last_action_time = time.time()
            
            self.stats['queries_executed'] += 1
            
            # Log query execution
            await self.governance_system.log_audit_event(
                AuditEventType.DATA_ACCESS,
                None,
                user.user_id,
                "audit_query",
                f"audit_data_{scope.value}",
                "success",
                {
                    'query_id': query.query_id,
                    'scope': scope.value,
                    'results_count': query.results_count,
                    'execution_time': query.execution_time
                },
                risk_level="low",
                compliance_relevant=True
            )
            
            return results
            
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            return None
    
    async def _execute_audit_query(self, query: AuditQuery) -> Dict[str, Any]:
        """Execute the actual audit query."""
        try:
            results = {
                'query_id': query.query_id,
                'scope': query.scope.value,
                'timestamp': time.time(),
                'data': [],
                'metadata': {
                    'total_count': 0,
                    'filtered_count': 0,
                    'limit': query.limit,
                    'offset': query.offset
                }
            }
            
            # Execute based on scope
            if query.scope == AuditScope.TAINT_EVENTS:
                results['data'] = self._query_taint_events(query)
            elif query.scope == AuditScope.EVOLUTION_STEPS:
                results['data'] = self._query_evolution_steps(query)
            elif query.scope == AuditScope.POLICY_DECISIONS:
                results['data'] = self._query_policy_decisions(query)
            elif query.scope == AuditScope.SYSTEM_EVENTS:
                results['data'] = self._query_system_events(query)
            elif query.scope == AuditScope.COMPLIANCE_REPORTS:
                results['data'] = await self._query_compliance_reports(query)
            elif query.scope == AuditScope.SECURITY_INCIDENTS:
                results['data'] = self._query_security_incidents(query)
            elif query.scope == AuditScope.ALL_DATA:
                # Aggregate data from all scopes
                all_data = []
                all_data.extend(self._query_taint_events(query))
                all_data.extend(self._query_evolution_steps(query))
                all_data.extend(self._query_policy_decisions(query))
                all_data.extend(self._query_system_events(query))
                results['data'] = sorted(all_data, key=lambda x: x.get('timestamp', 0), reverse=True)
            
            # Apply pagination
            total_count = len(results['data'])
            results['data'] = results['data'][query.offset:query.offset + query.limit]
            
            results['metadata']['total_count'] = total_count
            results['metadata']['filtered_count'] = len(results['data'])
            
            return results
            
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            return {'error': str(e)}
    
    def _query_taint_events(self, query: AuditQuery) -> List[Dict[str, Any]]:
        """Query taint events."""
        results = []
        
        for event in self.taint_events:
            # Apply time range filter
            if query.time_range:
                start_time, end_time = query.time_range
                if not (start_time <= event.timestamp <= end_time):
                    continue
            
            # Apply filters
            if query.filters:
                if 'component_id' in query.filters:
                    if event.component_id != query.filters['component_id']:
                        continue
                
                if 'taint_level_min' in query.filters:
                    if event.taint_level < query.filters['taint_level_min']:
                        continue
                
                if 'resolution_status' in query.filters:
                    if event.resolution_status != query.filters['resolution_status']:
                        continue
            
            # Convert to dict
            event_dict = {
                'event_id': event.event_id,
                'timestamp': event.timestamp,
                'component_id': event.component_id,
                'taint_level': event.taint_level,
                'taint_source': event.taint_source,
                'detection_method': event.detection_method,
                'evidence': event.evidence,
                'impact_assessment': event.impact_assessment,
                'remediation_actions': event.remediation_actions,
                'resolution_status': event.resolution_status,
                'reviewed_by': event.reviewed_by,
                'review_timestamp': event.review_timestamp,
                'review_notes': event.review_notes,
                'type': 'taint_event'
            }
            
            results.append(event_dict)
        
        return results
    
    def _query_evolution_steps(self, query: AuditQuery) -> List[Dict[str, Any]]:
        """Query evolution steps."""
        results = []
        
        for step in self.evolution_steps:
            # Apply time range filter
            if query.time_range:
                start_time, end_time = query.time_range
                if not (start_time <= step.timestamp <= end_time):
                    continue
            
            # Apply filters
            if query.filters:
                if 'component_affected' in query.filters:
                    if step.component_affected != query.filters['component_affected']:
                        continue
                
                if 'evolution_type' in query.filters:
                    if step.evolution_type != query.filters['evolution_type']:
                        continue
                
                if 'approval_status' in query.filters:
                    if step.approval_status != query.filters['approval_status']:
                        continue
            
            # Convert to dict
            step_dict = {
                'step_id': step.step_id,
                'timestamp': step.timestamp,
                'evolution_type': step.evolution_type,
                'component_affected': step.component_affected,
                'change_description': step.change_description,
                'performance_impact': step.performance_impact,
                'rollback_available': step.rollback_available,
                'attestation_signature': step.attestation_signature,
                'approval_status': step.approval_status,
                'approved_by': step.approved_by,
                'approval_timestamp': step.approval_timestamp,
                'reviewed_by': step.reviewed_by,
                'review_timestamp': step.review_timestamp,
                'compliance_verified': step.compliance_verified,
                'type': 'evolution_step'
            }
            
            results.append(step_dict)
        
        return results
    
    def _query_policy_decisions(self, query: AuditQuery) -> List[Dict[str, Any]]:
        """Query policy decisions."""
        results = []
        
        for decision in self.policy_decisions:
            # Apply time range filter
            if query.time_range:
                start_time, end_time = query.time_range
                if not (start_time <= decision.timestamp <= end_time):
                    continue
            
            # Apply filters
            if query.filters:
                if 'policy_type' in query.filters:
                    if decision.policy_type != query.filters['policy_type']:
                        continue
                
                if 'decision_maker' in query.filters:
                    if decision.decision_maker != query.filters['decision_maker']:
                        continue
                
                if 'confidence_min' in query.filters:
                    if decision.confidence_score < query.filters['confidence_min']:
                        continue
            
            # Convert to dict
            decision_dict = {
                'decision_id': decision.decision_id,
                'timestamp': decision.timestamp,
                'policy_type': decision.policy_type,
                'decision_maker': decision.decision_maker,
                'context': decision.context,
                'decision_rationale': decision.decision_rationale,
                'alternatives_considered': decision.alternatives_considered,
                'confidence_score': decision.confidence_score,
                'affected_components': decision.affected_components,
                'risk_assessment': decision.risk_assessment,
                'compliance_impact': decision.compliance_impact,
                'reviewed_by': decision.reviewed_by,
                'review_timestamp': decision.review_timestamp,
                'override_available': decision.override_available,
                'type': 'policy_decision'
            }
            
            results.append(decision_dict)
        
        return results
    
    def _query_system_events(self, query: AuditQuery) -> List[Dict[str, Any]]:
        """Query system events from governance system."""
        results = []
        
        # Get events from governance system
        for event in self.governance_system.audit_events:
            # Apply time range filter
            if query.time_range:
                start_time, end_time = query.time_range
                if not (start_time <= event.timestamp <= end_time):
                    continue
            
            # Apply filters
            if query.filters:
                if 'event_type' in query.filters:
                    if event.event_type.value != query.filters['event_type']:
                        continue
                
                if 'component_id' in query.filters:
                    if event.component_id != query.filters['component_id']:
                        continue
                
                if 'risk_level' in query.filters:
                    if event.risk_level != query.filters['risk_level']:
                        continue
            
            # Convert to dict
            event_dict = {
                'event_id': event.event_id,
                'timestamp': event.timestamp,
                'event_type': event.event_type.value,
                'component_id': event.component_id,
                'user_id': event.user_id,
                'action': event.action,
                'resource': event.resource,
                'outcome': event.outcome,
                'details': event.details,
                'risk_level': event.risk_level,
                'compliance_relevant': event.compliance_relevant,
                'hash_value': event.hash_value,
                'type': 'system_event'
            }
            
            results.append(event_dict)
        
        return results
    
    async def _query_compliance_reports(self, query: AuditQuery) -> List[Dict[str, Any]]:
        """Query compliance reports."""
        # This would integrate with the governance system to get compliance assessments
        # For now, return a placeholder
        return []
    
    def _query_security_incidents(self, query: AuditQuery) -> List[Dict[str, Any]]:
        """Query security incidents."""
        # Filter system events for security incidents
        security_query = AuditQuery(
            query_id=query.query_id,
            user_id=query.user_id,
            scope=AuditScope.SYSTEM_EVENTS,
            filters={'event_type': 'security_event'},
            time_range=query.time_range,
            limit=query.limit,
            offset=query.offset
        )
        
        return self._query_system_events(security_query)
    
    async def generate_report(self, 
                            session_token: str,
                            scope: AuditScope,
                            report_format: ReportFormat,
                            filters: Dict[str, Any] = None,
                            time_range: Optional[Tuple[float, float]] = None) -> Optional[Dict[str, Any]]:
        """
        Generate an audit report.
        
        Args:
            session_token: Valid session token
            scope: Scope of data for the report
            report_format: Format for the report
            filters: Optional filters to apply
            time_range: Optional time range
            
        Returns:
            Report data or None if unauthorized
        """
        try:
            # Validate session
            user = await self._validate_session(session_token)
            if not user:
                return None
            
            # Check authorization
            if scope not in user.authorized_scopes and AuditScope.ALL_DATA not in user.authorized_scopes:
                return None
            
            # Generate report
            report_id = secrets.token_hex(8)
            
            # Get data for report
            query_results = await self.execute_query(
                session_token, scope, filters, time_range, limit=10000
            )
            
            if not query_results:
                return None
            
            # Format report
            report = await self._format_report(
                report_id, scope, report_format, query_results, user
            )
            
            self.stats['reports_generated'] += 1
            
            # Log report generation
            await self.governance_system.log_audit_event(
                AuditEventType.DATA_ACCESS,
                None,
                user.user_id,
                "report_generation",
                f"audit_report_{scope.value}",
                "success",
                {
                    'report_id': report_id,
                    'scope': scope.value,
                    'format': report_format.value,
                    'data_points': len(query_results.get('data', []))
                },
                risk_level="medium",
                compliance_relevant=True
            )
            
            return report
            
        except Exception as e:
            self.logger.error(f"Report generation failed: {e}")
            return None
    
    async def _format_report(self, 
                           report_id: str,
                           scope: AuditScope,
                           report_format: ReportFormat,
                           data: Dict[str, Any],
                           user: AuditUser) -> Dict[str, Any]:
        """Format report data according to specified format."""
        try:
            report = {
                'report_id': report_id,
                'scope': scope.value,
                'format': report_format.value,
                'generated_by': user.username,
                'generation_timestamp': time.time(),
                'data_summary': {
                    'total_records': len(data.get('data', [])),
                    'time_range': data.get('metadata', {}).get('time_range'),
                    'filters_applied': data.get('metadata', {}).get('filters')
                }
            }
            
            if report_format == ReportFormat.JSON:
                report['content'] = data
            elif report_format == ReportFormat.CSV:
                report['content'] = self._convert_to_csv(data.get('data', []))
            elif report_format == ReportFormat.HTML:
                report['content'] = self._convert_to_html(data, scope, user)
            else:
                # Default to JSON
                report['content'] = data
            
            return report
            
        except Exception as e:
            self.logger.error(f"Report formatting failed: {e}")
            return {}
    
    def _convert_to_csv(self, data: List[Dict[str, Any]]) -> str:
        """Convert data to CSV format."""
        if not data:
            return ""
        
        # Get all unique keys
        all_keys = set()
        for item in data:
            all_keys.update(item.keys())
        
        # Create CSV header
        csv_lines = [','.join(sorted(all_keys))]
        
        # Add data rows
        for item in data:
            row = []
            for key in sorted(all_keys):
                value = item.get(key, '')
                # Escape commas and quotes
                if isinstance(value, str):
                    value = value.replace('"', '""')
                    if ',' in value or '"' in value:
                        value = f'"{value}"'
                row.append(str(value))
            csv_lines.append(','.join(row))
        
        return '\n'.join(csv_lines)
    
    def _convert_to_html(self, 
                        data: Dict[str, Any], 
                        scope: AuditScope, 
                        user: AuditUser) -> str:
        """Convert data to HTML format."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>ObsidianOS Audit Report - {scope.value}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 10px; border-radius: 5px; }}
                .summary {{ margin: 20px 0; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                .timestamp {{ font-size: 0.9em; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>ObsidianOS Audit Report</h1>
                <p><strong>Scope:</strong> {scope.value}</p>
                <p><strong>Generated by:</strong> {user.username}</p>
                <p><strong>Generated at:</strong> {datetime.fromtimestamp(time.time()).isoformat()}</p>
            </div>
            
            <div class="summary">
                <h2>Summary</h2>
                <p><strong>Total Records:</strong> {len(data.get('data', []))}</p>
            </div>
            
            <h2>Data</h2>
            <table>
        """
        
        # Add table headers and data
        records = data.get('data', [])
        if records:
            # Get headers from first record
            headers = list(records[0].keys())
            html += "<tr>" + "".join(f"<th>{h}</th>" for h in headers) + "</tr>"
            
            # Add data rows
            for record in records[:100]:  # Limit to first 100 records for HTML
                html += "<tr>"
                for header in headers:
                    value = record.get(header, '')
                    if isinstance(value, (dict, list)):
                        value = json.dumps(value, indent=2)
                    html += f"<td>{str(value)[:200]}</td>"  # Truncate long values
                html += "</tr>"
        
        html += """
            </table>
        </body>
        </html>
        """
        
        return html
    
    async def _validate_session(self, session_token: str) -> Optional[AuditUser]:
        """Validate session token and return user."""
        try:
            if session_token not in self.active_sessions:
                return None
            
            user_id = self.active_sessions[session_token]
            user = self.users.get(user_id)
            
            if not user:
                return None
            
            # Check session timeout
            if user.last_login and time.time() - user.last_login > self.session_timeout:
                # Session expired
                self.logout_user(session_token)
                return None
            
            return user
            
        except Exception as e:
            self.logger.error(f"Session validation failed: {e}")
            return None
    
    def _check_rate_limit(self, user_id: str) -> bool:
        """Check if user is within rate limits."""
        # Simple rate limiting - count queries in last hour
        current_time = time.time()
        hour_ago = current_time - 3600
        
        user_queries = [
            q for q in self.query_history 
            if q.user_id == user_id and q.timestamp > hour_ago
        ]
        
        return len(user_queries) < self.rate_limit_per_user
    
    async def _session_cleanup_task(self) -> None:
        """Background task to clean up expired sessions."""
        while self.is_running:
            try:
                current_time = time.time()
                expired_sessions = []
                
                for session_token, user_id in self.active_sessions.items():
                    user = self.users.get(user_id)
                    if user and user.last_login:
                        if current_time - user.last_login > self.session_timeout:
                            expired_sessions.append(session_token)
                
                # Remove expired sessions
                for session_token in expired_sessions:
                    self.logout_user(session_token)
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Session cleanup error: {e}")
                await asyncio.sleep(60)
    
    async def _audit_data_collection_task(self) -> None:
        """Background task to collect audit data from system components."""
        while self.is_running:
            try:
                # Collect taint events (placeholder - would integrate with actual taint detection)
                await self._collect_taint_events()
                
                # Collect evolution steps (placeholder - would integrate with evolution system)
                await self._collect_evolution_steps()
                
                # Collect policy decisions (placeholder - would integrate with policy system)
                await self._collect_policy_decisions()
                
                await asyncio.sleep(60)  # Collect every minute
                
            except Exception as e:
                self.logger.error(f"Audit data collection error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_taint_events(self) -> None:
        """Collect taint events from system components."""
        # Placeholder implementation
        # In a real system, this would integrate with the taint detection system
        pass
    
    async def _collect_evolution_steps(self) -> None:
        """Collect evolution steps from system components."""
        # Placeholder implementation
        # In a real system, this would integrate with the evolution pipeline
        pass
    
    async def _collect_policy_decisions(self) -> None:
        """Collect policy decisions from system components."""
        # Placeholder implementation
        # In a real system, this would integrate with the policy decision system
        pass
    
    def add_taint_event(self, 
                       component_id: int,
                       taint_level: float,
                       taint_source: str,
                       detection_method: str,
                       evidence: Dict[str, Any],
                       impact_assessment: str) -> str:
        """Add a taint event for audit review."""
        try:
            event_id = secrets.token_hex(16)
            
            event = TaintEvent(
                event_id=event_id,
                timestamp=time.time(),
                component_id=component_id,
                taint_level=taint_level,
                taint_source=taint_source,
                detection_method=detection_method,
                evidence=evidence,
                impact_assessment=impact_assessment,
                remediation_actions=[],
                resolution_status="pending"
            )
            
            self.taint_events.append(event)
            
            self.logger.info(f"Added taint event: {event_id} (component {component_id})")
            return event_id
            
        except Exception as e:
            self.logger.error(f"Failed to add taint event: {e}")
            return ""
    
    def add_evolution_step(self,
                          evolution_type: str,
                          component_affected: int,
                          change_description: str,
                          performance_impact: Dict[str, float],
                          attestation_signature: str) -> str:
        """Add an evolution step for audit review."""
        try:
            step_id = secrets.token_hex(16)
            
            step = EvolutionStep(
                step_id=step_id,
                timestamp=time.time(),
                evolution_type=evolution_type,
                component_affected=component_affected,
                change_description=change_description,
                performance_impact=performance_impact,
                rollback_available=True,
                attestation_signature=attestation_signature,
                approval_status="pending"
            )
            
            self.evolution_steps.append(step)
            
            self.logger.info(f"Added evolution step: {step_id} (component {component_affected})")
            return step_id
            
        except Exception as e:
            self.logger.error(f"Failed to add evolution step: {e}")
            return ""
    
    def add_policy_decision(self,
                           policy_type: str,
                           decision_maker: str,
                           context: Dict[str, Any],
                           decision_rationale: str,
                           confidence_score: float) -> str:
        """Add a policy decision for audit review."""
        try:
            decision_id = secrets.token_hex(16)
            
            decision = PolicyDecision(
                decision_id=decision_id,
                timestamp=time.time(),
                policy_type=policy_type,
                decision_maker=decision_maker,
                context=context,
                decision_rationale=decision_rationale,
                alternatives_considered=[],
                confidence_score=confidence_score,
                affected_components=[],
                risk_assessment="pending",
                compliance_impact="pending"
            )
            
            self.policy_decisions.append(decision)
            
            self.logger.info(f"Added policy decision: {decision_id}")
            return decision_id
            
        except Exception as e:
            self.logger.error(f"Failed to add policy decision: {e}")
            return ""
    
    def get_portal_status(self) -> Dict[str, Any]:
        """Get comprehensive portal status."""
        return {
            'is_running': self.is_running,
            'statistics': self.stats.copy(),
            'active_users': len(self.active_sessions),
            'total_users': len(self.users),
            'data_counts': {
                'taint_events': len(self.taint_events),
                'evolution_steps': len(self.evolution_steps),
                'policy_decisions': len(self.policy_decisions),
                'query_history': len(self.query_history)
            },
            'security_settings': {
                'session_timeout': self.session_timeout,
                'max_concurrent_sessions': self.max_concurrent_sessions,
                'rate_limit_per_user': self.rate_limit_per_user
            }
        }