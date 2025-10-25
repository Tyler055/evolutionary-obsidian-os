"""
Interface layer for ObsidianOS.

This module contains the user-facing interfaces, relay network components,
and comprehensive health dashboard system for monitoring and administration.
"""

from .persona import Persona
from .relay_network import RelayNetwork, RelayNode
from .health_dashboard import HealthDashboard, DashboardConfig, DashboardTheme
from .health_dashboard_server import HealthDashboardServer
from .dashboard_integration import (
    DashboardIntegration, 
    DashboardIntegrationConfig,
    start_health_dashboard_system,
    stop_health_dashboard_system
)

# Optional imports
try:
    from .web_dashboard import WebDashboard
except ImportError:
    WebDashboard = None

try:
    from .governance_dashboard import GovernanceDashboard
except ImportError:
    GovernanceDashboard = None

__all__ = [
    'Persona', 
    'RelayNetwork', 
    'RelayNode',
    'HealthDashboard',
    'DashboardConfig',
    'DashboardTheme',
    'HealthDashboardServer',
    'DashboardIntegration',
    'DashboardIntegrationConfig',
    'start_health_dashboard_system',
    'stop_health_dashboard_system'
]

# Add optional exports if available
if WebDashboard:
    __all__.append('WebDashboard')

if GovernanceDashboard:
    __all__.append('GovernanceDashboard')