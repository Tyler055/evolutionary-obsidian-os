"""
Forensic Analysis System for ObsidianOS Security Incidents.

Implements comprehensive forensic analysis capabilities including evidence collection,
timeline reconstruction, attack vector analysis, and digital forensics for security incidents.
"""

import asyncio
import time
import hashlib
import json
import pickle
import gzip
from typing import Dict, List, Optional, Set, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import secrets
import os

from obsidian_os.security.binary_frame import BinaryFrame, OpCode
from obsidian_os.security.advanced_threat_detection import AdvancedThreat, ThreatCategory
from obsidian_os.security.intrusion_detection import SecurityIncident, ThreatLevel
from obsidian_os.security.incident_response import IncidentRecord
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class EvidenceType(Enum):
    """Types of forensic evidence."""
    NETWORK_TRAFFIC = "network_traffic"
    SYSTEM_LOGS = "system_logs"
    BINARY_FRAMES = "binary_frames"
    MEMORY_DUMP = "memory_dump"
    FILE_SYSTEM = "file_system"
    PROCESS_ACTIVITY = "process_activity"
    CRYPTOGRAPHIC_KEYS = "cryptographic_keys"
    CONFIGURATION_FILES = "configuration_files"
    USER_ACTIVITY = "user_activity"
    TIMELINE_DATA = "timeline_data"


class AnalysisType(Enum):
    """Types of forensic analysis."""
    TIMELINE_RECONSTRUCTION = "timeline_reconstruction"
    ATTACK_VECTOR_ANALYSIS = "attack_vector_analysis"
    IMPACT_ASSESSMENT = "impact_assessment"
    ROOT_CAUSE_ANALYSIS = "root_cause_analysis"
    ATTRIBUTION_ANALYSIS = "attribution_analysis"
    MALWARE_ANALYSIS = "malware_analysis"
    NETWORK_ANALYSIS = "network_analysis"
    BEHAVIORAL_ANALYSIS = "behavioral_analysis"


