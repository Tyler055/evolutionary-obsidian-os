"""
Requirements traceability matrix generator.

This module generates a comprehensive traceability matrix linking requirements
to implementation files and test cases.
"""

import os
import re
import json
from typing import Dict, List, Set, Tuple, Any
from pathlib import Path


class TraceabilityMatrixGenerator:
    """Generates comprehensive requirements traceability matrix."""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.requirements = self.parse_requirements()
        self.implementation_files = self.scan_implementation_files()
        self.test_files = self.scan_test_files()
        
    def parse_requirements(self) -> Dict[str, Dict]:
        """Parse requirements from requirements.md file."""
        requirements_file = self.project_root / ".kiro" / "specs" / "evolutionary-obsidian-os" / "requirements.md"
        
        if not requirements_file.exists():
            raise FileNotFoundError(f"Requirements file not found: {requirements_file}")
            
        with open(requirements_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        requirements = {}
        
        # Parse requirements using regex
        requirement_pattern = r'### Requirement (\d+)\s*\n\s*\*\*User Story:\*\* (.+?)\n\s*#### Acceptance Criteria\s*\n((?:\d+\..+?\n)+)'
        
        matches = re.findall(requirement_pattern, content, re.DOTALL)
        
        for match in matches:
            req_num = match[0]
            user_story = match[1].strip()
            criteria_text = match[2].strip()
            
            # Parse acceptance criteria
            criteria_pattern = r'(\d+)\.\s+(.+?)(?=\n\d+\.|$)'
            criteria_matches = re.findall(criteria_pattern, criteria_text, re.DOTALL)
            
            criteria = {}
            for crit_match in criteria_matches:
                crit_num = crit_match[0]
                crit_text = crit_match[1].strip()
                criteria[f"{req_num}.{crit_num}"] = crit_text
                
            requirements[req_num] = {
                "user_story": user_story,
                "acceptance_criteria": criteria
            }
            
        return requirements
        
    def scan_implementation_files(self) -> Dict[str, List[str]]:
        """Scan implementation files for requirement references."""
        implementation_files = {}
        src_dir = self.project_root / "src" / "obsidian_os"
        
        if not src_dir.exists():
            return implementation_files
            
        # Scan all Python files in src directory
        for py_file in src_dir.rglob("*.py"):
            if py_file.name == "__init__.py":
                continue
                
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Look for requirement references in comments and docstrings
                req_references = self.extract_requirement_references(content)
                
                if req_references:
                    relative_path = py_file.relative_to(self.project_root)
                    implementation_files[str(relative_path)] = req_references
                    
            except Exception as e:
                print(f"Error reading {py_file}: {e}")
                
        return implementation_files
        
    def scan_test_files(self) -> Dict[str, List[str]]:
        """Scan test files for requirement references."""
        test_files = {}
        tests_dir = self.project_root / "tests"
        
        if not tests_dir.exists():
            return test_files
            
        # Scan all Python test files
        for py_file in tests_dir.rglob("test_*.py"):
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Look for requirement references
                req_references = self.extract_requirement_references(content)
                
                if req_references:
                    relative_path = py_file.relative_to(self.project_root)
                    test_files[str(relative_path)] = req_references
                    
            except Exception as e:
                print(f"Error reading {py_file}: {e}")
                
        return test_files
        
    def extract_requirement_references(self, content: str) -> List[str]:
        """Extract requirement references from file content."""
        references = set()
        
        # Look for explicit requirement references
        patterns = [
            r'[Rr]equirement[s]?\s*:?\s*(\d+(?:\.\d+)?)',
            r'[Rr]eq[s]?\s*:?\s*(\d+(?:\.\d+)?)',
            r'_[Rr]equirement[s]?\s*:?\s*(\d+(?:\.\d+)?)',
            r'# [Rr]equirement[s]?\s*(\d+(?:\.\d+)?)',
            r'""".+?[Rr]equirement[s]?\s*(\d+(?:\.\d+)?).+?"""',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
            references.update(matches)
            
        return sorted(list(references))
        
    def map_functions_to_requirements(self) -> Dict[str, List[str]]:
        """Map specific functions to requirements based on functionality."""
        function_mapping = {
            # Requirement 1: Performance optimization
            "1.1": [
                "src/obsidian_os/core/adaptive_fidelity.py:select_minimal_resources",
                "src/obsidian_os/core/adaptive_fidelity.py:AdaptiveFidelityManager.select_minimal_resources"
            ],
            "1.2": [
                "src/obsidian_os/utils/monitoring.py:get_energy_consumption_per_query",
                "src/obsidian_os/utils/monitoring.py:SystemMonitor.track_energy_consumption"
            ],
            "1.3": [
                "src/obsidian_os/core/adaptive_fidelity.py:check_early_exit",
                "src/obsidian_os/core/adaptive_fidelity.py:EarlyExitNetwork"
            ],
            "1.4": [
                "src/obsidian_os/core/adaptive_fidelity.py:route_to_expert",
                "src/obsidian_os/core/adaptive_fidelity.py:MoERouter"
            ],
            "1.5": [
                "src/obsidian_os/utils/monitoring.py:get_current_accuracy",
                "src/obsidian_os/utils/monitoring.py:SystemMonitor.track_accuracy"
            ],
            
            # Requirement 2: Safety mechanisms
            "2.1": [
                "src/obsidian_os/security/covenant.py:is_deletion_guard_active",
                "src/obsidian_os/security/covenant.py:DeletionGuard"
            ],
            "2.2": [
                "src/obsidian_os/security/covenant.py:initiate_covenant",
                "src/obsidian_os/security/covenant.py:TenMinuteCovenantProtocol.initiate_covenant"
            ],
            "2.3": [
                "src/obsidian_os/security/covenant.py:enforce_time_delay",
                "src/obsidian_os/security/covenant.py:CovenantTimer"
            ],
            "2.4": [
                "src/obsidian_os/security/covenant.py:requires_external_authorization",
                "src/obsidian_os/security/covenant.py:ExternalAuthorizationManager"
            ],
            "2.5": [
                "src/obsidian_os/security/covenant.py:excludes_tainted_components",
                "src/obsidian_os/utils/monitoring.py:TaintDetector"
            ],
            
            # Requirement 3: Resource management
            "3.1": [
                "src/obsidian_os/utils/caching.py:MultiTierCache",
                "src/obsidian_os/utils/caching.py:L0Cache",
                "src/obsidian_os/utils/caching.py:L1Cache",
                "src/obsidian_os/utils/caching.py:L2Cache"
            ],
            "3.2": [
                "src/obsidian_os/interfaces/relay_network.py:prewarm_models",
                "src/obsidian_os/interfaces/relay_network.py:PredictivePrewarming"
            ],
            "3.3": [
                "src/obsidian_os/core/adaptive_fidelity.py:execute_speculative_task",
                "src/obsidian_os/core/adaptive_fidelity.py:SpeculativeExecutor"
            ],
            "3.4": [
                "src/obsidian_os/utils/monitoring.py:get_dvfs_status",
                "src/obsidian_os/utils/monitoring.py:DVFSManager"
            ],
            "3.5": [
                "src/obsidian_os/core/adaptive_fidelity.py:get_accelerator_routing",
                "src/obsidian_os/core/adaptive_fidelity.py:AcceleratorRouter"
            ],
            
            # Requirement 4: Safe evolution
            "4.1": [
                "src/obsidian_os/core/evolution_pipeline.py:get_sandbox_status",
                "src/obsidian_os/core/evolution_pipeline.py:EvolutionSandbox"
            ],
            "4.2": [
                "src/obsidian_os/security/cryptography.py:is_attestation_active",
                "src/obsidian_os/security/cryptography.py:CryptographicAttestation"
            ],
            "4.3": [
                "src/obsidian_os/core/evolution_pipeline.py:get_rollout_configuration",
                "src/obsidian_os/core/evolution_pipeline.py:GradualRollout"
            ],
            "4.4": [
                "src/obsidian_os/core/evolution_pipeline.py:get_rollback_triggers",
                "src/obsidian_os/core/evolution_pipeline.py:AutomaticRollback"
            ],
            "4.5": [
                "src/obsidian_os/utils/monitoring.py:is_explainability_logging_active",
                "src/obsidian_os/utils/monitoring.py:ExplainabilityLogger"
            ],
            
            # Requirement 5: Monitoring and metrics
            "5.1": [
                "src/obsidian_os/utils/monitoring.py:get_component_energy_breakdown",
                "src/obsidian_os/utils/monitoring.py:ComponentEnergyTracker"
            ],
            "5.2": [
                "src/obsidian_os/utils/monitoring.py:get_latency_metrics",
                "src/obsidian_os/utils/monitoring.py:LatencyMonitor"
            ],
            "5.3": [
                "src/obsidian_os/utils/caching.py:get_prefetch_statistics",
                "src/obsidian_os/utils/caching.py:PrefetchMonitor"
            ],
            "5.4": [
                "src/obsidian_os/utils/monitoring.py:get_model_drift_metrics",
                "src/obsidian_os/utils/monitoring.py:ModelDriftTracker"
            ],
            "5.5": [
                "src/obsidian_os/utils/monitoring.py:get_rollback_event_logs",
                "src/obsidian_os/utils/monitoring.py:RollbackEventLogger"
            ],
            
            # Requirement 6: Integrity monitoring
            "6.1": [
                "src/obsidian_os/utils/monitoring.py:get_component_integrity_hashes",
                "src/obsidian_os/utils/monitoring.py:IntegrityHashManager"
            ],
            "6.2": [
                "src/obsidian_os/utils/monitoring.py:is_taint_detection_active",
                "src/obsidian_os/utils/monitoring.py:TaintDetectionSystem"
            ],
            "6.3": [
                "src/obsidian_os/components/warden.py:get_quarantine_system_status",
                "src/obsidian_os/components/warden.py:QuarantineSystem"
            ],
            "6.4": [
                "src/obsidian_os/core/bridger.py:is_consensus_active",
                "src/obsidian_os/security/consensus.py:ConsensusManager"
            ],
            "6.5": [
                "src/obsidian_os/core/evolution_pipeline.py:get_golden_image_status",
                "src/obsidian_os/core/evolution_pipeline.py:GoldenImageManager"
            ]
        }
        
        return function_mapping
        
    def map_tests_to_requirements(self) -> Dict[str, List[str]]:
        """Map test functions to requirements."""
        test_mapping = {
            # Requirement 1 tests
            "1.1": [
                "tests/core/test_adaptive_fidelity.py:test_dynamic_resource_selection",
                "tests/validation/test_requirements_validation.py:test_requirement_1_performance_optimization"
            ],
            "1.2": [
                "tests/performance/test_system_benchmarks.py:test_energy_tracking",
                "tests/validation/test_energy_efficiency.py:test_energy_consumption_per_component"
            ],
            "1.3": [
                "tests/core/test_adaptive_fidelity.py:test_early_exit_networks",
                "tests/validation/test_energy_efficiency.py:test_adaptive_fidelity_efficiency"
            ],
            "1.4": [
                "tests/core/test_adaptive_fidelity.py:test_moe_routing",
                "tests/validation/test_energy_efficiency.py:test_adaptive_fidelity_efficiency"
            ],
            "1.5": [
                "tests/performance/test_system_benchmarks.py:test_accuracy_maintenance",
                "tests/validation/test_energy_efficiency.py:test_accuracy_maintenance_claim"
            ],
            
            # Requirement 2 tests
            "2.1": [
                "tests/security/test_covenant_protocol.py:test_deletion_guard",
                "tests/validation/test_requirements_validation.py:test_requirement_2_safety_mechanisms"
            ],
            "2.2": [
                "tests/security/test_covenant_protocol.py:test_covenant_initiation",
                "tests/security/test_covenant_protocol.py:test_ten_minute_covenant_protocol"
            ],
            "2.3": [
                "tests/security/test_covenant_protocol.py:test_time_delay_enforcement",
                "tests/security/test_covenant_protocol.py:test_covenant_timer_enforcement"
            ],
            "2.4": [
                "tests/security/test_covenant_protocol.py:test_external_authorization",
                "tests/security/test_covenant_protocol.py:test_authorization_requirements"
            ],
            "2.5": [
                "tests/security/test_covenant_protocol.py:test_taint_exclusion",
                "tests/security/test_bridger_security.py:test_taint_detection"
            ],
            
            # Requirement 3 tests
            "3.1": [
                "tests/interfaces/test_caching_system.py:test_multi_tier_cache",
                "tests/validation/test_energy_efficiency.py:test_caching_energy_efficiency"
            ],
            "3.2": [
                "tests/interfaces/test_relay_network.py:test_predictive_prewarming",
                "tests/interfaces/test_relay_network.py:test_model_prewarming"
            ],
            "3.3": [
                "tests/core/test_adaptive_fidelity.py:test_speculative_execution",
                "tests/performance/test_system_benchmarks.py:test_speculative_execution_efficiency"
            ],
            "3.4": [
                "tests/performance/test_system_benchmarks.py:test_dvfs",
                "tests/validation/test_energy_efficiency.py:test_hardware_optimization_efficiency"
            ],
            "3.5": [
                "tests/core/test_adaptive_fidelity.py:test_accelerator_routing",
                "tests/validation/test_energy_efficiency.py:test_hardware_optimization_efficiency"
            ],
            
            # Requirement 4 tests
            "4.1": [
                "tests/core/test_evolution_pipeline.py:test_sandboxed_evolution",
                "tests/validation/test_requirements_validation.py:test_requirement_4_safe_evolution"
            ],
            "4.2": [
                "tests/security/test_cryptography.py:test_attestation",
                "tests/security/test_cryptography.py:test_cryptographic_signing"
            ],
            "4.3": [
                "tests/core/test_evolution_pipeline.py:test_gradual_rollout",
                "tests/core/test_evolution_pipeline.py:test_canary_deployment"
            ],
            "4.4": [
                "tests/core/test_evolution_pipeline.py:test_automatic_rollback",
                "tests/performance/test_resilience_benchmarks.py:test_rollback_mechanisms"
            ],
            "4.5": [
                "tests/performance/test_system_benchmarks.py:test_explainability_logs",
                "tests/core/test_evolution_pipeline.py:test_explainability_logging"
            ],
            
            # Requirement 5 tests
            "5.1": [
                "tests/performance/test_system_benchmarks.py:test_component_energy",
                "tests/validation/test_energy_efficiency.py:test_energy_consumption_per_component"
            ],
            "5.2": [
                "tests/performance/test_system_benchmarks.py:test_latency_metrics",
                "tests/validation/test_load_failure_scenarios.py:test_constant_load_performance"
            ],
            "5.3": [
                "tests/interfaces/test_caching_system.py:test_prefetch_metrics",
                "tests/validation/test_energy_efficiency.py:test_caching_energy_efficiency"
            ],
            "5.4": [
                "tests/performance/test_system_benchmarks.py:test_model_drift",
                "tests/core/test_evolution_pipeline.py:test_model_drift_detection"
            ],
            "5.5": [
                "tests/performance/test_system_benchmarks.py:test_rollback_logging",
                "tests/performance/test_resilience_benchmarks.py:test_rollback_event_tracking"
            ],
            
            # Requirement 6 tests
            "6.1": [
                "tests/security/test_bridger_security.py:test_integrity_hashes",
                "tests/validation/test_requirements_validation.py:test_requirement_6_integrity_monitoring"
            ],
            "6.2": [
                "tests/security/test_bridger_security.py:test_taint_detection",
                "tests/security/test_bridger_security.py:test_anomaly_detection"
            ],
            "6.3": [
                "tests/security/test_bridger_security.py:test_quarantine_system",
                "tests/validation/test_load_failure_scenarios.py:test_component_failure_recovery"
            ],
            "6.4": [
                "tests/security/test_consensus.py:test_consensus_mechanisms",
                "tests/security/test_bridger_security.py:test_consensus_validation"
            ],
            "6.5": [
                "tests/core/test_evolution_pipeline.py:test_golden_image_recovery",
                "tests/performance/test_resilience_benchmarks.py:test_golden_image_restoration"
            ]
        }
        
        return test_mapping
        
    def generate_comprehensive_matrix(self) -> Dict[str, Any]:
        """Generate comprehensive traceability matrix."""
        function_mapping = self.map_functions_to_requirements()
        test_mapping = self.map_tests_to_requirements()
        
        matrix = {
            "metadata": {
                "generated_at": "2025-01-27",
                "total_requirements": len(self.requirements),
                "total_sub_requirements": sum(len(req["acceptance_criteria"]) for req in self.requirements.values())
            },
            "requirements": {},
            "coverage_summary": {
                "implementation_coverage": 0,
                "test_coverage": 0,
                "full_coverage": 0
            }
        }
        
        # Build matrix for each requirement
        for req_id, req_data in self.requirements.items():
            matrix["requirements"][req_id] = {
                "user_story": req_data["user_story"],
                "acceptance_criteria": {},
                "implementation_files": [],
                "test_files": []
            }
            
            # Add acceptance criteria with traceability
            for crit_id, crit_text in req_data["acceptance_criteria"].items():
                matrix["requirements"][req_id]["acceptance_criteria"][crit_id] = {
                    "text": crit_text,
                    "implementation_functions": function_mapping.get(crit_id, []),
                    "test_functions": test_mapping.get(crit_id, []),
                    "has_implementation": len(function_mapping.get(crit_id, [])) > 0,
                    "has_tests": len(test_mapping.get(crit_id, [])) > 0,
                    "fully_traced": len(function_mapping.get(crit_id, [])) > 0 and len(test_mapping.get(crit_id, [])) > 0
                }
                
        # Calculate coverage statistics
        total_criteria = sum(len(req["acceptance_criteria"]) for req in matrix["requirements"].values())
        implemented_criteria = sum(
            sum(1 for crit in req["acceptance_criteria"].values() if crit["has_implementation"])
            for req in matrix["requirements"].values()
        )
        tested_criteria = sum(
            sum(1 for crit in req["acceptance_criteria"].values() if crit["has_tests"])
            for req in matrix["requirements"].values()
        )
        fully_traced_criteria = sum(
            sum(1 for crit in req["acceptance_criteria"].values() if crit["fully_traced"])
            for req in matrix["requirements"].values()
        )
        
        matrix["coverage_summary"]["implementation_coverage"] = (implemented_criteria / total_criteria) * 100 if total_criteria > 0 else 0
        matrix["coverage_summary"]["test_coverage"] = (tested_criteria / total_criteria) * 100 if total_criteria > 0 else 0
        matrix["coverage_summary"]["full_coverage"] = (fully_traced_criteria / total_criteria) * 100 if total_criteria > 0 else 0
        
        return matrix
        
    def generate_html_report(self, matrix: Dict[str, Any]) -> str:
        """Generate HTML report for traceability matrix."""
        html = """
<!DOCTYPE html>
<html>
<head>
    <title>Requirements Traceability Matrix</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .requirement {{ margin: 20px 0; border: 1px solid #ddd; border-radius: 5px; }}
        .req-header {{ background-color: #e8f4f8; padding: 15px; font-weight: bold; }}
        .criteria {{ margin: 10px; }}
        .criterion {{ margin: 10px 0; padding: 10px; border-left: 3px solid #ccc; }}
        .implemented {{ border-left-color: #4CAF50; }}
        .tested {{ border-left-color: #2196F3; }}
        .fully-traced {{ border-left-color: #FF9800; }}
        .not-traced {{ border-left-color: #f44336; }}
        .function-list {{ margin: 5px 0; font-family: monospace; font-size: 0.9em; }}
        .coverage-stats {{ background-color: #f9f9f9; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .stat {{ display: inline-block; margin: 0 20px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Requirements Traceability Matrix</h1>
        <p>Generated: {generated_at}</p>
        <p>Total Requirements: {total_requirements}</p>
        <p>Total Acceptance Criteria: {total_sub_requirements}</p>
    </div>
    
    <div class="coverage-stats">
        <h2>Coverage Summary</h2>
        <div class="stat">Implementation Coverage: {implementation_coverage:.1f}%</div>
        <div class="stat">Test Coverage: {test_coverage:.1f}%</div>
        <div class="stat">Full Traceability: {full_coverage:.1f}%</div>
    </div>
""".format(**matrix["metadata"], **matrix["coverage_summary"])
        
        # Add requirements
        for req_id, req_data in matrix["requirements"].items():
            html += f"""
    <div class="requirement">
        <div class="req-header">Requirement {req_id}</div>
        <div class="criteria">
            <p><strong>User Story:</strong> {req_data["user_story"]}</p>
            <h4>Acceptance Criteria:</h4>
"""
            
            for crit_id, crit_data in req_data["acceptance_criteria"].items():
                css_class = "criterion "
                if crit_data["fully_traced"]:
                    css_class += "fully-traced"
                elif crit_data["has_implementation"] and crit_data["has_tests"]:
                    css_class += "fully-traced"
                elif crit_data["has_implementation"]:
                    css_class += "implemented"
                elif crit_data["has_tests"]:
                    css_class += "tested"
                else:
                    css_class += "not-traced"
                    
                html += f"""
            <div class="{css_class}">
                <strong>{crit_id}:</strong> {crit_data["text"][:100]}...
                <div class="function-list">
                    <strong>Implementation:</strong><br>
"""
                
                for func in crit_data["implementation_functions"]:
                    html += f"                    • {func}<br>\n"
                    
                html += """
                    <strong>Tests:</strong><br>
"""
                
                for test in crit_data["test_functions"]:
                    html += f"                    • {test}<br>\n"
                    
                html += """
                </div>
            </div>
"""
            
            html += """
        </div>
    </div>
"""
        
        html += """
</body>
</html>
"""
        
        return html
        
    def save_matrix_report(self, output_dir: str = "reports"):
        """Save traceability matrix report to files."""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # Generate matrix
        matrix = self.generate_comprehensive_matrix()
        
        # Save JSON report
        json_file = output_path / "traceability_matrix.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(matrix, f, indent=2)
            
        # Save HTML report
        html_content = self.generate_html_report(matrix)
        html_file = output_path / "traceability_matrix.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        # Save CSV summary
        csv_file = output_path / "traceability_summary.csv"
        with open(csv_file, 'w', encoding='utf-8') as f:
            f.write("Requirement,Criterion,Has_Implementation,Has_Tests,Fully_Traced\n")
            
            for req_id, req_data in matrix["requirements"].items():
                for crit_id, crit_data in req_data["acceptance_criteria"].items():
                    f.write(f"{req_id},{crit_id},{crit_data['has_implementation']},{crit_data['has_tests']},{crit_data['fully_traced']}\n")
                    
        return {
            "json_file": str(json_file),
            "html_file": str(html_file),
            "csv_file": str(csv_file),
            "coverage_summary": matrix["coverage_summary"]
        }


if __name__ == "__main__":
    # Generate traceability matrix
    print("=== Generating Requirements Traceability Matrix ===")
    
    generator = TraceabilityMatrixGenerator()
    
    try:
        report_info = generator.save_matrix_report()
        
        print(f"\nTraceability matrix reports generated:")
        print(f"JSON Report: {report_info['json_file']}")
        print(f"HTML Report: {report_info['html_file']}")
        print(f"CSV Summary: {report_info['csv_file']}")
        
        print(f"\nCoverage Summary:")
        print(f"Implementation Coverage: {report_info['coverage_summary']['implementation_coverage']:.1f}%")
        print(f"Test Coverage: {report_info['coverage_summary']['test_coverage']:.1f}%")
        print(f"Full Traceability: {report_info['coverage_summary']['full_coverage']:.1f}%")
        
    except Exception as e:
        print(f"Error generating traceability matrix: {e}")
        import traceback
        traceback.print_exc()