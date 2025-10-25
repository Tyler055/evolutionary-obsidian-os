"""
Governance Review and Audit Mode Demonstration.

Demonstrates the comprehensive governance framework including audit portal,
compliance system, dashboard, and integrated workflows for accountability
and oversight.
"""

import asyncio
import time
import json
from typing import Dict, Any

from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.governance_integration import (
    GovernanceIntegrationSystem, GovernanceRole
)
from obsidian_os.security.governance_compliance import ComplianceFramework
from obsidian_os.security.audit_portal import AccessLevel, AuditScope, ReportFormat
from obsidian_os.interfaces.governance_dashboard import DashboardWidget
from obsidian_os.utils.logging import get_component_logger


class GovernanceDemonstration:
    """Demonstrates the governance review and audit capabilities."""
    
    def __init__(self):
        """Initialize the governance demonstration."""
        self.logger = get_component_logger("governance_demo")
        
        # Initialize cryptographic key manager
        self.key_manager = CryptographicKeyManager()
        
        # Initialize governance integration system
        self.governance_system = GovernanceIntegrationSystem(self.key_manager)
        
        # Demo users
        self.demo_users = {
            'admin_001': {
                'username': 'system_admin',
                'roles': {GovernanceRole.SYSTEM_ADMINISTRATOR}
            },
            'compliance_001': {
                'username': 'compliance_officer',
                'roles': {GovernanceRole.COMPLIANCE_OFFICER, GovernanceRole.DATA_PROTECTION_OFFICER}
            },
            'security_001': {
                'username': 'security_auditor',
                'roles': {GovernanceRole.SECURITY_AUDITOR}
            },
            'ethics_001': {
                'username': 'ai_ethics_reviewer',
                'roles': {GovernanceRole.AI_ETHICS_REVIEWER}
            },
            'external_001': {
                'username': 'external_auditor',
                'roles': {GovernanceRole.EXTERNAL_AUDITOR}
            }
        }
    
    async def run_demonstration(self) -> None:
        """Run the complete governance demonstration."""
        try:
            self.logger.info("Starting Governance Review and Audit Mode Demonstration")
            
            # 1. Initialize the system
            await self._initialize_system()
            
            # 2. Set up users and roles
            await self._setup_users_and_roles()
            
            # 3. Demonstrate audit portal functionality
            await self._demonstrate_audit_portal()
            
            # 4. Demonstrate compliance system
            await self._demonstrate_compliance_system()
            
            # 5. Demonstrate taint event handling
            await self._demonstrate_taint_event_handling()
            
            # 6. Demonstrate evolution step approval
            await self._demonstrate_evolution_step_approval()
            
            # 7. Demonstrate policy decision review
            await self._demonstrate_policy_decision_review()
            
            # 8. Demonstrate dashboard functionality
            await self._demonstrate_dashboard()
            
            # 9. Generate transparency reports
            await self._demonstrate_transparency_reporting()
            
            # 10. Show system status
            await self._show_system_status()
            
            self.logger.info("Governance demonstration completed successfully")
            
        except Exception as e:
            self.logger.error(f"Demonstration failed: {e}")
            raise
        finally:
            # Clean up
            await self.governance_system.stop_system()
    
    async def _initialize_system(self) -> None:
        """Initialize the governance system."""
        self.logger.info("Initializing governance integration system...")
        
        await self.governance_system.start_system()
        
        # Wait for system to be ready
        await asyncio.sleep(2)
        
        self.logger.info("Governance system initialized successfully")
    
    async def _setup_users_and_roles(self) -> None:
        """Set up demo users with appropriate roles."""
        self.logger.info("Setting up users and roles...")
        
        for user_id, user_data in self.demo_users.items():
            success = self.governance_system.assign_user_roles(user_id, user_data['roles'])
            if success:
                self.logger.info(f"Created user {user_data['username']} with roles: {[r.value for r in user_data['roles']]}")
            else:
                self.logger.error(f"Failed to create user {user_data['username']}")
        
        self.logger.info("User setup completed")
    
    async def _demonstrate_audit_portal(self) -> None:
        """Demonstrate audit portal functionality."""
        self.logger.info("Demonstrating audit portal functionality...")
        
        # Authenticate a user
        admin_credentials = {
            'token': 'demo_admin_token_12345'
        }
        
        session_token = await self.governance_system.audit_portal.authenticate_user(
            'system_admin',
            admin_credentials,
            '127.0.0.1'
        )
        
        if session_token:
            self.logger.info("User authenticated successfully")
            
            # Execute some queries
            query_results = await self.governance_system.audit_portal.execute_query(
                session_token,
                AuditScope.SYSTEM_EVENTS,
                limit=10
            )
            
            if query_results:
                self.logger.info(f"Query executed - found {len(query_results.get('data', []))} events")
            
            # Generate a report
            report = await self.governance_system.audit_portal.generate_report(
                session_token,
                AuditScope.SYSTEM_EVENTS,
                ReportFormat.JSON,
                time_range=(time.time() - 86400, time.time())  # Last 24 hours
            )
            
            if report:
                self.logger.info(f"Generated report: {report['report_id']}")
            
            # Logout
            self.governance_system.audit_portal.logout_user(session_token)
            self.logger.info("User logged out")
        
        self.logger.info("Audit portal demonstration completed")
    
    async def _demonstrate_compliance_system(self) -> None:
        """Demonstrate compliance system functionality."""
        self.logger.info("Demonstrating compliance system functionality...")
        
        # Perform compliance assessments
        for framework in [ComplianceFramework.GDPR, ComplianceFramework.AI_ETHICS]:
            system_data = {
                'data_processing': {
                    'activities': [
                        {'lawful_basis': 'consent', 'purpose': 'AI training'}
                    ]
                },
                'data_subject_rights': {
                    'access': {'implemented': True},
                    'rectification': {'implemented': True},
                    'erasure': {'implemented': True},
                    'portability': {'implemented': True}
                },
                'ai_systems': {
                    'bias_detection': {'enabled': True},
                    'explainability': {'implemented': True}
                }
            }
            
            assessment = await self.governance_system.governance_system.assess_compliance(
                framework,
                system_data
            )
            
            self.logger.info(f"Compliance assessment for {framework.value}:")
            self.logger.info(f"  Status: {assessment.overall_status.value}")
            self.logger.info(f"  Score: {assessment.compliance_score:.2f}")
            self.logger.info(f"  Rules passed: {assessment.rules_passed}/{assessment.rules_evaluated}")
            
            if assessment.violations:
                self.logger.warning(f"  Violations: {assessment.violations}")
        
        # Generate transparency report
        transparency_report = await self.governance_system.governance_system.generate_transparency_report()
        if transparency_report:
            self.logger.info(f"Generated transparency report: {transparency_report['report_id']}")
            self.logger.info(f"  System operations: {transparency_report['system_overview']['total_operations']}")
            self.logger.info(f"  Compliance score: {transparency_report['compliance_summary']['average_compliance_score']:.2f}")
        
        self.logger.info("Compliance system demonstration completed")
    
    async def _demonstrate_taint_event_handling(self) -> None:
        """Demonstrate taint event handling and review workflow."""
        self.logger.info("Demonstrating taint event handling...")
        
        # Simulate a high taint event
        workflow_id = await self.governance_system.handle_taint_event(
            component_id=42,
            taint_level=0.85,
            taint_source="anomalous_behavior_detection",
            detection_method="statistical_analysis",
            evidence={
                'anomaly_score': 0.92,
                'deviation_metrics': {
                    'response_time': 2.5,
                    'accuracy_drop': 0.15
                },
                'detection_timestamp': time.time(),
                'affected_operations': ['query_processing', 'decision_making']
            }
        )
        
        self.logger.info(f"High taint event created workflow: {workflow_id}")
        
        # Simulate workflow review by security auditor
        if workflow_id in self.governance_system.active_workflows:
            success = await self.governance_system.submit_workflow_action(
                workflow_id,
                'security_001',
                'approve',
                'Taint event reviewed - implementing containment measures',
                {'containment_plan': 'isolate_component_42'}
            )
            
            if success:
                self.logger.info("Taint event workflow approved by security auditor")
        
        self.logger.info("Taint event handling demonstration completed")
    
    async def _demonstrate_evolution_step_approval(self) -> None:
        """Demonstrate evolution step approval workflow."""
        self.logger.info("Demonstrating evolution step approval...")
        
        # Simulate an evolution step
        workflow_id = await self.governance_system.handle_evolution_step(
            evolution_type="model_update",
            component_affected=15,
            change_description="Updated neural network architecture for improved efficiency",
            performance_impact={
                'accuracy_change': 0.02,
                'latency_change': -0.15,
                'memory_usage_change': -0.08
            },
            attestation_signature="sha256:abc123def456..."
        )
        
        self.logger.info(f"Evolution step created workflow: {workflow_id}")
        
        # Simulate workflow review by AI ethics reviewer
        if workflow_id in self.governance_system.active_workflows:
            success = await self.governance_system.submit_workflow_action(
                workflow_id,
                'ethics_001',
                'approve',
                'Evolution step reviewed - no ethical concerns identified',
                {'ethics_assessment': 'approved'}
            )
            
            if success:
                self.logger.info("Evolution step approved by AI ethics reviewer")
        
        self.logger.info("Evolution step approval demonstration completed")
    
    async def _demonstrate_policy_decision_review(self) -> None:
        """Demonstrate policy decision review workflow."""
        self.logger.info("Demonstrating policy decision review...")
        
        # Simulate a low-confidence policy decision
        workflow_id = await self.governance_system.handle_policy_decision(
            policy_type="data_retention",
            decision_maker="component_23",
            context={
                'data_type': 'user_interaction_logs',
                'retention_period_days': 90,
                'legal_basis': 'legitimate_interest',
                'risk_assessment': 'medium'
            },
            decision_rationale="Balancing operational needs with privacy requirements",
            confidence_score=0.65
        )
        
        self.logger.info(f"Policy decision created workflow: {workflow_id}")
        
        # Simulate workflow review by compliance officer
        if workflow_id in self.governance_system.active_workflows:
            success = await self.governance_system.submit_workflow_action(
                workflow_id,
                'compliance_001',
                'approve',
                'Policy decision reviewed - compliant with data protection regulations',
                {'compliance_verification': 'gdpr_compliant'}
            )
            
            if success:
                self.logger.info("Policy decision approved by compliance officer")
        
        self.logger.info("Policy decision review demonstration completed")
    
    async def _demonstrate_dashboard(self) -> None:
        """Demonstrate dashboard functionality."""
        self.logger.info("Demonstrating dashboard functionality...")
        
        # Create dashboard session for admin user
        session_id = await self.governance_system.dashboard.create_dashboard_session(
            'admin_001',
            'demo_session_token',
            [
                DashboardWidget.SYSTEM_OVERVIEW,
                DashboardWidget.COMPLIANCE_STATUS,
                DashboardWidget.SECURITY_EVENTS,
                DashboardWidget.TAINT_MONITORING,
                DashboardWidget.ALERT_CENTER
            ]
        )
        
        self.logger.info(f"Created dashboard session: {session_id}")
        
        # Get dashboard data
        dashboard_data = await self.governance_system.dashboard.get_dashboard_data(session_id)
        
        if dashboard_data:
            self.logger.info("Dashboard data retrieved:")
            for widget_name, widget_data in dashboard_data.get('widgets', {}).items():
                if 'error' not in widget_data:
                    self.logger.info(f"  {widget_name}: OK")
                else:
                    self.logger.warning(f"  {widget_name}: {widget_data['error']}")
            
            # Show system status from dashboard
            system_status = dashboard_data.get('system_status', {})
            self.logger.info(f"System status: {system_status}")
        
        self.logger.info("Dashboard demonstration completed")
    
    async def _demonstrate_transparency_reporting(self) -> None:
        """Demonstrate transparency reporting."""
        self.logger.info("Demonstrating transparency reporting...")
        
        # Generate comprehensive transparency report
        transparency_report = await self.governance_system.generate_transparency_report()
        
        if transparency_report:
            self.logger.info("Comprehensive transparency report generated:")
            self.logger.info(f"  Report ID: {transparency_report['report_id']}")
            self.logger.info(f"  Report type: {transparency_report['report_type']}")
            
            # Show key metrics
            if 'system_overview' in transparency_report:
                overview = transparency_report['system_overview']
                self.logger.info(f"  Total operations: {overview.get('total_operations', 0)}")
                self.logger.info(f"  Active components: {overview.get('total_components', 0)}")
            
            if 'compliance_summary' in transparency_report:
                compliance = transparency_report['compliance_summary']
                self.logger.info(f"  Compliance assessments: {compliance.get('assessments_conducted', 0)}")
                self.logger.info(f"  Average compliance score: {compliance.get('average_compliance_score', 0):.2f}")
            
            if 'governance_integration' in transparency_report:
                governance = transparency_report['governance_integration']
                workflows = governance.get('governance_workflows', {})
                self.logger.info(f"  Active workflows: {workflows.get('total_workflows', 0)}")
                self.logger.info(f"  Completed workflows: {workflows.get('completed_workflows', 0)}")
        
        self.logger.info("Transparency reporting demonstration completed")
    
    async def _show_system_status(self) -> None:
        """Show comprehensive system status."""
        self.logger.info("Showing comprehensive system status...")
        
        status = self.governance_system.get_system_status()
        
        self.logger.info("System Status Summary:")
        self.logger.info(f"  Integration system running: {status['is_running']}")
        
        # Component status
        components = status.get('components', {})
        for component_name, component_status in components.items():
            running = component_status.get('is_running', False)
            self.logger.info(f"  {component_name}: {'Running' if running else 'Stopped'}")
        
        # Workflow status
        workflows = status.get('workflows', {})
        self.logger.info(f"  Active workflows: {workflows.get('active_workflows', 0)}")
        self.logger.info(f"  Workflow templates: {workflows.get('workflow_templates', 0)}")
        
        # Statistics
        stats = workflows.get('statistics', {})
        self.logger.info(f"  Workflows created: {stats.get('workflows_created', 0)}")
        self.logger.info(f"  Workflows completed: {stats.get('workflows_completed', 0)}")
        self.logger.info(f"  Escalations triggered: {stats.get('escalations_triggered', 0)}")
        
        # Governance metrics
        governance = status.get('governance', {})
        self.logger.info(f"  Total users: {governance.get('total_users', 0)}")
        
        role_assignments = governance.get('role_assignments', {})
        for role, count in role_assignments.items():
            if count > 0:
                self.logger.info(f"  {role}: {count} users")
        
        self.logger.info("System status display completed")


