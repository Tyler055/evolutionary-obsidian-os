"""
Web Dashboard Interface for ObsidianOS System Monitoring.

Provides a simple HTTP server with real-time dashboard for system health,
performance metrics, alerts, and historical analysis.
"""

import asyncio
import json
import time
from typing import Dict, Any, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading

# Import will be done dynamically to avoid circular imports
from obsidian_os.utils.logging import get_component_logger


class DashboardHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the monitoring dashboard."""
    
    def __init__(self, *args, **kwargs):
        # Import dynamically to avoid circular imports
        from obsidian_os.core.system_integration import get_system_integration
        self.system_integration = get_system_integration()
        self.logger = get_component_logger("web_dashboard")
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests."""
        try:
            parsed_url = urlparse(self.path)
            path = parsed_url.path
            query_params = parse_qs(parsed_url.query)
            
            if path == '/':
                self._serve_dashboard_html()
            elif path == '/api/health':
                self._serve_health_status()
            elif path == '/api/dashboard':
                self._serve_dashboard_data()
            elif path == '/api/diagnostics':
                self._serve_diagnostics()
            elif path == '/api/alerts':
                self._serve_alerts()
            elif path == '/api/historical':
                hours = int(query_params.get('hours', ['24'])[0])
                self._serve_historical_analysis(hours)
            elif path == '/api/metrics':
                component_id = query_params.get('component', [None])[0]
                self._serve_metrics(component_id)
            else:
                self._serve_404()
                
        except Exception as e:
            self.logger.error(f"Request handling error: {e}")
            self._serve_error(str(e))
    
    def do_POST(self):
        """Handle POST requests."""
        try:
            parsed_url = urlparse(self.path)
            path = parsed_url.path
            
            if path == '/api/alerts/acknowledge':
                self._handle_acknowledge_alert()
            elif path == '/api/alerts/resolve':
                self._handle_resolve_alert()
            else:
                self._serve_404()
                
        except Exception as e:
            self.logger.error(f"POST request handling error: {e}")
            self._serve_error(str(e))
    
    def _serve_dashboard_html(self):
        """Serve the main dashboard HTML page."""
        html_content = self._generate_dashboard_html()
        self._send_response(200, html_content, 'text/html')
    
    def _serve_health_status(self):
        """Serve system health status."""
        health_status = asyncio.run(self.system_integration.get_system_health())
        response_data = {
            'system_state': health_status.system_state.value,
            'overall_health_score': health_status.overall_health_score,
            'uptime': health_status.uptime,
            'critical_issues': health_status.critical_issues,
            'warnings': health_status.warnings,
            'timestamp': time.time()
        }
        self._send_json_response(response_data)
    
    def _serve_dashboard_data(self):
        """Serve real-time dashboard data."""
        dashboard_data = self.system_integration.get_monitoring_dashboard()
        self._send_json_response(dashboard_data)
    
    def _serve_diagnostics(self):
        """Serve system diagnostics."""
        diagnostics = self.system_integration.get_system_diagnostics()
        self._send_json_response(diagnostics)
    
    def _serve_alerts(self):
        """Serve active alerts."""
        alerts = self.system_integration.get_active_alerts()
        self._send_json_response({'alerts': alerts})
    
    def _serve_historical_analysis(self, hours: int):
        """Serve historical analysis data."""
        analysis = self.system_integration.get_historical_analysis(hours)
        self._send_json_response(analysis)
    
    def _serve_metrics(self, component_id: Optional[str]):
        """Serve latest metrics data."""
        monitor = self.system_integration.system_monitor
        metrics = monitor.get_latest_metrics(component_id)
        self._send_json_response({'metrics': metrics, 'component_id': component_id})
    
    def _handle_acknowledge_alert(self):
        """Handle alert acknowledgment."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            alert_id = data.get('alert_id')
            
            if alert_id:
                success = self.system_integration.acknowledge_alert(alert_id)
                self._send_json_response({'success': success, 'alert_id': alert_id})
            else:
                self._send_json_response({'error': 'Missing alert_id'}, 400)
                
        except json.JSONDecodeError:
            self._send_json_response({'error': 'Invalid JSON'}, 400)
    
    def _handle_resolve_alert(self):
        """Handle alert resolution."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            alert_id = data.get('alert_id')
            
            if alert_id:
                success = self.system_integration.resolve_alert(alert_id)
                self._send_json_response({'success': success, 'alert_id': alert_id})
            else:
                self._send_json_response({'error': 'Missing alert_id'}, 400)
                
        except json.JSONDecodeError:
            self._send_json_response({'error': 'Invalid JSON'}, 400)
    
    def _send_response(self, status_code: int, content: str, content_type: str):
        """Send HTTP response."""
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def _send_json_response(self, data: Dict[str, Any], status_code: int = 200):
        """Send JSON response."""
        json_content = json.dumps(data, indent=2)
        self._send_response(status_code, json_content, 'application/json')
    
    def _serve_404(self):
        """Serve 404 Not Found response."""
        self._send_response(404, '{"error": "Not Found"}', 'application/json')
    
    def _serve_error(self, error_message: str):
        """Serve error response."""
        self._send_json_response({'error': error_message}, 500)
    
    def _generate_dashboard_html(self) -> str:
        """Generate the main dashboard HTML page."""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ObsidianOS System Dashboard</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #1a1a1a;
            color: #ffffff;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: linear-gradient(135deg, #2c3e50, #34495e);
            border-radius: 10px;
        }
        .dashboard-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .widget {
            background-color: #2c2c2c;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }
        .widget h3 {
            margin-top: 0;
            color: #3498db;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }
        .health-score {
            font-size: 2em;
            font-weight: bold;
            text-align: center;
            padding: 20px;
            border-radius: 10px;
            margin: 10px 0;
        }
        .health-excellent { background-color: #27ae60; }
        .health-good { background-color: #f39c12; }
        .health-poor { background-color: #e74c3c; }
        .metric-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #444;
        }
        .alert {
            padding: 10px;
            margin: 5px 0;
            border-radius: 5px;
            border-left: 4px solid;
        }
        .alert-critical { border-color: #e74c3c; background-color: #2c1810; }
        .alert-error { border-color: #e67e22; background-color: #2c1f10; }
        .alert-warning { border-color: #f39c12; background-color: #2c2410; }
        .alert-info { border-color: #3498db; background-color: #102c2c; }
        .component-status {
            display: flex;
            align-items: center;
            padding: 5px 0;
        }
        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 10px;
        }
        .status-healthy { background-color: #27ae60; }
        .status-degraded { background-color: #f39c12; }
        .status-failed { background-color: #e74c3c; }
        .refresh-button {
            background-color: #3498db;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            margin: 10px 5px;
        }
        .refresh-button:hover {
            background-color: #2980b9;
        }
        .timestamp {
            color: #888;
            font-size: 0.9em;
            text-align: center;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔮 ObsidianOS System Dashboard</h1>
        <p>Real-time monitoring and system health overview</p>
        <button class="refresh-button" onclick="refreshDashboard()">🔄 Refresh</button>
        <button class="refresh-button" onclick="toggleAutoRefresh()">⏱️ Auto Refresh</button>
    </div>

    <div class="dashboard-grid">
        <div class="widget">
            <h3>System Health</h3>
            <div id="system-health">Loading...</div>
        </div>

        <div class="widget">
            <h3>Component Status</h3>
            <div id="component-status">Loading...</div>
        </div>

        <div class="widget">
            <h3>Active Alerts</h3>
            <div id="active-alerts">Loading...</div>
        </div>

        <div class="widget">
            <h3>Performance Metrics</h3>
            <div id="performance-metrics">Loading...</div>
        </div>

        <div class="widget">
            <h3>System Information</h3>
            <div id="system-info">Loading...</div>
        </div>

        <div class="widget">
            <h3>Recent Activity</h3>
            <div id="recent-activity">Loading...</div>
        </div>
    </div>

    <div class="timestamp" id="last-updated">
        Last updated: Never
    </div>

    <script>
        let autoRefreshEnabled = false;
        let refreshInterval;

        async function fetchData(endpoint) {
            try {
                const response = await fetch(endpoint);
                return await response.json();
            } catch (error) {
                console.error('Fetch error:', error);
                return { error: error.message };
            }
        }

        async function refreshDashboard() {
            document.getElementById('last-updated').textContent = 'Last updated: Refreshing...';

            // Fetch all dashboard data
            const [health, diagnostics, alerts, dashboard] = await Promise.all([
                fetchData('/api/health'),
                fetchData('/api/diagnostics'),
                fetchData('/api/alerts'),
                fetchData('/api/dashboard')
            ]);

            updateSystemHealth(health);
            updateComponentStatus(diagnostics);
            updateActiveAlerts(alerts);
            updatePerformanceMetrics(dashboard);
            updateSystemInfo(diagnostics);
            updateRecentActivity(dashboard);

            document.getElementById('last-updated').textContent = 
                `Last updated: ${new Date().toLocaleTimeString()}`;
        }

        function updateSystemHealth(health) {
            const container = document.getElementById('system-health');
            if (health.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${health.error}</div>`;
                return;
            }

            const score = health.overall_health_score || 0;
            const scorePercent = Math.round(score * 100);
            let healthClass = 'health-poor';
            
            if (score >= 0.8) healthClass = 'health-excellent';
            else if (score >= 0.6) healthClass = 'health-good';

            container.innerHTML = `
                <div class="health-score ${healthClass}">
                    ${scorePercent}%
                </div>
                <div class="metric-item">
                    <span>System State:</span>
                    <span>${health.system_state || 'Unknown'}</span>
                </div>
                <div class="metric-item">
                    <span>Uptime:</span>
                    <span>${formatUptime(health.uptime || 0)}</span>
                </div>
                <div class="metric-item">
                    <span>Critical Issues:</span>
                    <span>${health.critical_issues?.length || 0}</span>
                </div>
                <div class="metric-item">
                    <span>Warnings:</span>
                    <span>${health.warnings?.length || 0}</span>
                </div>
            `;
        }

        function updateComponentStatus(diagnostics) {
            const container = document.getElementById('component-status');
            if (diagnostics.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${diagnostics.error}</div>`;
                return;
            }

            const components = diagnostics.components || {};
            let html = '';

            for (const [name, info] of Object.entries(components)) {
                const healthScore = info.health_score || 0;
                let statusClass = 'status-failed';
                
                if (healthScore >= 0.8) statusClass = 'status-healthy';
                else if (healthScore >= 0.5) statusClass = 'status-degraded';

                html += `
                    <div class="component-status">
                        <div class="status-indicator ${statusClass}"></div>
                        <div>
                            <strong>${name}</strong> (${info.type || 'Unknown'})
                            <br>
                            <small>Health: ${Math.round(healthScore * 100)}%</small>
                        </div>
                    </div>
                `;
            }

            container.innerHTML = html || '<p>No components found</p>';
        }

        function updateActiveAlerts(alertsData) {
            const container = document.getElementById('active-alerts');
            if (alertsData.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${alertsData.error}</div>`;
                return;
            }

            const alerts = alertsData.alerts || [];
            if (alerts.length === 0) {
                container.innerHTML = '<p style="color: #27ae60;">✅ No active alerts</p>';
                return;
            }

            let html = '';
            alerts.slice(0, 5).forEach(alert => {
                html += `
                    <div class="alert alert-${alert.severity}">
                        <strong>${alert.severity.toUpperCase()}</strong> - ${alert.component}
                        <br>
                        ${alert.message}
                        <br>
                        <small>${new Date(alert.timestamp * 1000).toLocaleString()}</small>
                    </div>
                `;
            });

            if (alerts.length > 5) {
                html += `<p><small>... and ${alerts.length - 5} more alerts</small></p>`;
            }

            container.innerHTML = html;
        }

        function updatePerformanceMetrics(dashboard) {
            const container = document.getElementById('performance-metrics');
            if (dashboard.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${dashboard.error}</div>`;
                return;
            }

            const overview = dashboard.system_overview || {};
            
            container.innerHTML = `
                <div class="metric-item">
                    <span>Total Components:</span>
                    <span>${overview.total_components || 0}</span>
                </div>
                <div class="metric-item">
                    <span>Healthy Components:</span>
                    <span>${overview.healthy_components || 0}</span>
                </div>
                <div class="metric-item">
                    <span>Degraded Components:</span>
                    <span>${overview.degraded_components || 0}</span>
                </div>
                <div class="metric-item">
                    <span>Failed Components:</span>
                    <span>${overview.failed_components || 0}</span>
                </div>
                <div class="metric-item">
                    <span>Total Metrics:</span>
                    <span>${overview.total_metrics || 0}</span>
                </div>
            `;
        }

        function updateSystemInfo(diagnostics) {
            const container = document.getElementById('system-info');
            if (diagnostics.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${diagnostics.error}</div>`;
                return;
            }

            container.innerHTML = `
                <div class="metric-item">
                    <span>System State:</span>
                    <span>${diagnostics.system_state || 'Unknown'}</span>
                </div>
                <div class="metric-item">
                    <span>Component Count:</span>
                    <span>${diagnostics.component_count || 0}</span>
                </div>
                <div class="metric-item">
                    <span>Uptime:</span>
                    <span>${formatUptime(diagnostics.uptime || 0)}</span>
                </div>
                <div class="metric-item">
                    <span>Overall Health:</span>
                    <span>${Math.round((diagnostics.health_status?.overall_score || 0) * 100)}%</span>
                </div>
            `;
        }

        function updateRecentActivity(dashboard) {
            const container = document.getElementById('recent-activity');
            
            // This would show recent system events, for now show placeholder
            container.innerHTML = `
                <div class="metric-item">
                    <span>Last Health Check:</span>
                    <span>${new Date().toLocaleTimeString()}</span>
                </div>
                <div class="metric-item">
                    <span>Monitoring Active:</span>
                    <span>✅ Yes</span>
                </div>
                <div class="metric-item">
                    <span>Dashboard Refreshes:</span>
                    <span>Auto: ${autoRefreshEnabled ? 'On' : 'Off'}</span>
                </div>
            `;
        }

        function formatUptime(seconds) {
            const hours = Math.floor(seconds / 3600);
            const minutes = Math.floor((seconds % 3600) / 60);
            const secs = Math.floor(seconds % 60);
            
            if (hours > 0) {
                return `${hours}h ${minutes}m ${secs}s`;
            } else if (minutes > 0) {
                return `${minutes}m ${secs}s`;
            } else {
                return `${secs}s`;
            }
        }

        function toggleAutoRefresh() {
            autoRefreshEnabled = !autoRefreshEnabled;
            
            if (autoRefreshEnabled) {
                refreshInterval = setInterval(refreshDashboard, 5000); // Refresh every 5 seconds
            } else {
                clearInterval(refreshInterval);
            }
            
            updateRecentActivity({});
        }

        // Initial load
        refreshDashboard();
    </script>
</body>
</html>
        """
    
    def log_message(self, format, *args):
        """Override to use our logger instead of stderr."""
        self.logger.info(f"{self.address_string()} - {format % args}")


class WebDashboard:
    """
    Web dashboard server for ObsidianOS monitoring.
    
    Provides a simple HTTP server with real-time dashboard interface
    for system monitoring, alerts, and diagnostics.
    """
    
    def __init__(self, host: str = 'localhost', port: int = 8080):
        """Initialize web dashboard server."""
        self.host = host
        self.port = port
        self.server: Optional[HTTPServer] = None
        self.server_thread: Optional[threading.Thread] = None
        self.logger = get_component_logger("web_dashboard")
        
        self.logger.info(f"Web dashboard initialized on {host}:{port}")
    
    def start(self) -> bool:
        """Start the web dashboard server."""
        try:
            self.server = HTTPServer((self.host, self.port), DashboardHandler)
            
            # Start server in separate thread
            self.server_thread = threading.Thread(
                target=self.server.serve_forever,
                daemon=True
            )
            self.server_thread.start()
            
            self.logger.info(f"Web dashboard started at http://{self.host}:{self.port}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start web dashboard: {e}")
            return False
    
    def stop(self) -> None:
        """Stop the web dashboard server."""
        try:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            
            if self.server_thread:
                self.server_thread.join(timeout=5.0)
            
            self.logger.info("Web dashboard stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping web dashboard: {e}")
    
    def get_dashboard_url(self) -> str:
        """Get the dashboard URL."""
        return f"http://{self.host}:{self.port}"


# Global web dashboard instance
_web_dashboard: Optional[WebDashboard] = None


def get_web_dashboard(host: str = 'localhost', port: int = 8080) -> WebDashboard:
    """Get the global web dashboard instance."""
    global _web_dashboard
    if _web_dashboard is None:
        _web_dashboard = WebDashboard(host, port)
    return _web_dashboard