class ForensicPriority(Enum):
    """Priority levels for forensic analysis."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4
    EMERGENCY = 5


@dataclass
class EvidenceItem:
    """Represents a piece of forensic evidence."""
    evidence_id: str
    evidence_type: EvidenceType
    source_component: Optional[int]
    timestamp: float
    data: Any
    metadata: Dict[str, Any] = field(default_factory=dict)
    hash_value: Optional[str] = None
    chain_of_custody: List[str] = field(default_factory=list)
    integrity_verified: bool = False
    
    def __post_init__(self):
        """Calculate hash and initialize chain of custody."""
        if not self.hash_value:
            self.hash_value = self._calculate_hash()
        
        if not self.chain_of_custody:
            self.chain_of_custody.append(f"collected_{int(time.time())}")
    
    def _calculate_hash(self) -> str:
        """Calculate SHA-256 hash of evidence data."""
        try:
            if isinstance(self.data, (dict, list)):
                data_str = json.dumps(self.data, sort_keys=True)
            elif isinstance(self.data, str):
                data_str = self.data
            else:
                data_str = str(self.data)
            
            return hashlib.sha256(data_str.encode()).hexdigest()
        except Exception:
            return hashlib.sha256(str(self.data).encode()).hexdigest()
    
    def verify_integrity(self) -> bool:
        """Verify evidence integrity."""
        current_hash = self._calculate_hash()
        self.integrity_verified = (current_hash == self.hash_value)
        return self.integrity_verified
    
    def add_custody_entry(self, entry: str) -> None:
        """Add entry to chain of custody."""
        self.chain_of_custody.append(f"{entry}_{int(time.time())}")


class ForensicAnalysisSystem:
    """
    Comprehensive forensic analysis system for security incidents.
    
    Provides evidence collection, analysis, and reporting capabilities.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """Initialize forensic analysis system."""
        self.logger = get_component_logger("forensic_analysis_system")
        self.key_manager = key_manager
        
        # Evidence storage
        self.evidence_store: Dict[str, EvidenceItem] = {}
        
        # System state
        self.is_running = False
        
        # Statistics
        self.stats = {
            'incidents_analyzed': 0,
            'evidence_items_collected': 0,
            'analyses_completed': 0,
            'high_priority_cases': 0
        }
    
    async def start_system(self) -> None:
        """Start the forensic analysis system."""
        if self.is_running:
            return
        
        self.is_running = True
        self.logger.info("Forensic analysis system started")
    
    async def stop_system(self) -> None:
        """Stop the forensic analysis system."""
        if not self.is_running:
            return
        
        self.is_running = False
        self.logger.info("Forensic analysis system stopped")
    
    async def collect_evidence(self, 
                             evidence_type: EvidenceType,
                             source_component: Optional[int],
                             data: Any,
                             metadata: Dict[str, Any] = None) -> str:
        """
        Collect and store forensic evidence.
        
        Args:
            evidence_type: Type of evidence being collected
            source_component: Component ID that generated the evidence
            data: Evidence data
            metadata: Additional metadata
            
        Returns:
            Evidence ID for tracking
        """
        try:
            evidence_id = self._generate_evidence_id()
            
            # Create evidence item
            evidence = EvidenceItem(
                evidence_id=evidence_id,
                evidence_type=evidence_type,
                source_component=source_component,
                timestamp=time.time(),
                data=data,
                metadata=metadata or {}
            )
            
            self.evidence_store[evidence_id] = evidence
            self.stats['evidence_items_collected'] += 1
            
            self.logger.info(f"Collected {evidence_type.value} evidence: {evidence_id}")
            return evidence_id
            
        except Exception as e:
            self.logger.error(f"Evidence collection failed: {e}")
            return ""
    
    async def analyze_incident(self, incident: IncidentRecord) -> Dict[str, Any]:
        """
        Perform forensic analysis on an incident.
        
        Args:
            incident: Incident to analyze
            
        Returns:
            Analysis results
        """
        try:
            self.logger.info(f"Starting forensic analysis of incident {incident.incident_id}")
            
            # Collect evidence for the incident
            evidence_ids = await self._collect_incident_evidence(incident)
            
            # Perform timeline reconstruction
            timeline = await self._reconstruct_timeline(evidence_ids)
            
            # Analyze attack vectors
            attack_vectors = await self._analyze_attack_vectors(evidence_ids)
            
            # Assess impact
            impact_assessment = await self._assess_impact(evidence_ids)
            
            # Generate findings
            findings = await self._generate_findings(timeline, attack_vectors, impact_assessment)
            
            analysis_result = {
                'incident_id': incident.incident_id,
                'analysis_timestamp': time.time(),
                'evidence_collected': len(evidence_ids),
                'timeline_events': len(timeline),
                'attack_vectors': attack_vectors,
                'impact_score': impact_assessment.get('impact_score', 0.0),
                'findings': findings,
                'recommendations': self._generate_recommendations(findings)
            }
            
            self.stats['incidents_analyzed'] += 1
            self.stats['analyses_completed'] += 1
            
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"Forensic analysis failed: {e}")
            return {}
    
    async def _collect_incident_evidence(self, incident: IncidentRecord) -> List[str]:
        """Collect evidence related to an incident."""
        evidence_ids = []
        
        try:
            # Collect system logs
            log_data = self._simulate_log_collection(incident)
            log_evidence_id = await self.collect_evidence(
                EvidenceType.SYSTEM_LOGS,
                None,
                log_data,
                {'incident_id': incident.incident_id}
            )
            if log_evidence_id:
                evidence_ids.append(log_evidence_id)
            
            # Collect network traffic data
            network_data = self._simulate_network_collection(incident)
            network_evidence_id = await self.collect_evidence(
                EvidenceType.NETWORK_TRAFFIC,
                None,
                network_data,
                {'incident_id': incident.incident_id}
            )
            if network_evidence_id:
                evidence_ids.append(network_evidence_id)
            
            # Collect binary frame data for affected components
            for component_id in incident.affected_components:
                frame_data = self._simulate_frame_collection(component_id, incident)
                frame_evidence_id = await self.collect_evidence(
                    EvidenceType.BINARY_FRAMES,
                    component_id,
                    frame_data,
                    {'incident_id': incident.incident_id, 'component_id': component_id}
                )
                if frame_evidence_id:
                    evidence_ids.append(frame_evidence_id)
            
            return evidence_ids
            
        except Exception as e:
            self.logger.error(f"Evidence collection failed: {e}")
            return evidence_ids
    
    def _simulate_log_collection(self, incident: IncidentRecord) -> Dict[str, Any]:
        """Simulate collection of system logs."""
        return {
            'incident_id': incident.incident_id,
            'log_entries': [
                {
                    'timestamp': time.time() - 3600,
                    'level': 'WARNING',
                    'message': f'Security event detected: {incident.incident_type}',
                    'component': 'security_monitor'
                },
                {
                    'timestamp': time.time() - 3000,
                    'level': 'ERROR',
                    'message': f'Threat level escalated to {incident.severity.name}',
                    'component': 'threat_detector'
                }
            ],
            'collection_timestamp': time.time()
        }
    
    def _simulate_network_collection(self, incident: IncidentRecord) -> Dict[str, Any]:
        """Simulate collection of network traffic data."""
        return {
            'incident_id': incident.incident_id,
            'connections': [
                {
                    'timestamp': time.time() - 2400,
                    'source_ip': '192.168.1.100',
                    'dest_ip': '192.168.1.200',
                    'protocol': 'TCP',
                    'port': 8080,
                    'bytes_transferred': 1024,
                    'suspicious': True
                }
            ],
            'collection_timestamp': time.time()
        }
    
    def _simulate_frame_collection(self, component_id: int, incident: IncidentRecord) -> Dict[str, Any]:
        """Simulate collection of binary frame data."""
        return {
            'component_id': component_id,
            'incident_id': incident.incident_id,
            'frames': [
                {
                    'timestamp': time.time() - 1800,
                    'opcode': 'CONSENSUS_VOTE',
                    'confidence': 128,
                    'flags': 0x01,
                    'suspicious': True
                }
            ],
            'collection_timestamp': time.time()
        }
    
    async def _reconstruct_timeline(self, evidence_ids: List[str]) -> List[Dict[str, Any]]:
        """Reconstruct timeline of events from evidence."""
        timeline = []
        
        try:
            for evidence_id in evidence_ids:
                evidence = self.evidence_store.get(evidence_id)
                if not evidence:
                    continue
                
                # Extract timeline events based on evidence type
                if evidence.evidence_type == EvidenceType.SYSTEM_LOGS:
                    if isinstance(evidence.data, dict) and 'log_entries' in evidence.data:
                        for entry in evidence.data['log_entries']:
                            timeline.append({
                                'timestamp': entry['timestamp'],
                                'event_type': 'log_entry',
                                'description': entry['message'],
                                'source': entry['component'],
                                'evidence_id': evidence_id
                            })
                
                elif evidence.evidence_type == EvidenceType.NETWORK_TRAFFIC:
                    if isinstance(evidence.data, dict) and 'connections' in evidence.data:
                        for conn in evidence.data['connections']:
                            timeline.append({
                                'timestamp': conn['timestamp'],
                                'event_type': 'network_connection',
                                'description': f"Connection {conn['source_ip']} -> {conn['dest_ip']}:{conn['port']}",
                                'source': 'network_monitor',
                                'evidence_id': evidence_id
                            })
                
                elif evidence.evidence_type == EvidenceType.BINARY_FRAMES:
                    if isinstance(evidence.data, dict) and 'frames' in evidence.data:
                        for frame in evidence.data['frames']:
                            timeline.append({
                                'timestamp': frame['timestamp'],
                                'event_type': 'binary_frame',
                                'description': f"Frame operation: {frame['opcode']}",
                                'source': f"component_{evidence.source_component}",
                                'evidence_id': evidence_id
                            })
            
            # Sort timeline by timestamp
            timeline.sort(key=lambda x: x['timestamp'])
            
            return timeline
            
        except Exception as e:
            self.logger.error(f"Timeline reconstruction failed: {e}")
            return timeline
    
    async def _analyze_attack_vectors(self, evidence_ids: List[str]) -> List[str]:
        """Analyze potential attack vectors from evidence."""
        attack_vectors = []
        
        try:
            for evidence_id in evidence_ids:
                evidence = self.evidence_store.get(evidence_id)
                if not evidence:
                    continue
                
                # Analyze based on evidence type
                if evidence.evidence_type == EvidenceType.NETWORK_TRAFFIC:
                    if isinstance(evidence.data, dict) and 'connections' in evidence.data:
                        suspicious_connections = [
                            conn for conn in evidence.data['connections']
                            if conn.get('suspicious', False)
                        ]
                        if suspicious_connections:
                            attack_vectors.append("Network-based attack")
                
                elif evidence.evidence_type == EvidenceType.BINARY_FRAMES:
                    if isinstance(evidence.data, dict) and 'frames' in evidence.data:
                        consensus_frames = [
                            frame for frame in evidence.data['frames']
                            if 'CONSENSUS' in frame.get('opcode', '')
                        ]
                        if consensus_frames:
                            attack_vectors.append("Consensus manipulation")
            
            return list(set(attack_vectors))  # Remove duplicates
            
        except Exception as e:
            self.logger.error(f"Attack vector analysis failed: {e}")
            return attack_vectors
    
    async def _assess_impact(self, evidence_ids: List[str]) -> Dict[str, Any]:
        """Assess the impact of the incident."""
        try:
            impact_score = 0.0
            affected_systems = set()
            data_compromised = False
            
            for evidence_id in evidence_ids:
                evidence = self.evidence_store.get(evidence_id)
                if not evidence:
                    continue
                
                # Track affected systems
                if evidence.source_component:
                    affected_systems.add(evidence.source_component)
                
                # Check for data compromise indicators
                if evidence.evidence_type == EvidenceType.NETWORK_TRAFFIC:
                    if isinstance(evidence.data, dict) and 'connections' in evidence.data:
                        total_bytes = sum(
                            conn.get('bytes_transferred', 0)
                            for conn in evidence.data['connections']
                        )
                        if total_bytes > 10 * 1024 * 1024:  # 10MB threshold
                            data_compromised = True
                            impact_score += 0.4
            
            # Calculate impact based on affected systems
            impact_score += len(affected_systems) * 0.2
            impact_score = min(1.0, impact_score)  # Cap at 1.0
            
            return {
                'impact_score': impact_score,
                'affected_systems': list(affected_systems),
                'data_compromised': data_compromised,
                'system_count': len(affected_systems)
            }
            
        except Exception as e:
            self.logger.error(f"Impact assessment failed: {e}")
            return {'impact_score': 0.0, 'affected_systems': [], 'data_compromised': False}
    
    async def _generate_findings(self, 
                               timeline: List[Dict[str, Any]], 
                               attack_vectors: List[str],
                               impact_assessment: Dict[str, Any]) -> List[str]:
        """Generate forensic findings from analysis."""
        findings = []
        
        try:
            # Timeline findings
            if len(timeline) > 10:
                findings.append(f"High activity detected: {len(timeline)} events in timeline")
            
            # Attack vector findings
            if attack_vectors:
                findings.append(f"Identified attack vectors: {', '.join(attack_vectors)}")
            
            # Impact findings
            impact_score = impact_assessment.get('impact_score', 0.0)
            if impact_score > 0.7:
                findings.append(f"High impact incident detected (score: {impact_score:.2f})")
            
            if impact_assessment.get('data_compromised', False):
                findings.append("Potential data compromise detected")
            
            # System findings
            affected_count = impact_assessment.get('system_count', 0)
            if affected_count > 3:
                findings.append(f"Multiple systems affected: {affected_count}")
            
            return findings
            
        except Exception as e:
            self.logger.error(f"Findings generation failed: {e}")
            return findings
    
    def _generate_recommendations(self, findings: List[str]) -> List[str]:
        """Generate recommendations based on findings."""
        recommendations = []
        
        try:
            # General recommendations
            recommendations.append("Implement enhanced monitoring for affected components")
            recommendations.append("Review and update security policies")
            
            # Specific recommendations based on findings
            for finding in findings:
                if "attack vectors" in finding.lower():
                    recommendations.append("Update threat detection signatures")
                
                if "data compromise" in finding.lower():
                    recommendations.append("Conduct data breach assessment")
                    recommendations.append("Notify relevant stakeholders")
                
                if "multiple systems" in finding.lower():
                    recommendations.append("Implement network segmentation")
                    recommendations.append("Review lateral movement prevention")
            
            return list(set(recommendations))  # Remove duplicates
            
        except Exception as e:
            self.logger.error(f"Recommendations generation failed: {e}")
            return recommendations
    
    def get_evidence(self, evidence_id: str) -> Optional[EvidenceItem]:
        """Retrieve evidence by ID."""
        return self.evidence_store.get(evidence_id)
    
    def verify_evidence_integrity(self, evidence_id: str) -> bool:
        """Verify integrity of stored evidence."""
        evidence = self.get_evidence(evidence_id)
        if not evidence:
            return False
        
        return evidence.verify_integrity()
    
    def _generate_evidence_id(self) -> str:
        """Generate unique evidence ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"EVD_{timestamp}_{random_suffix}"
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            'is_running': self.is_running,
            'evidence_count': len(self.evidence_store),
            'statistics': self.stats.copy()
        }