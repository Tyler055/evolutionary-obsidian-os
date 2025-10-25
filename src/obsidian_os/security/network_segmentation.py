"""
Network segmentation and firewall rules for component isolation in ObsidianOS.

Implements network-level security controls to isolate AI components and prevent
unauthorized communication between system tiers.
"""

import asyncio
import ipaddress
import socket
import time
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import json

from obsidian_os.utils.logging import get_component_logger


class NetworkZone(Enum):
    """Network security zones for component isolation."""
    CORE_GOVERNANCE = "core_governance"  # Super AI Alpha/Omega, Bridger
    SPECIALIZED_AI = "specialized_ai"    # Six specialized AI components
    INTERFACE_LAYER = "interface_layer"  # Persona and Relay network
    MANAGEMENT = "management"            # Monitoring, logging, admin
    EXTERNAL = "external"                # External connections
    DMZ = "dmz"                         # Demilitarized zone


class TrafficDirection(Enum):
    """Network traffic direction."""
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    BIDIRECTIONAL = "bidirectional"


class Protocol(Enum):
    """Network protocols."""
    TCP = "tcp"
    UDP = "udp"
    ICMP = "icmp"
    BINARY_FRAME = "binary_frame"  # Custom ObsidianOS protocol


@dataclass
class NetworkRule:
    """Network firewall rule definition."""
    rule_id: str
    name: str
    source_zone: NetworkZone
    destination_zone: NetworkZone
    protocol: Protocol
    source_ports: List[int] = field(default_factory=list)
    destination_ports: List[int] = field(default_factory=list)
    direction: TrafficDirection = TrafficDirection.BIDIRECTIONAL
    action: str = "ALLOW"  # ALLOW, DENY, LOG
    priority: int = 100
    enabled: bool = True
    created_at: float = field(default_factory=time.time)
    
    def matches_traffic(self, 
                       src_zone: NetworkZone, 
                       dst_zone: NetworkZone,
                       protocol: Protocol,
                       src_port: int = 0,
                       dst_port: int = 0) -> bool:
        """Check if this rule matches the given traffic."""
        if not self.enabled:
            return False
        
        # Check zones
        if self.source_zone != src_zone or self.destination_zone != dst_zone:
            return False
        
        # Check protocol
        if self.protocol != protocol:
            return False
        
        # Check ports if specified
        if self.source_ports and src_port not in self.source_ports:
            return False
        
        if self.destination_ports and dst_port not in self.destination_ports:
            return False
        
        return True


@dataclass
class ComponentNetworkConfig:
    """Network configuration for a system component."""
    component_id: int
    component_name: str
    zone: NetworkZone
    ip_address: str
    allowed_ports: List[int] = field(default_factory=list)
    max_connections: int = 100
    rate_limit_per_second: int = 1000
    isolation_level: str = "strict"  # strict, moderate, permissive


@dataclass
class NetworkTrafficLog:
    """Network traffic log entry."""
    timestamp: float
    source_ip: str
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: Protocol
    source_zone: NetworkZone
    destination_zone: NetworkZone
    action: str
    rule_id: Optional[str] = None
    bytes_transferred: int = 0
    connection_duration: float = 0.0


