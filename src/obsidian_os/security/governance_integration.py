"""
Governance Integration Module for ObsidianOS.

Integrates audit portal, compliance system, and dashboard into a unified
governance framework with comprehensive oversight and accountability mechanisms.
"""

import asyncio
import time
import json
import secrets
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum

from obsidian_os.security.audit_portal import (
    SecureAuditPortal, AccessLevel, AuditScope, TaintEvent, 
    EvolutionStep, PolicyDecision
)
from obsidian_os.security.governance_compliance import (
    GovernanceComplianceSystem, ComplianceFramework, AuditEventType
)
from obsidian_os.interfaces.governance_dashboard import GovernanceDashboard
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class GovernanceRole(Enum):
    """Governance roles for different types of oversight."""
    SYSTEM_ADMINISTRATOR = "system_administrator"
    COMPLIANCE_OFFICER = "compliance_officer"
    SECURITY_AUDITOR = "security_auditor"
    DATA_PROTECTION_OFFICER = "data_protection_officer"
    AI_ETHICS_REVIEWER = "ai_ethics_reviewer"
    EXTERNAL_AUDITOR = "external_auditor"


class GovernanceAction(Enum):
    """Types of governance actions that can be performed."""
    REVIEW_TAINT_EVENT = "review_taint_event"
    APPROVE_EVOLUTION_STEP = "approve_evolution_step"
    OVERRIDE_POLICY_DECISION = "override_policy_decision"
    GENERATE_COMPLIANCE_REPORT = "generate_compliance_report"
    ACKNOWLEDGE_VIOLATION = "acknowledge_violation"
    ESCALATE_INCIDENT = "escalate_incident"
    APPROVE_SYSTEM_CHANGE = "approve_system_change"


@dataclass
class GovernanceWorkflow:
    """Represents a governance workflow for review and approval."""
    workflow_id: str
    workflow_type: str
    title: str
    description: str
    
    # Workflow state
    status: str  # pending, in_review, approved, rejected, escalated
    priority: str  # low, medium, high, critical
    
    # Participants
    assigned_reviewers: List[str]
    required_approvals: int
    current_approvals: int
    
    # Workflow data
    context_data: Dict[str, Any]
    
    # Timestamps
    created_at: float
    due_date: Optional[float] = None
    completed_at: Optional[float] = None
    
    # Audit trail
    review_comments: List[Dict[str, Any]] = field(default_factory=list)
    actions_taken: List[Dict[str, Any]] = field(default_factory=list)