async def main():
    """Main demonstration function."""
    demo = GovernanceDemonstration()
    
    try:
        await demo.run_demonstration()
        print("\n" + "="*80)
        print("GOVERNANCE REVIEW AND AUDIT MODE DEMONSTRATION COMPLETED")
        print("="*80)
        print("\nKey Features Demonstrated:")
        print("✓ Secure audit portal with role-based access control")
        print("✓ Comprehensive compliance framework with multiple standards")
        print("✓ Real-time system health dashboard with alerting")
        print("✓ Taint event detection and review workflows")
        print("✓ Evolution step approval and oversight")
        print("✓ Policy decision review and override capabilities")
        print("✓ Transparency reporting for accountability")
        print("✓ Integrated governance workflows with escalation")
        print("✓ Multi-role oversight with proper segregation of duties")
        print("✓ Comprehensive audit trails and integrity verification")
        
        print("\nCompliance Frameworks Supported:")
        print("• GDPR (General Data Protection Regulation)")
        print("• AI Ethics Guidelines")
        print("• ISO 27001 (Information Security Management)")
        print("• NIST Cybersecurity Framework")
        print("• Custom regulatory frameworks")
        
        print("\nGovernance Roles Implemented:")
        print("• System Administrator")
        print("• Compliance Officer")
        print("• Security Auditor")
        print("• Data Protection Officer")
        print("• AI Ethics Reviewer")
        print("• External Auditor")
        
        print("\nTransparency Mechanisms:")
        print("• Immutable audit trails with cryptographic integrity")
        print("• Real-time monitoring and alerting")
        print("• Automated compliance reporting")
        print("• Public transparency reports")
        print("• External audit interfaces")
        print("• Workflow-based oversight and approval")
        
    except Exception as e:
        print(f"\nDemonstration failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(main()))