class NetworkSegmentationManager:
    """
    Manages network segmentation and firewall rules for ObsidianOS components.
    
    Implements zone-based security with strict isolation between system tiers
    and comprehensive traffic monitoring and control.
    """
    
    def __init__(self):
        """Initialize the network segmentation manager."""
        self.logger = get_component_logger("network_segmentation")
        
        # Network configuration
        self.zones: Dict[NetworkZone, Dict[str, Any]] = {}
        self.components: Dict[int, ComponentNetworkConfig] = {}
        self.firewall_rules: Dict[str, NetworkRule] = {}
        
        # Traffic monitoring
        self.traffic_logs: List[NetworkTrafficLog] = []
        self.connection_counts: Dict[str, int] = {}
        self.rate_limits: Dict[str, List[float]] = {}
        
        # Security policies
        self.default_policies = {
            'deny_all_by_default': True,
            'log_all_traffic': True,
            'enable_intrusion_detection': True,
            'max_log_entries': 100000
        }
        
        # Initialize default zones and rules
        self._initialize_default_zones()
        self._initialize_default_rules()
    
    def _initialize_default_zones(self) -> None:
        """Initialize default network zones with security policies."""
        self.zones = {
            NetworkZone.CORE_GOVERNANCE: {
                'name': 'Core Governance',
                'description': 'Super AI Alpha/Omega and Bridger components',
                'security_level': 'maximum',
                'allowed_protocols': [Protocol.BINARY_FRAME],
                'default_ports': [8001, 8002, 8003],
                'isolation_enabled': True,
                'monitoring_level': 'verbose'
            },
            NetworkZone.SPECIALIZED_AI: {
                'name': 'Specialized AI Components',
                'description': 'Six specialized AI components (Sentinel, Interpreter, etc.)',
                'security_level': 'high',
                'allowed_protocols': [Protocol.BINARY_FRAME, Protocol.TCP],
                'default_ports': [8010, 8011, 8012, 8013, 8014, 8015],
                'isolation_enabled': True,
                'monitoring_level': 'standard'
            },
            NetworkZone.INTERFACE_LAYER: {
                'name': 'Interface Layer',
                'description': 'Persona and Relay network components',
                'security_level': 'medium',
                'allowed_protocols': [Protocol.TCP, Protocol.UDP, Protocol.BINARY_FRAME],
                'default_ports': [8020, 8021, 8022, 8023, 8024, 8025, 8026, 8027],
                'isolation_enabled': False,
                'monitoring_level': 'standard'
            },
            NetworkZone.MANAGEMENT: {
                'name': 'Management Zone',
                'description': 'Monitoring, logging, and administrative components',
                'security_level': 'medium',
                'allowed_protocols': [Protocol.TCP, Protocol.UDP],
                'default_ports': [9090, 3000, 8080, 22],
                'isolation_enabled': False,
                'monitoring_level': 'basic'
            },
            NetworkZone.DMZ: {
                'name': 'Demilitarized Zone',
                'description': 'External-facing services with limited access',
                'security_level': 'high',
                'allowed_protocols': [Protocol.TCP, Protocol.UDP],
                'default_ports': [80, 443, 8443],
                'isolation_enabled': True,
                'monitoring_level': 'verbose'
            },
            NetworkZone.EXTERNAL: {
                'name': 'External Network',
                'description': 'External networks and internet',
                'security_level': 'untrusted',
                'allowed_protocols': [Protocol.TCP, Protocol.UDP, Protocol.ICMP],
                'default_ports': [],
                'isolation_enabled': True,
                'monitoring_level': 'verbose'
            }
        }
        
        self.logger.info(f"Initialized {len(self.zones)} network security zones")
    
    def _initialize_default_rules(self) -> None:
        """Initialize default firewall rules for secure operation."""
        default_rules = [
            # Core Governance isolation - only allow specific inter-component communication
            NetworkRule(
                rule_id="core_governance_internal",
                name="Core Governance Internal Communication",
                source_zone=NetworkZone.CORE_GOVERNANCE,
                destination_zone=NetworkZone.CORE_GOVERNANCE,
                protocol=Protocol.BINARY_FRAME,
                destination_ports=[8001, 8002, 8003],
                action="ALLOW",
                priority=10
            ),
            
            # Core Governance to Specialized AI - controlled access
            NetworkRule(
                rule_id="core_to_specialized",
                name="Core Governance to Specialized AI",
                source_zone=NetworkZone.CORE_GOVERNANCE,
                destination_zone=NetworkZone.SPECIALIZED_AI,
                protocol=Protocol.BINARY_FRAME,
                destination_ports=[8010, 8011, 8012, 8013, 8014, 8015],
                action="ALLOW",
                priority=20
            ),
            
            # Specialized AI to Core Governance - response traffic
            NetworkRule(
                rule_id="specialized_to_core",
                name="Specialized AI to Core Governance",
                source_zone=NetworkZone.SPECIALIZED_AI,
                destination_zone=NetworkZone.CORE_GOVERNANCE,
                protocol=Protocol.BINARY_FRAME,
                destination_ports=[8001, 8002, 8003],
                action="ALLOW",
                priority=21
            ),
            
            # Interface Layer to Specialized AI - user request flow
            NetworkRule(
                rule_id="interface_to_specialized",
                name="Interface Layer to Specialized AI",
                source_zone=NetworkZone.INTERFACE_LAYER,
                destination_zone=NetworkZone.SPECIALIZED_AI,
                protocol=Protocol.BINARY_FRAME,
                destination_ports=[8010, 8011, 8012, 8013, 8014, 8015],
                action="ALLOW",
                priority=30
            ),
            
            # Specialized AI to Interface Layer - response traffic
            NetworkRule(
                rule_id="specialized_to_interface",
                name="Specialized AI to Interface Layer",
                source_zone=NetworkZone.SPECIALIZED_AI,
                destination_zone=NetworkZone.INTERFACE_LAYER,
                protocol=Protocol.BINARY_FRAME,
                destination_ports=[8020, 8021, 8022, 8023, 8024, 8025, 8026, 8027],
                action="ALLOW",
                priority=31
            ),
            
            # Management zone access to all zones for monitoring
            NetworkRule(
                rule_id="management_monitoring",
                name="Management Monitoring Access",
                source_zone=NetworkZone.MANAGEMENT,
                destination_zone=NetworkZone.CORE_GOVERNANCE,
                protocol=Protocol.TCP,
                destination_ports=[9090, 8080],
                action="ALLOW",
                priority=40
            ),
            
            # DMZ to Interface Layer - external user access
            NetworkRule(
                rule_id="dmz_to_interface",
                name="DMZ to Interface Layer",
                source_zone=NetworkZone.DMZ,
                destination_zone=NetworkZone.INTERFACE_LAYER,
                protocol=Protocol.TCP,
                destination_ports=[8020],
                action="ALLOW",
                priority=50
            ),
            
            # Deny all other traffic by default
            NetworkRule(
                rule_id="default_deny_all",
                name="Default Deny All",
                source_zone=NetworkZone.EXTERNAL,
                destination_zone=NetworkZone.CORE_GOVERNANCE,
                protocol=Protocol.TCP,
                action="DENY",
                priority=1000
            )
        ]
        
        for rule in default_rules:
            self.firewall_rules[rule.rule_id] = rule
        
        self.logger.info(f"Initialized {len(default_rules)} default firewall rules")
    
    def register_component(self, 
                          component_id: int,
                          component_name: str,
                          zone: NetworkZone,
                          ip_address: str,
                          allowed_ports: List[int] = None) -> bool:
        """
        Register a component in the network segmentation system.
        
        Args:
            component_id: Component identifier
            component_name: Human-readable component name
            zone: Network zone for the component
            ip_address: IP address of the component
            allowed_ports: List of allowed ports for the component
            
        Returns:
            True if registration successful
        """
        try:
            # Validate IP address
            ipaddress.ip_address(ip_address)
            
            # Use zone default ports if none specified
            if allowed_ports is None:
                allowed_ports = self.zones[zone]['default_ports']
            
            config = ComponentNetworkConfig(
                component_id=component_id,
                component_name=component_name,
                zone=zone,
                ip_address=ip_address,
                allowed_ports=allowed_ports,
                max_connections=self.zones[zone].get('max_connections', 100),
                rate_limit_per_second=self.zones[zone].get('rate_limit', 1000)
            )
            
            self.components[component_id] = config
            
            self.logger.info(f"Registered component {component_name} (ID: {component_id}) "
                           f"in zone {zone.value} at {ip_address}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register component {component_id}: {e}")
            return False
    
    def add_firewall_rule(self, rule: NetworkRule) -> bool:
        """
        Add a new firewall rule.
        
        Args:
            rule: Firewall rule to add
            
        Returns:
            True if rule added successfully
        """
        if rule.rule_id in self.firewall_rules:
            self.logger.warning(f"Firewall rule {rule.rule_id} already exists")
            return False
        
        self.firewall_rules[rule.rule_id] = rule
        self.logger.info(f"Added firewall rule: {rule.name}")
        return True
    
    def remove_firewall_rule(self, rule_id: str) -> bool:
        """
        Remove a firewall rule.
        
        Args:
            rule_id: Rule identifier to remove
            
        Returns:
            True if rule removed successfully
        """
        if rule_id not in self.firewall_rules:
            return False
        
        rule = self.firewall_rules.pop(rule_id)
        self.logger.info(f"Removed firewall rule: {rule.name}")
        return True
    
    def check_traffic_allowed(self,
                            source_component_id: int,
                            destination_component_id: int,
                            protocol: Protocol,
                            destination_port: int) -> Tuple[bool, Optional[str]]:
        """
        Check if traffic between components is allowed by firewall rules.
        
        Args:
            source_component_id: Source component ID
            destination_component_id: Destination component ID
            protocol: Network protocol
            destination_port: Destination port
            
        Returns:
            Tuple of (is_allowed, rule_id_or_reason)
        """
        # Get component configurations
        src_config = self.components.get(source_component_id)
        dst_config = self.components.get(destination_component_id)
        
        if not src_config or not dst_config:
            return False, "Component not registered"
        
        # Check rate limiting
        if not self._check_rate_limit(source_component_id):
            return False, "Rate limit exceeded"
        
        # Check connection limits
        if not self._check_connection_limit(source_component_id, destination_component_id):
            return False, "Connection limit exceeded"
        
        # Find matching firewall rules (sorted by priority)
        matching_rules = []
        for rule in self.firewall_rules.values():
            if rule.matches_traffic(
                src_config.zone, 
                dst_config.zone, 
                protocol, 
                0,  # source port not checked in this implementation
                destination_port
            ):
                matching_rules.append(rule)
        
        # Sort by priority (lower number = higher priority)
        matching_rules.sort(key=lambda r: r.priority)
        
        # Apply first matching rule
        if matching_rules:
            rule = matching_rules[0]
            is_allowed = rule.action == "ALLOW"
            
            # Log traffic
            self._log_traffic(
                src_config.ip_address,
                dst_config.ip_address,
                0,  # source port
                destination_port,
                protocol,
                src_config.zone,
                dst_config.zone,
                rule.action,
                rule.rule_id
            )
            
            return is_allowed, rule.rule_id
        
        # Default deny if no rules match
        self._log_traffic(
            src_config.ip_address,
            dst_config.ip_address,
            0,
            destination_port,
            protocol,
            src_config.zone,
            dst_config.zone,
            "DENY",
            "default_deny"
        )
        
        return False, "No matching allow rule (default deny)"
    
    def _check_rate_limit(self, component_id: int) -> bool:
        """Check if component is within rate limits."""
        current_time = time.time()
        component_key = f"component_{component_id}"
        
        if component_key not in self.rate_limits:
            self.rate_limits[component_key] = []
        
        # Clean old entries (older than 1 second)
        self.rate_limits[component_key] = [
            t for t in self.rate_limits[component_key] 
            if current_time - t < 1.0
        ]
        
        # Check rate limit
        config = self.components.get(component_id)
        if config and len(self.rate_limits[component_key]) >= config.rate_limit_per_second:
            return False
        
        # Add current request
        self.rate_limits[component_key].append(current_time)
        return True
    
    def _check_connection_limit(self, source_id: int, destination_id: int) -> bool:
        """Check if connection limit is exceeded."""
        connection_key = f"{source_id}_{destination_id}"
        current_connections = self.connection_counts.get(connection_key, 0)
        
        src_config = self.components.get(source_id)
        if src_config and current_connections >= src_config.max_connections:
            return False
        
        return True
    
    def _log_traffic(self,
                    source_ip: str,
                    destination_ip: str,
                    source_port: int,
                    destination_port: int,
                    protocol: Protocol,
                    source_zone: NetworkZone,
                    destination_zone: NetworkZone,
                    action: str,
                    rule_id: Optional[str] = None) -> None:
        """Log network traffic for monitoring and analysis."""
        log_entry = NetworkTrafficLog(
            timestamp=time.time(),
            source_ip=source_ip,
            destination_ip=destination_ip,
            source_port=source_port,
            destination_port=destination_port,
            protocol=protocol,
            source_zone=source_zone,
            destination_zone=destination_zone,
            action=action,
            rule_id=rule_id
        )
        
        self.traffic_logs.append(log_entry)
        
        # Maintain log size limit
        if len(self.traffic_logs) > self.default_policies['max_log_entries']:
            self.traffic_logs = self.traffic_logs[-self.default_policies['max_log_entries']:]
        
        # Log security events
        if action == "DENY":
            self.logger.warning(f"DENIED traffic: {source_ip}:{source_port} -> "
                              f"{destination_ip}:{destination_port} ({protocol.value}) "
                              f"[{source_zone.value} -> {destination_zone.value}]")
    
    def get_traffic_statistics(self, time_window: int = 3600) -> Dict[str, Any]:
        """
        Get network traffic statistics for the specified time window.
        
        Args:
            time_window: Time window in seconds (default: 1 hour)
            
        Returns:
            Dictionary containing traffic statistics
        """
        current_time = time.time()
        cutoff_time = current_time - time_window
        
        # Filter logs within time window
        recent_logs = [log for log in self.traffic_logs if log.timestamp >= cutoff_time]
        
        # Calculate statistics
        total_connections = len(recent_logs)
        allowed_connections = len([log for log in recent_logs if log.action == "ALLOW"])
        denied_connections = len([log for log in recent_logs if log.action == "DENY"])
        
        # Zone-based statistics
        zone_stats = {}
        for zone in NetworkZone:
            zone_traffic = [log for log in recent_logs 
                          if log.source_zone == zone or log.destination_zone == zone]
            zone_stats[zone.value] = {
                'total_traffic': len(zone_traffic),
                'inbound': len([log for log in zone_traffic if log.destination_zone == zone]),
                'outbound': len([log for log in zone_traffic if log.source_zone == zone])
            }
        
        # Protocol statistics
        protocol_stats = {}
        for protocol in Protocol:
            protocol_traffic = [log for log in recent_logs if log.protocol == protocol]
            protocol_stats[protocol.value] = len(protocol_traffic)
        
        return {
            'time_window_seconds': time_window,
            'total_connections': total_connections,
            'allowed_connections': allowed_connections,
            'denied_connections': denied_connections,
            'denial_rate': denied_connections / max(total_connections, 1),
            'zone_statistics': zone_stats,
            'protocol_statistics': protocol_stats,
            'active_components': len(self.components),
            'active_rules': len([rule for rule in self.firewall_rules.values() if rule.enabled])
        }
    
    def export_configuration(self) -> Dict[str, Any]:
        """Export network segmentation configuration."""
        return {
            'zones': {zone.value: config for zone, config in self.zones.items()},
            'components': {
                comp_id: {
                    'component_name': config.component_name,
                    'zone': config.zone.value,
                    'ip_address': config.ip_address,
                    'allowed_ports': config.allowed_ports,
                    'max_connections': config.max_connections,
                    'rate_limit_per_second': config.rate_limit_per_second
                }
                for comp_id, config in self.components.items()
            },
            'firewall_rules': {
                rule_id: {
                    'name': rule.name,
                    'source_zone': rule.source_zone.value,
                    'destination_zone': rule.destination_zone.value,
                    'protocol': rule.protocol.value,
                    'destination_ports': rule.destination_ports,
                    'action': rule.action,
                    'priority': rule.priority,
                    'enabled': rule.enabled
                }
                for rule_id, rule in self.firewall_rules.items()
            },
            'policies': self.default_policies
        }
    
    async def enforce_isolation(self) -> Dict[str, Any]:
        """
        Enforce network isolation policies and return enforcement results.
        
        Returns:
            Dictionary containing enforcement results and any violations found
        """
        violations = []
        enforcement_actions = []
        
        try:
            # Check for unauthorized connections
            current_time = time.time()
            recent_logs = [log for log in self.traffic_logs 
                          if current_time - log.timestamp < 300]  # Last 5 minutes
            
            # Identify potential violations
            for log in recent_logs:
                if log.action == "DENY":
                    violations.append({
                        'type': 'unauthorized_connection_attempt',
                        'source': log.source_ip,
                        'destination': log.destination_ip,
                        'timestamp': log.timestamp,
                        'rule_id': log.rule_id
                    })
            
            # Check for rate limit violations
            for component_id, config in self.components.items():
                component_key = f"component_{component_id}"
                if component_key in self.rate_limits:
                    recent_requests = len(self.rate_limits[component_key])
                    if recent_requests > config.rate_limit_per_second * 0.9:  # 90% threshold
                        violations.append({
                            'type': 'rate_limit_approaching',
                            'component_id': component_id,
                            'current_rate': recent_requests,
                            'limit': config.rate_limit_per_second
                        })
            
            # Enforce isolation for high-security zones
            for component_id, config in self.components.items():
                if config.zone in [NetworkZone.CORE_GOVERNANCE, NetworkZone.DMZ]:
                    # Additional isolation checks for critical zones
                    enforcement_actions.append({
                        'action': 'enhanced_monitoring',
                        'component_id': component_id,
                        'zone': config.zone.value,
                        'timestamp': current_time
                    })
            
            self.logger.info(f"Network isolation enforcement complete. "
                           f"Found {len(violations)} violations, "
                           f"took {len(enforcement_actions)} actions")
            
            return {
                'enforcement_timestamp': current_time,
                'violations_found': len(violations),
                'violations': violations,
                'enforcement_actions': enforcement_actions,
                'status': 'completed'
            }
            
        except Exception as e:
            self.logger.error(f"Network isolation enforcement failed: {e}")
            return {
                'enforcement_timestamp': current_time,
                'status': 'failed',
                'error': str(e)
            }