class GovernanceIntegrationSystem:
    """
    Unified governance integration system for ObsidianOS.
    
    Provides comprehensive oversight, accountability, and transparency
    mechanisms by integrating audit portal, compliance system, and dashboard.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the governance integration system.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
        """
        self.logger = get_component_logger("governance_integration")
        self.key_manager = key_manager
        
        # Initialize core components
        self.governance_system = GovernanceComplianceSystem(key_manager)
        self.audit_portal = SecureAuditPortal(key_manager, self.governance_system)
        self.dashboard = GovernanceDashboard(self.audit_portal, self.governance_system)
        
        # Governance workflows
        self.active_workflows: Dict[str, GovernanceWorkflow] = {}
        self.workflow_templates: Dict[str, Dict[str, Any]] = {}
        
        # Role-based access control
        self.role_permissions: Dict[GovernanceRole, Set[GovernanceAction]] = {}
        self.user_roles: Dict[str, Set[GovernanceRole]] = {}
        
        # System state
        self.is_running = False
        
        # Configuration
        self.config = {
            'auto_escalation_enabled': True,
            'escalation_timeout_hours': 24,
            'require_dual_approval': True,
            'audit_all_actions': True,
            'transparency_mode': True,
            'external_reporting_enabled': True
        }
        
        # Statistics
        self.stats = {
            'workflows_created': 0,
            'workflows_completed': 0,
            'escalations_triggered': 0,
            'compliance_reports_generated': 0,
            'governance_actions_performed': 0
        }
        
        # Initialize system
        self._initialize_role_permissions()
        self._initialize_workflow_templates()
    
    def _initialize_role_permissions(self) -> None:
        """Initialize role-based permissions."""
        self.role_permissions = {
            GovernanceRole.SYSTEM_ADMINISTRATOR: {
                GovernanceAction.REVIEW_TAINT_EVENT,
                GovernanceAction.APPROVE_EVOLUTION_STEP,
                GovernanceAction.OVERRIDE_POLICY_DECISION,
                GovernanceAction.GENERATE_COMPLIANCE_REPORT,
                GovernanceAction.ACKNOWLEDGE_VIOLATION,
                GovernanceAction.ESCALATE_INCIDENT,
                GovernanceAction.APPROVE_SYSTEM_CHANGE
            },
            GovernanceRole.COMPLIANCE_OFFICER: {
                GovernanceAction.GENERATE_COMPLIANCE_REPORT,
                GovernanceAction.ACKNOWLEDGE_VIOLATION,
                GovernanceAction.ESCALATE_INCIDENT,
                GovernanceAction.REVIEW_TAINT_EVENT
            },
            GovernanceRole.SECURITY_AUDITOR: {
                GovernanceAction.REVIEW_TAINT_EVENT,
                GovernanceAction.ESCALATE_INCIDENT,
                GovernanceAction.GENERATE_COMPLIANCE_REPORT
            },
            GovernanceRole.DATA_PROTECTION_OFFICER: {
                GovernanceAction.GENERATE_COMPLIANCE_REPORT,
                GovernanceAction.ACKNOWLEDGE_VIOLATION,
                GovernanceAction.REVIEW_TAINT_EVENT
            },
            GovernanceRole.AI_ETHICS_REVIEWER: {
                GovernanceAction.REVIEW_TAINT_EVENT,
                GovernanceAction.APPROVE_EVOLUTION_STEP,
                GovernanceAction.OVERRIDE_POLICY_DECISION
            },
            GovernanceRole.EXTERNAL_AUDITOR: {
                GovernanceAction.GENERATE_COMPLIANCE_REPORT,
                GovernanceAction.REVIEW_TAINT_EVENT
            }
        }
        
        self.logger.info("Initialized role-based permissions")
    
    def _initialize_workflow_templates(self) -> None:
        """Initialize workflow templates."""
        self.workflow_templates = {
            'taint_event_review': {
                'title': 'Taint Event Review',
                'description': 'Review and remediation of component taint detection',
                'required_roles': [GovernanceRole.SECURITY_AUDITOR, GovernanceRole.SYSTEM_ADMINISTRATOR],
                'required_approvals': 2,
                'escalation_timeout_hours': 4,
                'priority': 'high'
            },
            'evolution_step_approval': {
                'title': 'Evolution Step Approval',
                'description': 'Review and approval of AI system evolution changes',
                'required_roles': [GovernanceRole.AI_ETHICS_REVIEWER, GovernanceRole.SYSTEM_ADMINISTRATOR],
                'required_approvals': 2,
                'escalation_timeout_hours': 12,
                'priority': 'medium'
            },
            'policy_decision_override': {
                'title': 'Policy Decision Override',
                'description': 'Review and potential override of AI policy decisions',
                'required_roles': [GovernanceRole.AI_ETHICS_REVIEWER, GovernanceRole.COMPLIANCE_OFFICER],
                'required_approvals': 2,
                'escalation_timeout_hours': 6,
                'priority': 'high'
            },
            'compliance_violation_response': {
                'title': 'Compliance Violation Response',
                'description': 'Response and remediation for compliance violations',
                'required_roles': [GovernanceRole.COMPLIANCE_OFFICER, GovernanceRole.DATA_PROTECTION_OFFICER],
                'required_approvals': 1,
                'escalation_timeout_hours': 8,
                'priority': 'critical'
            }
        }
        
        self.logger.info(f"Initialized {len(self.workflow_templates)} workflow templates")
    
    async def start_system(self) -> None:
        """Start the integrated governance system."""
        if self.is_running:
            return
        
        try:
            # Start core components
            await self.governance_system.start_system()
            await self.audit_portal.start_portal()
            await self.dashboard.start_dashboard()
            
            # Start background tasks
            asyncio.create_task(self._workflow_monitoring_task())
            asyncio.create_task(self._escalation_monitoring_task())
            asyncio.create_task(self._compliance_monitoring_task())
            
            self.is_running = True
            
            self.logger.info("Governance integration system started")
            
        except Exception as e:
            self.logger.error(f"Failed to start governance system: {e}")
            raise
    
    async def stop_system(self) -> None:
        """Stop the integrated governance system."""
        if not self.is_running:
            return
        
        try:
            # Stop core components
            await self.governance_system.stop_system()
            await self.audit_portal.stop_portal()
            await self.dashboard.stop_dashboard()
            
            self.is_running = False
            
            self.logger.info("Governance integration system stopped")
            
        except Exception as e:
            self.logger.error(f"Failed to stop governance system: {e}")
    
    def assign_user_roles(self, user_id: str, roles: Set[GovernanceRole]) -> bool:
        """
        Assign governance roles to a user.
        
        Args:
            user_id: User identifier
            roles: Set of governance roles to assign
            
        Returns:
            True if assignment successful, False otherwise
        """
        try:
            self.user_roles[user_id] = roles
            
            # Create audit portal user with appropriate access
            access_level = self._determine_access_level(roles)
            authorized_scopes = self._determine_authorized_scopes(roles)
            
            self.audit_portal.create_user(
                username=f"user_{user_id}",
                access_level=access_level,
                authorized_scopes=authorized_scopes
            )
            
            self.logger.info(f"Assigned roles {[r.value for r in roles]} to user {user_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to assign user roles: {e}")
            return False
    
    def _determine_access_level(self, roles: Set[GovernanceRole]) -> AccessLevel:
        """Determine audit portal access level based on roles."""
        if GovernanceRole.SYSTEM_ADMINISTRATOR in roles:
            return AccessLevel.ADMINISTRATOR
        elif GovernanceRole.COMPLIANCE_OFFICER in roles:
            return AccessLevel.COMPLIANCE_OFFICER
        elif GovernanceRole.SECURITY_AUDITOR in roles or GovernanceRole.EXTERNAL_AUDITOR in roles:
            return AccessLevel.AUDITOR
        elif GovernanceRole.AI_ETHICS_REVIEWER in roles or GovernanceRole.DATA_PROTECTION_OFFICER in roles:
            return AccessLevel.ANALYST
        else:
            return AccessLevel.READ_ONLY
    
    def _determine_authorized_scopes(self, roles: Set[GovernanceRole]) -> Set[AuditScope]:
        """Determine authorized audit scopes based on roles."""
        scopes = set()
        
        if GovernanceRole.SYSTEM_ADMINISTRATOR in roles:
            scopes.add(AuditScope.ALL_DATA)
        else:
            if GovernanceRole.SECURITY_AUDITOR in roles or GovernanceRole.EXTERNAL_AUDITOR in roles:
                scopes.update([AuditScope.SECURITY_INCIDENTS, AuditScope.TAINT_EVENTS, AuditScope.SYSTEM_EVENTS])
            
            if GovernanceRole.COMPLIANCE_OFFICER in roles or GovernanceRole.DATA_PROTECTION_OFFICER in roles:
                scopes.update([AuditScope.COMPLIANCE_REPORTS, AuditScope.POLICY_DECISIONS])
            
            if GovernanceRole.AI_ETHICS_REVIEWER in roles:
                scopes.update([AuditScope.EVOLUTION_STEPS, AuditScope.POLICY_DECISIONS, AuditScope.TAINT_EVENTS])
        
        return scopes
    
    async def create_workflow(self, 
                            workflow_type: str,
                            context_data: Dict[str, Any],
                            priority: Optional[str] = None,
                            assigned_reviewers: Optional[List[str]] = None) -> str:
        """
        Create a new governance workflow.
        
        Args:
            workflow_type: Type of workflow to create
            context_data: Context data for the workflow
            priority: Optional priority override
            assigned_reviewers: Optional specific reviewers to assign
            
        Returns:
            Workflow ID
        """
        try:
            if workflow_type not in self.workflow_templates:
                raise ValueError(f"Unknown workflow type: {workflow_type}")
            
            template = self.workflow_templates[workflow_type]
            workflow_id = secrets.token_hex(16)
            
            # Determine reviewers
            if assigned_reviewers:
                reviewers = assigned_reviewers
            else:
                reviewers = self._find_available_reviewers(template['required_roles'])
            
            # Calculate due date
            due_date = None
            if 'escalation_timeout_hours' in template:
                due_date = time.time() + (template['escalation_timeout_hours'] * 3600)
            
            # Create workflow
            workflow = GovernanceWorkflow(
                workflow_id=workflow_id,
                workflow_type=workflow_type,
                title=template['title'],
                description=template['description'],
                status='pending',
                priority=priority or template.get('priority', 'medium'),
                assigned_reviewers=reviewers,
                required_approvals=template['required_approvals'],
                current_approvals=0,
                context_data=context_data,
                created_at=time.time(),
                due_date=due_date
            )
            
            self.active_workflows[workflow_id] = workflow
            self.stats['workflows_created'] += 1
            
            # Log workflow creation
            await self.governance_system.log_audit_event(
                AuditEventType.CONFIGURATION_CHANGE,
                None,
                None,
                "workflow_created",
                f"governance_workflow_{workflow_type}",
                "success",
                {
                    'workflow_id': workflow_id,
                    'workflow_type': workflow_type,
                    'assigned_reviewers': reviewers,
                    'priority': workflow.priority
                },
                risk_level="medium",
                compliance_relevant=True
            )
            
            # Notify reviewers
            await self._notify_reviewers(workflow)
            
            self.logger.info(f"Created workflow {workflow_id} of type {workflow_type}")
            return workflow_id
            
        except Exception as e:
            self.logger.error(f"Failed to create workflow: {e}")
            raise
    
    def _find_available_reviewers(self, required_roles: List[GovernanceRole]) -> List[str]:
        """Find available reviewers with required roles."""
        available_reviewers = []
        
        for user_id, user_roles in self.user_roles.items():
            # Check if user has any of the required roles
            if any(role in user_roles for role in required_roles):
                available_reviewers.append(user_id)
        
        return available_reviewers
    
    async def _notify_reviewers(self, workflow: GovernanceWorkflow) -> None:
        """Notify reviewers about new workflow."""
        # In a real implementation, this would send notifications
        # For now, just log the notification
        for reviewer in workflow.assigned_reviewers:
            self.logger.info(f"Notifying reviewer {reviewer} about workflow {workflow.workflow_id}")
    
    async def submit_workflow_action(self, 
                                   workflow_id: str,
                                   user_id: str,
                                   action: str,
                                   comments: str = "",
                                   additional_data: Dict[str, Any] = None) -> bool:
        """
        Submit an action on a workflow.
        
        Args:
            workflow_id: Workflow identifier
            user_id: User performing the action
            action: Action to perform (approve, reject, request_changes, etc.)
            comments: Optional comments
            additional_data: Optional additional data
            
        Returns:
            True if action successful, False otherwise
        """
        try:
            if workflow_id not in self.active_workflows:
                raise ValueError(f"Unknown workflow: {workflow_id}")
            
            workflow = self.active_workflows[workflow_id]
            
            # Check if user is authorized
            if user_id not in workflow.assigned_reviewers:
                raise ValueError(f"User {user_id} not authorized for workflow {workflow_id}")
            
            # Record action
            action_record = {
                'user_id': user_id,
                'action': action,
                'timestamp': time.time(),
                'comments': comments,
                'additional_data': additional_data or {}
            }
            
            workflow.actions_taken.append(action_record)
            workflow.review_comments.append({
                'user_id': user_id,
                'timestamp': time.time(),
                'comments': comments
            })
            
            # Process action
            if action == 'approve':
                workflow.current_approvals += 1
                
                # Check if workflow is complete
                if workflow.current_approvals >= workflow.required_approvals:
                    workflow.status = 'approved'
                    workflow.completed_at = time.time()
                    await self._complete_workflow(workflow)
                else:
                    workflow.status = 'in_review'
            
            elif action == 'reject':
                workflow.status = 'rejected'
                workflow.completed_at = time.time()
                await self._complete_workflow(workflow)
            
            elif action == 'escalate':
                workflow.status = 'escalated'
                await self._escalate_workflow(workflow, user_id, comments)
            
            elif action == 'request_changes':
                workflow.status = 'pending'
                # Reset approvals if changes are requested
                workflow.current_approvals = 0
            
            # Log action
            await self.governance_system.log_audit_event(
                AuditEventType.CONFIGURATION_CHANGE,
                None,
                user_id,
                f"workflow_action_{action}",
                f"governance_workflow_{workflow.workflow_id}",
                "success",
                {
                    'workflow_id': workflow_id,
                    'action': action,
                    'comments': comments,
                    'workflow_status': workflow.status
                },
                risk_level="medium",
                compliance_relevant=True
            )
            
            self.stats['governance_actions_performed'] += 1
            
            self.logger.info(f"User {user_id} performed action '{action}' on workflow {workflow_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to submit workflow action: {e}")
            return False
    
    async def _complete_workflow(self, workflow: GovernanceWorkflow) -> None:
        """Complete a workflow and perform any necessary actions."""
        try:
            # Perform workflow-specific completion actions
            if workflow.workflow_type == 'taint_event_review':
                await self._complete_taint_event_review(workflow)
            elif workflow.workflow_type == 'evolution_step_approval':
                await self._complete_evolution_step_approval(workflow)
            elif workflow.workflow_type == 'policy_decision_override':
                await self._complete_policy_decision_override(workflow)
            elif workflow.workflow_type == 'compliance_violation_response':
                await self._complete_compliance_violation_response(workflow)
            
            self.stats['workflows_completed'] += 1
            
            self.logger.info(f"Completed workflow {workflow.workflow_id} with status {workflow.status}")
            
        except Exception as e:
            self.logger.error(f"Failed to complete workflow {workflow.workflow_id}: {e}")
    
    async def _complete_taint_event_review(self, workflow: GovernanceWorkflow) -> None:
        """Complete taint event review workflow."""
        try:
            event_id = workflow.context_data.get('event_id')
            if not event_id:
                return
            
            # Find and update taint event
            for event in self.audit_portal.taint_events:
                if event.event_id == event_id:
                    if workflow.status == 'approved':
                        event.resolution_status = 'resolved'
                        event.reviewed_by = workflow.assigned_reviewers[0]
                        event.review_timestamp = time.time()
                        event.review_notes = "Approved through governance workflow"
                    elif workflow.status == 'rejected':
                        event.resolution_status = 'escalated'
                        event.reviewed_by = workflow.assigned_reviewers[0]
                        event.review_timestamp = time.time()
                        event.review_notes = "Rejected - requires further investigation"
                    break
            
        except Exception as e:
            self.logger.error(f"Failed to complete taint event review: {e}")
    
    async def _complete_evolution_step_approval(self, workflow: GovernanceWorkflow) -> None:
        """Complete evolution step approval workflow."""
        try:
            step_id = workflow.context_data.get('step_id')
            if not step_id:
                return
            
            # Find and update evolution step
            for step in self.audit_portal.evolution_steps:
                if step.step_id == step_id:
                    if workflow.status == 'approved':
                        step.approval_status = 'approved'
                        step.approved_by = workflow.assigned_reviewers[0]
                        step.approval_timestamp = time.time()
                        step.compliance_verified = True
                    elif workflow.status == 'rejected':
                        step.approval_status = 'rejected'
                        step.approved_by = workflow.assigned_reviewers[0]
                        step.approval_timestamp = time.time()
                    break
            
        except Exception as e:
            self.logger.error(f"Failed to complete evolution step approval: {e}")
    
    async def _complete_policy_decision_override(self, workflow: GovernanceWorkflow) -> None:
        """Complete policy decision override workflow."""
        try:
            decision_id = workflow.context_data.get('decision_id')
            if not decision_id:
                return
            
            # Find and update policy decision
            for decision in self.audit_portal.policy_decisions:
                if decision.decision_id == decision_id:
                    if workflow.status == 'approved':
                        decision.reviewed_by = workflow.assigned_reviewers[0]
                        decision.review_timestamp = time.time()
                        decision.override_available = False  # Override has been applied
                    break
            
        except Exception as e:
            self.logger.error(f"Failed to complete policy decision override: {e}")
    
    async def _complete_compliance_violation_response(self, workflow: GovernanceWorkflow) -> None:
        """Complete compliance violation response workflow."""
        try:
            violation_data = workflow.context_data.get('violation_data', {})
            
            # Log compliance violation response
            await self.governance_system.log_audit_event(
                AuditEventType.COMPLIANCE_VIOLATION,
                None,
                workflow.assigned_reviewers[0] if workflow.assigned_reviewers else None,
                "compliance_violation_response",
                "governance_system",
                "success" if workflow.status == 'approved' else "failed",
                {
                    'workflow_id': workflow.workflow_id,
                    'violation_data': violation_data,
                    'response_status': workflow.status
                },
                risk_level="high",
                compliance_relevant=True
            )
            
        except Exception as e:
            self.logger.error(f"Failed to complete compliance violation response: {e}")
    
    async def _escalate_workflow(self, workflow: GovernanceWorkflow, escalated_by: str, reason: str) -> None:
        """Escalate a workflow to higher authority."""
        try:
            # Find users with system administrator role for escalation
            admin_users = [
                user_id for user_id, roles in self.user_roles.items()
                if GovernanceRole.SYSTEM_ADMINISTRATOR in roles
            ]
            
            if admin_users:
                workflow.assigned_reviewers.extend(admin_users)
                workflow.required_approvals += 1  # Require additional approval
            
            self.stats['escalations_triggered'] += 1
            
            # Log escalation
            await self.governance_system.log_audit_event(
                AuditEventType.SECURITY_EVENT,
                None,
                escalated_by,
                "workflow_escalation",
                f"governance_workflow_{workflow.workflow_id}",
                "success",
                {
                    'workflow_id': workflow.workflow_id,
                    'escalated_by': escalated_by,
                    'reason': reason,
                    'new_reviewers': admin_users
                },
                risk_level="high",
                compliance_relevant=True
            )
            
            self.logger.warning(f"Workflow {workflow.workflow_id} escalated by {escalated_by}: {reason}")
            
        except Exception as e:
            self.logger.error(f"Failed to escalate workflow: {e}")
    
    async def handle_taint_event(self, 
                                component_id: int,
                                taint_level: float,
                                taint_source: str,
                                detection_method: str,
                                evidence: Dict[str, Any]) -> str:
        """
        Handle a taint event by creating audit record and workflow.
        
        Args:
            component_id: Component that was tainted
            taint_level: Level of taint (0.0 to 1.0)
            taint_source: Source of the taint
            detection_method: Method used to detect taint
            evidence: Evidence of taint
            
        Returns:
            Workflow ID for review process
        """
        try:
            # Create taint event in audit portal
            event_id = self.audit_portal.add_taint_event(
                component_id=component_id,
                taint_level=taint_level,
                taint_source=taint_source,
                detection_method=detection_method,
                evidence=evidence,
                impact_assessment=f"Component {component_id} taint level: {taint_level}"
            )
            
            # Create workflow for review if taint level is significant
            if taint_level >= 0.6:  # High taint threshold
                workflow_id = await self.create_workflow(
                    workflow_type='taint_event_review',
                    context_data={
                        'event_id': event_id,
                        'component_id': component_id,
                        'taint_level': taint_level,
                        'taint_source': taint_source,
                        'detection_method': detection_method,
                        'evidence': evidence
                    },
                    priority='critical' if taint_level >= 0.8 else 'high'
                )
                
                self.logger.warning(f"High taint event detected - created workflow {workflow_id}")
                return workflow_id
            else:
                self.logger.info(f"Low taint event recorded: {event_id}")
                return event_id
            
        except Exception as e:
            self.logger.error(f"Failed to handle taint event: {e}")
            raise
    
    async def handle_evolution_step(self,
                                  evolution_type: str,
                                  component_affected: int,
                                  change_description: str,
                                  performance_impact: Dict[str, float],
                                  attestation_signature: str) -> str:
        """
        Handle an evolution step by creating audit record and workflow.
        
        Args:
            evolution_type: Type of evolution
            component_affected: Component being evolved
            change_description: Description of the change
            performance_impact: Performance impact metrics
            attestation_signature: Cryptographic attestation
            
        Returns:
            Workflow ID for approval process
        """
        try:
            # Create evolution step in audit portal
            step_id = self.audit_portal.add_evolution_step(
                evolution_type=evolution_type,
                component_affected=component_affected,
                change_description=change_description,
                performance_impact=performance_impact,
                attestation_signature=attestation_signature
            )
            
            # Create workflow for approval
            workflow_id = await self.create_workflow(
                workflow_type='evolution_step_approval',
                context_data={
                    'step_id': step_id,
                    'evolution_type': evolution_type,
                    'component_affected': component_affected,
                    'change_description': change_description,
                    'performance_impact': performance_impact
                },
                priority='medium'
            )
            
            self.logger.info(f"Evolution step created - workflow {workflow_id} for approval")
            return workflow_id
            
        except Exception as e:
            self.logger.error(f"Failed to handle evolution step: {e}")
            raise
    
    async def handle_policy_decision(self,
                                   policy_type: str,
                                   decision_maker: str,
                                   context: Dict[str, Any],
                                   decision_rationale: str,
                                   confidence_score: float) -> str:
        """
        Handle a policy decision by creating audit record.
        
        Args:
            policy_type: Type of policy
            decision_maker: Who made the decision
            context: Decision context
            decision_rationale: Rationale for the decision
            confidence_score: Confidence in the decision
            
        Returns:
            Decision ID
        """
        try:
            # Create policy decision in audit portal
            decision_id = self.audit_portal.add_policy_decision(
                policy_type=policy_type,
                decision_maker=decision_maker,
                context=context,
                decision_rationale=decision_rationale,
                confidence_score=confidence_score
            )
            
            # Create workflow for review if confidence is low or decision is high-impact
            if confidence_score < 0.7 or policy_type in ['security_policy', 'data_protection']:
                workflow_id = await self.create_workflow(
                    workflow_type='policy_decision_override',
                    context_data={
                        'decision_id': decision_id,
                        'policy_type': policy_type,
                        'decision_maker': decision_maker,
                        'confidence_score': confidence_score,
                        'context': context
                    },
                    priority='high' if confidence_score < 0.5 else 'medium'
                )
                
                self.logger.info(f"Policy decision created - workflow {workflow_id} for review")
                return workflow_id
            else:
                self.logger.info(f"Policy decision recorded: {decision_id}")
                return decision_id
            
        except Exception as e:
            self.logger.error(f"Failed to handle policy decision: {e}")
            raise
    
    async def generate_transparency_report(self, 
                                         time_range: Optional[Tuple[float, float]] = None) -> Dict[str, Any]:
        """
        Generate comprehensive transparency report.
        
        Args:
            time_range: Optional time range for the report
            
        Returns:
            Transparency report data
        """
        try:
            # Generate base transparency report from governance system
            base_report = await self.governance_system.generate_transparency_report(time_range)
            
            # Add governance integration metrics
            integration_metrics = {
                'governance_workflows': {
                    'total_workflows': len(self.active_workflows),
                    'completed_workflows': self.stats['workflows_completed'],
                    'escalated_workflows': self.stats['escalations_triggered'],
                    'workflow_types': list(self.workflow_templates.keys())
                },
                'oversight_mechanisms': {
                    'role_based_access_control': True,
                    'dual_approval_required': self.config['require_dual_approval'],
                    'auto_escalation_enabled': self.config['auto_escalation_enabled'],
                    'transparency_mode': self.config['transparency_mode']
                },
                'accountability_measures': {
                    'audit_all_actions': self.config['audit_all_actions'],
                    'external_reporting_enabled': self.config['external_reporting_enabled'],
                    'governance_actions_performed': self.stats['governance_actions_performed']
                }
            }
            
            # Combine reports
            comprehensive_report = {
                **base_report,
                'governance_integration': integration_metrics,
                'report_type': 'comprehensive_transparency_report',
                'integration_version': '1.0'
            }
            
            self.stats['compliance_reports_generated'] += 1
            
            self.logger.info("Generated comprehensive transparency report")
            return comprehensive_report
            
        except Exception as e:
            self.logger.error(f"Failed to generate transparency report: {e}")
            return {}
    
    async def _workflow_monitoring_task(self) -> None:
        """Background task to monitor workflow progress."""
        while self.is_running:
            try:
                current_time = time.time()
                
                for workflow_id, workflow in list(self.active_workflows.items()):
                    # Check for overdue workflows
                    if (workflow.due_date and 
                        current_time > workflow.due_date and 
                        workflow.status in ['pending', 'in_review']):
                        
                        # Auto-escalate overdue workflows
                        if self.config['auto_escalation_enabled']:
                            await self._escalate_workflow(
                                workflow, 
                                'system', 
                                'Workflow overdue - auto-escalated'
                            )
                    
                    # Clean up completed workflows older than 30 days
                    if (workflow.status in ['approved', 'rejected', 'escalated'] and
                        workflow.completed_at and
                        current_time - workflow.completed_at > 2592000):  # 30 days
                        
                        del self.active_workflows[workflow_id]
                        self.logger.info(f"Cleaned up completed workflow: {workflow_id}")
                
                await asyncio.sleep(3600)  # Check every hour
                
            except Exception as e:
                self.logger.error(f"Workflow monitoring error: {e}")
                await asyncio.sleep(300)
    
    async def _escalation_monitoring_task(self) -> None:
        """Background task to monitor escalations."""
        while self.is_running:
            try:
                # Monitor for critical events that need immediate escalation
                current_time = time.time()
                
                # Check for critical taint events
                critical_taint_events = [
                    event for event in self.audit_portal.taint_events
                    if (event.taint_level >= 0.9 and 
                        event.resolution_status == 'pending' and
                        current_time - event.timestamp < 3600)  # Last hour
                ]
                
                for event in critical_taint_events:
                    # Create urgent workflow if not already exists
                    existing_workflows = [
                        w for w in self.active_workflows.values()
                        if (w.workflow_type == 'taint_event_review' and
                            w.context_data.get('event_id') == event.event_id)
                    ]
                    
                    if not existing_workflows:
                        await self.handle_taint_event(
                            event.component_id,
                            event.taint_level,
                            event.taint_source,
                            event.detection_method,
                            event.evidence
                        )
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Escalation monitoring error: {e}")
                await asyncio.sleep(300)
    
    async def _compliance_monitoring_task(self) -> None:
        """Background task to monitor compliance status."""
        while self.is_running:
            try:
                # Generate periodic compliance reports
                current_time = time.time()
                
                # Check if it's time for daily compliance check
                if hasattr(self, '_last_compliance_check'):
                    time_since_check = current_time - self._last_compliance_check
                    if time_since_check < 86400:  # 24 hours
                        await asyncio.sleep(3600)
                        continue
                
                # Perform compliance assessments for all frameworks
                for framework in ComplianceFramework:
                    try:
                        assessment = await self.governance_system.assess_compliance(
                            framework,
                            {'system_status': 'operational'}  # Placeholder system data
                        )
                        
                        # Create workflow for violations
                        if assessment.rules_failed > 0:
                            await self.create_workflow(
                                workflow_type='compliance_violation_response',
                                context_data={
                                    'assessment_id': assessment.assessment_id,
                                    'framework': framework.value,
                                    'violations': assessment.violations,
                                    'compliance_score': assessment.compliance_score
                                },
                                priority='critical' if assessment.compliance_score < 0.5 else 'high'
                            )
                    
                    except Exception as e:
                        self.logger.error(f"Compliance assessment failed for {framework.value}: {e}")
                
                self._last_compliance_check = current_time
                await asyncio.sleep(3600)  # Check every hour
                
            except Exception as e:
                self.logger.error(f"Compliance monitoring error: {e}")
                await asyncio.sleep(3600)
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        try:
            return {
                'is_running': self.is_running,
                'components': {
                    'governance_system': self.governance_system.get_system_status(),
                    'audit_portal': self.audit_portal.get_portal_status(),
                    'dashboard': self.dashboard.get_dashboard_status()
                },
                'workflows': {
                    'active_workflows': len(self.active_workflows),
                    'workflow_templates': len(self.workflow_templates),
                    'statistics': self.stats.copy()
                },
                'governance': {
                    'total_users': len(self.user_roles),
                    'role_assignments': {
                        role.value: len([u for u, roles in self.user_roles.items() if role in roles])
                        for role in GovernanceRole
                    }
                },
                'configuration': self.config.copy()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get system status: {e}")
            return {'error': str(e)}