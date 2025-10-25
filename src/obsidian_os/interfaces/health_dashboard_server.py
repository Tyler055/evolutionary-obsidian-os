"""
Enhanced HTTP server for the ObsidianOS Health Dashboard.

Provides comprehensive REST API endpoints and real-time web interface
for system health monitoring, alerting, and administration.
"""

import asyncio
import json
import time
from typing import Dict, Any, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import socketserver

from obsidian_os.interfaces.health_dashboard import HealthDashboard
from obsidian_os.utils.logging import get_component_logger


class HealthDashboardHandler(BaseHTTPRequestHandler):
    """Enhanced HTTP request handler for health dashboard."""
    
    def __init__(self, health_dashboard: HealthDashboard, *args, **kwargs):
        self.health_dashboard = health_dashboard
        self.logger = get_component_logger("health_dashboard_server")
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests."""
        try:
            parsed_url = urlparse(self.path)
            path = parsed_url.path
            query_params = parse_qs(parsed_url.query)
            
            # Route requests
            if path == '/':
                self._serve_dashboard_html()
            elif path == '/api/health':
                self._serve_health_status()
            elif path == '/api/dashboard':
                self._serve_dashboard_data()
            elif path == '/api/alerts':
                self._serve_alerts()
            elif path == '/api/alerts/history':
                self._serve_alert_history()
            elif path == '/api/metrics':
                component_id = query_params.get('component', [None])[0]
                self._serve_metrics(component_id)
            elif path == '/api/historical':
                hours = int(query_params.get('hours', ['24'])[0])
                self._serve_historical_analysis(hours)
            elif path == '/api/components':
                self._serve_component_status()
            elif path == '/api/trends':
                self._serve_trend_analysis()
            elif path == '/api/config':
                self._serve_dashboard_config()
            elif path.startswith('/static/'):
                self._serve_static_file(path)
            else:
                self._serve_404()
                
        except Exception as e:
            self.logger.error(f"GET request handling error: {e}")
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
            elif path == '/api/config/update':
                self._handle_update_config()
            else:
                self._serve_404()
                
        except Exception as e:
            self.logger.error(f"POST request handling error: {e}")
            self._serve_error(str(e))
    
    def _serve_dashboard_html(self):
        """Serve the enhanced dashboard HTML page."""
        html_content = self._generate_enhanced_dashboard_html()
        self._send_response(200, html_content, 'text/html')
    
    def _serve_health_status(self):
        """Serve current health status."""
        health_metrics = self.health_dashboard.get_health_metrics()
        response_data = {
            'overall_health_score': health_metrics.overall_health_score,
            'component_count': health_metrics.component_count,
            'healthy_components': health_metrics.healthy_components,
            'degraded_components': health_metrics.degraded_components,
            'failed_components': health_metrics.failed_components,
            'active_alerts': health_metrics.active_alerts,
            'critical_alerts': health_metrics.critical_alerts,
            'uptime_seconds': health_metrics.uptime_seconds,
            'timestamp': health_metrics.last_updated
        }
        self._send_json_response(response_data)
    
    def _serve_dashboard_data(self):
        """Serve comprehensive dashboard data."""
        dashboard_data = self.health_dashboard.get_dashboard_data()
        self._send_json_response(dashboard_data)
    
    def _serve_alerts(self):
        """Serve active alerts."""
        active_alerts = self.health_dashboard.system_monitor.get_active_alerts()
        alerts_data = [self.health_dashboard._alert_to_dict(alert) for alert in active_alerts]
        self._send_json_response({'alerts': alerts_data, 'count': len(alerts_data)})
    
    def _serve_alert_history(self):
        """Serve alert history."""
        history = list(self.health_dashboard.alert_history)
        self._send_json_response({'history': history, 'count': len(history)})
    
    def _serve_metrics(self, component_id: Optional[str]):
        """Serve latest metrics."""
        metrics = self.health_dashboard.system_monitor.get_latest_metrics(component_id)
        self._send_json_response({'metrics': metrics, 'component_id': component_id})
    
    def _serve_historical_analysis(self, hours: int):
        """Serve historical analysis."""
        analysis = self.health_dashboard.get_historical_analysis(hours)
        self._send_json_response(analysis)
    
    def _serve_component_status(self):
        """Serve detailed component status."""
        dashboard_data = self.health_dashboard.get_dashboard_data()
        components = dashboard_data.get('components', {})
        self._send_json_response({'components': components})
    
    def _serve_trend_analysis(self):
        """Serve trend analysis data."""
        trends = self.health_dashboard.trend_analysis
        self._send_json_response({'trends': trends})
    
    def _serve_dashboard_config(self):
        """Serve dashboard configuration."""
        config_data = {
            'theme': self.health_dashboard.config.theme.value,
            'refresh_interval': self.health_dashboard.config.refresh_interval,
            'alert_channels': [ch.value for ch in self.health_dashboard.config.alert_channels],
            'enable_sound_alerts': self.health_dashboard.config.enable_sound_alerts,
            'show_historical_trends': self.health_dashboard.config.show_historical_trends,
            'max_alerts_display': self.health_dashboard.config.max_alerts_display,
            'enable_auto_refresh': self.health_dashboard.config.enable_auto_refresh
        }
        self._send_json_response(config_data)
    
    def _handle_acknowledge_alert(self):
        """Handle alert acknowledgment."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            alert_id = data.get('alert_id')
            user_id = data.get('user_id', 'admin')
            
            if alert_id:
                success = asyncio.run(self.health_dashboard.acknowledge_alert(alert_id, user_id))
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
            user_id = data.get('user_id', 'admin')
            
            if alert_id:
                success = asyncio.run(self.health_dashboard.resolve_alert(alert_id, user_id))
                self._send_json_response({'success': success, 'alert_id': alert_id})
            else:
                self._send_json_response({'error': 'Missing alert_id'}, 400)
                
        except json.JSONDecodeError:
            self._send_json_response({'error': 'Invalid JSON'}, 400)
    
    def _handle_update_config(self):
        """Handle dashboard configuration update."""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            
            # Update configuration
            from obsidian_os.interfaces.health_dashboard import DashboardConfig, DashboardTheme, AlertChannel
            
            config = DashboardConfig(
                theme=DashboardTheme(data.get('theme', 'dark')),
                refresh_interval=float(data.get('refresh_interval', 5.0)),
                alert_channels=[AlertChannel(ch) for ch in data.get('alert_channels', [])],
                enable_sound_alerts=bool(data.get('enable_sound_alerts', True)),
                show_historical_trends=bool(data.get('show_historical_trends', True)),
                max_alerts_display=int(data.get('max_alerts_display', 20)),
                enable_auto_refresh=bool(data.get('enable_auto_refresh', True))
            )
            
            self.health_dashboard.update_config(config)
            self._send_json_response({'success': True, 'message': 'Configuration updated'})
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            self._send_json_response({'error': f'Invalid configuration: {e}'}, 400)
    
    def _serve_static_file(self, path: str):
        """Serve static files (CSS, JS, images)."""
        # For now, return 404 for static files
        # In a full implementation, you would serve actual static files
        self._serve_404()
    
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
        json_content = json.dumps(data, indent=2, default=str)
        self._send_response(status_code, json_content, 'application/json')
    
    def _serve_404(self):
        """Serve 404 Not Found response."""
        self._send_response(404, '{"error": "Not Found"}', 'application/json')
    
    def _serve_error(self, error_message: str):
        """Serve error response."""
        self._send_json_response({'error': error_message}, 500)
    
    def _generate_enhanced_dashboard_html(self) -> str:
        """Generate enhanced dashboard HTML with comprehensive features."""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ObsidianOS Health Dashboard</title>
    <style>
        :root {
            --primary-color: #3498db;
            --success-color: #27ae60;
            --warning-color: #f39c12;
            --danger-color: #e74c3c;
            --dark-bg: #1a1a1a;
            --card-bg: #2c2c2c;
            --text-color: #ffffff;
            --border-color: #444;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--dark-bg);
            color: var(--text-color);
            line-height: 1.6;
        }
        
        .header {
            background: linear-gradient(135deg, #2c3e50, #34495e);
            padding: 20px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.3);
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header .subtitle {
            font-size: 1.2em;
            opacity: 0.8;
        }
        
        .controls {
            display: flex;
            justify-content: center;
            gap: 15px;
            margin-top: 20px;
            flex-wrap: wrap;
        }
        
        .btn {
            background-color: var(--primary-color);
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s ease;
        }
        
        .btn:hover {
            background-color: #2980b9;
            transform: translateY(-2px);
        }
        
        .btn.success { background-color: var(--success-color); }
        .btn.warning { background-color: var(--warning-color); }
        .btn.danger { background-color: var(--danger-color); }
        
        .dashboard-container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .dashboard-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .widget {
            background-color: var(--card-bg);
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.3);
            border: 1px solid var(--border-color);
            transition: transform 0.3s ease;
        }
        
        .widget:hover {
            transform: translateY(-5px);
        }
        
        .widget h3 {
            color: var(--primary-color);
            border-bottom: 2px solid var(--primary-color);
            padding-bottom: 10px;
            margin-bottom: 15px;
            font-size: 1.3em;
        }
        
        .health-score {
            font-size: 3em;
            font-weight: bold;
            text-align: center;
            padding: 30px;
            border-radius: 15px;
            margin: 15px 0;
            position: relative;
            overflow: hidden;
        }
        
        .health-score::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(45deg, transparent 30%, rgba(255,255,255,0.1) 50%, transparent 70%);
            animation: shimmer 3s infinite;
        }
        
        @keyframes shimmer {
            0% { transform: translateX(-100%); }
            100% { transform: translateX(100%); }
        }
        
        .health-excellent { 
            background: linear-gradient(135deg, #27ae60, #2ecc71);
            color: white;
        }
        .health-good { 
            background: linear-gradient(135deg, #f39c12, #e67e22);
            color: white;
        }
        .health-poor { 
            background: linear-gradient(135deg, #e74c3c, #c0392b);
            color: white;
        }
        
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin: 15px 0;
        }
        
        .metric-item {
            background: rgba(255,255,255,0.05);
            padding: 15px;
            border-radius: 8px;
            text-align: center;
            border: 1px solid var(--border-color);
        }
        
        .metric-value {
            font-size: 2em;
            font-weight: bold;
            color: var(--primary-color);
        }
        
        .metric-label {
            font-size: 0.9em;
            opacity: 0.8;
            margin-top: 5px;
        }
        
        .alert {
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            border-left: 4px solid;
            position: relative;
            animation: slideIn 0.5s ease;
        }
        
        @keyframes slideIn {
            from { transform: translateX(-100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        
        .alert-critical { 
            border-color: var(--danger-color); 
            background: rgba(231, 76, 60, 0.1);
        }
        .alert-error { 
            border-color: #e67e22; 
            background: rgba(230, 126, 34, 0.1);
        }
        .alert-warning { 
            border-color: var(--warning-color); 
            background: rgba(243, 156, 18, 0.1);
        }
        .alert-info { 
            border-color: var(--primary-color); 
            background: rgba(52, 152, 219, 0.1);
        }
        
        .alert-actions {
            margin-top: 10px;
            display: flex;
            gap: 10px;
        }
        
        .alert-actions .btn {
            padding: 5px 15px;
            font-size: 12px;
        }
        
        .component-status {
            display: flex;
            align-items: center;
            padding: 10px;
            margin: 5px 0;
            background: rgba(255,255,255,0.05);
            border-radius: 5px;
            border: 1px solid var(--border-color);
        }
        
        .status-indicator {
            width: 15px;
            height: 15px;
            border-radius: 50%;
            margin-right: 15px;
            position: relative;
        }
        
        .status-indicator::after {
            content: '';
            position: absolute;
            width: 100%;
            height: 100%;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.3); opacity: 0.7; }
            100% { transform: scale(1); opacity: 1; }
        }
        
        .status-healthy { background-color: var(--success-color); }
        .status-degraded { background-color: var(--warning-color); }
        .status-failed { background-color: var(--danger-color); }
        
        .status-healthy::after { background-color: var(--success-color); }
        .status-degraded::after { background-color: var(--warning-color); }
        .status-failed::after { background-color: var(--danger-color); }
        
        .chart-container {
            height: 300px;
            margin: 20px 0;
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            padding: 15px;
            border: 1px solid var(--border-color);
        }
        
        .timestamp {
            text-align: center;
            color: #888;
            font-size: 0.9em;
            margin-top: 30px;
            padding: 15px;
            background: rgba(255,255,255,0.05);
            border-radius: 5px;
        }
        
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid rgba(255,255,255,0.3);
            border-radius: 50%;
            border-top-color: var(--primary-color);
            animation: spin 1s ease-in-out infinite;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        .integration-links {
            display: flex;
            gap: 15px;
            justify-content: center;
            margin-top: 20px;
        }
        
        .integration-link {
            display: inline-block;
            padding: 10px 20px;
            background: rgba(255,255,255,0.1);
            border-radius: 5px;
            text-decoration: none;
            color: var(--text-color);
            border: 1px solid var(--border-color);
            transition: all 0.3s ease;
        }
        
        .integration-link:hover {
            background: rgba(255,255,255,0.2);
            transform: translateY(-2px);
        }
        
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.8);
        }
        
        .modal-content {
            background-color: var(--card-bg);
            margin: 5% auto;
            padding: 30px;
            border-radius: 10px;
            width: 80%;
            max-width: 600px;
            border: 1px solid var(--border-color);
        }
        
        .close {
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }
        
        .close:hover {
            color: var(--text-color);
        }
        
        @media (max-width: 768px) {
            .dashboard-grid {
                grid-template-columns: 1fr;
            }
            
            .controls {
                flex-direction: column;
                align-items: center;
            }
            
            .health-score {
                font-size: 2em;
                padding: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔮 ObsidianOS Health Dashboard</h1>
        <p class="subtitle">Real-time System Monitoring & Health Management</p>
        <div class="controls">
            <button class="btn" onclick="refreshDashboard()">🔄 Refresh</button>
            <button class="btn" onclick="toggleAutoRefresh()" id="autoRefreshBtn">⏱️ Auto Refresh: OFF</button>
            <button class="btn success" onclick="exportData()">📊 Export Data</button>
            <button class="btn warning" onclick="showSettings()">⚙️ Settings</button>
        </div>
    </div>

    <div class="dashboard-container">
        <div class="dashboard-grid">
            <div class="widget">
                <h3>🏥 System Health Overview</h3>
                <div id="system-health">
                    <div class="loading"></div> Loading...
                </div>
            </div>

            <div class="widget">
                <h3>🔧 Component Status</h3>
                <div id="component-status">
                    <div class="loading"></div> Loading...
                </div>
            </div>

            <div class="widget">
                <h3>🚨 Active Alerts</h3>
                <div id="active-alerts">
                    <div class="loading"></div> Loading...
                </div>
            </div>

            <div class="widget">
                <h3>📈 Performance Metrics</h3>
                <div id="performance-metrics">
                    <div class="loading"></div> Loading...
                </div>
            </div>

            <div class="widget">
                <h3>📊 Historical Trends</h3>
                <div id="historical-trends">
                    <div class="loading"></div> Loading...
                </div>
            </div>

            <div class="widget">
                <h3>🔗 System Integrations</h3>
                <div id="integrations">
                    <div class="loading"></div> Loading...
                </div>
            </div>
        </div>
    </div>

    <div class="timestamp" id="last-updated">
        Last updated: Never
    </div>

    <!-- Settings Modal -->
    <div id="settingsModal" class="modal">
        <div class="modal-content">
            <span class="close" onclick="closeSettings()">&times;</span>
            <h2>Dashboard Settings</h2>
            <div id="settings-form">
                <!-- Settings form will be populated by JavaScript -->
            </div>
        </div>
    </div>

    <script>
        let autoRefreshEnabled = false;
        let refreshInterval;
        let dashboardConfig = {};

        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            refreshDashboard();
            loadDashboardConfig();
        });

        async function fetchData(endpoint) {
            try {
                const response = await fetch(endpoint);
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                return await response.json();
            } catch (error) {
                console.error('Fetch error:', error);
                return { error: error.message };
            }
        }

        async function postData(endpoint, data) {
            try {
                const response = await fetch(endpoint, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data)
                });
                return await response.json();
            } catch (error) {
                console.error('Post error:', error);
                return { error: error.message };
            }
        }

        async function refreshDashboard() {
            document.getElementById('last-updated').innerHTML = 
                'Last updated: <span class="loading"></span> Refreshing...';

            try {
                // Fetch all dashboard data in parallel
                const [health, dashboard, alerts, components, trends] = await Promise.all([
                    fetchData('/api/health'),
                    fetchData('/api/dashboard'),
                    fetchData('/api/alerts'),
                    fetchData('/api/components'),
                    fetchData('/api/trends')
                ]);

                updateSystemHealth(health);
                updateComponentStatus(components);
                updateActiveAlerts(alerts);
                updatePerformanceMetrics(dashboard);
                updateHistoricalTrends(trends);
                updateIntegrations(dashboard);

                document.getElementById('last-updated').textContent = 
                    `Last updated: ${new Date().toLocaleTimeString()}`;

            } catch (error) {
                console.error('Dashboard refresh error:', error);
                document.getElementById('last-updated').textContent = 
                    `Last updated: Error - ${error.message}`;
            }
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
                <div class="metric-grid">
                    <div class="metric-item">
                        <div class="metric-value">${health.component_count || 0}</div>
                        <div class="metric-label">Total Components</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${health.healthy_components || 0}</div>
                        <div class="metric-label">Healthy</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${health.degraded_components || 0}</div>
                        <div class="metric-label">Degraded</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${health.failed_components || 0}</div>
                        <div class="metric-label">Failed</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${health.active_alerts || 0}</div>
                        <div class="metric-label">Active Alerts</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${formatUptime(health.uptime_seconds || 0)}</div>
                        <div class="metric-label">Uptime</div>
                    </div>
                </div>
            `;
        }

        function updateComponentStatus(componentsData) {
            const container = document.getElementById('component-status');
            if (componentsData.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${componentsData.error}</div>`;
                return;
            }

            const components = componentsData.components || {};
            let html = '';

            for (const [name, info] of Object.entries(components)) {
                const healthScore = info.health_score || 0;
                let statusClass = 'status-failed';
                let statusText = 'Failed';
                
                if (healthScore >= 0.8) {
                    statusClass = 'status-healthy';
                    statusText = 'Healthy';
                } else if (healthScore >= 0.5) {
                    statusClass = 'status-degraded';
                    statusText = 'Degraded';
                }

                html += `
                    <div class="component-status">
                        <div class="status-indicator ${statusClass}"></div>
                        <div style="flex: 1;">
                            <strong>${name}</strong> - ${statusText}
                            <br>
                            <small>Health: ${Math.round(healthScore * 100)}% | Status: ${info.status}</small>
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
                container.innerHTML = '<p style="color: var(--success-color); text-align: center; padding: 20px;">✅ No active alerts</p>';
                return;
            }

            let html = '';
            alerts.slice(0, 10).forEach(alert => {
                const timeAgo = formatTimeAgo(alert.timestamp);
                html += `
                    <div class="alert alert-${alert.severity}">
                        <div style="display: flex; justify-content: space-between; align-items: start;">
                            <div style="flex: 1;">
                                <strong>${alert.severity.toUpperCase()}</strong> - ${alert.component}
                                <br>
                                ${alert.message}
                                <br>
                                <small>${timeAgo} | Metric: ${alert.metric}</small>
                            </div>
                            <div class="alert-actions">
                                ${!alert.acknowledged ? `<button class="btn" onclick="acknowledgeAlert('${alert.id}')">✓ Ack</button>` : ''}
                                ${!alert.resolved ? `<button class="btn success" onclick="resolveAlert('${alert.id}')">✓ Resolve</button>` : ''}
                            </div>
                        </div>
                    </div>
                `;
            });

            if (alerts.length > 10) {
                html += `<p style="text-align: center; margin-top: 15px;"><small>... and ${alerts.length - 10} more alerts</small></p>`;
            }

            container.innerHTML = html;
        }

        function updatePerformanceMetrics(dashboard) {
            const container = document.getElementById('performance-metrics');
            if (dashboard.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${dashboard.error}</div>`;
                return;
            }

            const metrics = dashboard.metrics?.latest || {};
            const healthMetrics = dashboard.health_metrics || {};
            
            container.innerHTML = `
                <div class="metric-grid">
                    <div class="metric-item">
                        <div class="metric-value">${healthMetrics.active_alerts || 0}</div>
                        <div class="metric-label">Active Alerts</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${healthMetrics.critical_alerts || 0}</div>
                        <div class="metric-label">Critical Alerts</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${Object.keys(metrics).length}</div>
                        <div class="metric-label">Metrics Collected</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-value">${formatUptime(healthMetrics.uptime_seconds || 0)}</div>
                        <div class="metric-label">System Uptime</div>
                    </div>
                </div>
            `;
        }

        function updateHistoricalTrends(trendsData) {
            const container = document.getElementById('historical-trends');
            if (trendsData.error) {
                container.innerHTML = `<div class="alert alert-error">Error: ${trendsData.error}</div>`;
                return;
            }

            const trends = trendsData.trends || {};
            
            let html = '<div class="metric-grid">';
            
            if (trends.health_score_1h) {
                const trend = trends.health_score_1h;
                const arrow = trend.direction === 'improving' ? '📈' : 
                             trend.direction === 'degrading' ? '📉' : '➡️';
                html += `
                    <div class="metric-item">
                        <div class="metric-value">${arrow}</div>
                        <div class="metric-label">Health Trend (1h)</div>
                    </div>
                `;
            }
            
            if (trends.alerts_1h) {
                const trend = trends.alerts_1h;
                const arrow = trend.direction === 'increasing' ? '📈' : 
                             trend.direction === 'decreasing' ? '📉' : '➡️';
                html += `
                    <div class="metric-item">
                        <div class="metric-value">${arrow}</div>
                        <div class="metric-label">Alert Trend (1h)</div>
                    </div>
                `;
            }
            
            html += '</div>';
            
            if (Object.keys(trends).length === 0) {
                html = '<p style="text-align: center; padding: 20px;">📊 Collecting trend data...</p>';
            }
            
            container.innerHTML = html;
        }

        function updateIntegrations(dashboard) {
            const container = document.getElementById('integrations');
            const integrations = dashboard.integrations || {};
            
            let html = '<div style="text-align: center;">';
            
            if (integrations.prometheus_available) {
                html += `<a href="${integrations.prometheus_url}" target="_blank" class="integration-link">📊 Prometheus Metrics</a>`;
            }
            
            if (integrations.grafana_available) {
                html += `<a href="${integrations.grafana_url}" target="_blank" class="integration-link">📈 Grafana Dashboards</a>`;
            }
            
            if (!integrations.prometheus_available && !integrations.grafana_available) {
                html += '<p>No external integrations available</p>';
            }
            
            html += '</div>';
            container.innerHTML = html;
        }

        async function acknowledgeAlert(alertId) {
            const result = await postData('/api/alerts/acknowledge', { alert_id: alertId });
            if (result.success) {
                refreshDashboard();
            } else {
                alert('Failed to acknowledge alert: ' + (result.error || 'Unknown error'));
            }
        }

        async function resolveAlert(alertId) {
            const result = await postData('/api/alerts/resolve', { alert_id: alertId });
            if (result.success) {
                refreshDashboard();
            } else {
                alert('Failed to resolve alert: ' + (result.error || 'Unknown error'));
            }
        }

        function toggleAutoRefresh() {
            autoRefreshEnabled = !autoRefreshEnabled;
            const btn = document.getElementById('autoRefreshBtn');
            
            if (autoRefreshEnabled) {
                refreshInterval = setInterval(refreshDashboard, 5000);
                btn.textContent = '⏱️ Auto Refresh: ON';
                btn.classList.add('success');
            } else {
                clearInterval(refreshInterval);
                btn.textContent = '⏱️ Auto Refresh: OFF';
                btn.classList.remove('success');
            }
        }

        async function loadDashboardConfig() {
            const config = await fetchData('/api/config');
            if (!config.error) {
                dashboardConfig = config;
            }
        }

        function showSettings() {
            document.getElementById('settingsModal').style.display = 'block';
            // Populate settings form
            const form = document.getElementById('settings-form');
            form.innerHTML = `
                <div style="margin-bottom: 15px;">
                    <label>Theme:</label>
                    <select id="theme" style="width: 100%; padding: 8px; margin-top: 5px;">
                        <option value="dark" ${dashboardConfig.theme === 'dark' ? 'selected' : ''}>Dark</option>
                        <option value="light" ${dashboardConfig.theme === 'light' ? 'selected' : ''}>Light</option>
                        <option value="auto" ${dashboardConfig.theme === 'auto' ? 'selected' : ''}>Auto</option>
                    </select>
                </div>
                <div style="margin-bottom: 15px;">
                    <label>Refresh Interval (seconds):</label>
                    <input type="number" id="refreshInterval" value="${dashboardConfig.refresh_interval || 5}" 
                           style="width: 100%; padding: 8px; margin-top: 5px;" min="1" max="60">
                </div>
                <div style="margin-bottom: 15px;">
                    <label>
                        <input type="checkbox" id="soundAlerts" ${dashboardConfig.enable_sound_alerts ? 'checked' : ''}>
                        Enable Sound Alerts
                    </label>
                </div>
                <div style="margin-bottom: 15px;">
                    <label>
                        <input type="checkbox" id="historicalTrends" ${dashboardConfig.show_historical_trends ? 'checked' : ''}>
                        Show Historical Trends
                    </label>
                </div>
                <div style="text-align: center; margin-top: 20px;">
                    <button class="btn success" onclick="saveSettings()">Save Settings</button>
                    <button class="btn" onclick="closeSettings()">Cancel</button>
                </div>
            `;
        }

        function closeSettings() {
            document.getElementById('settingsModal').style.display = 'none';
        }

        async function saveSettings() {
            const newConfig = {
                theme: document.getElementById('theme').value,
                refresh_interval: parseFloat(document.getElementById('refreshInterval').value),
                enable_sound_alerts: document.getElementById('soundAlerts').checked,
                show_historical_trends: document.getElementById('historicalTrends').checked,
                alert_channels: dashboardConfig.alert_channels || [],
                max_alerts_display: dashboardConfig.max_alerts_display || 20,
                enable_auto_refresh: dashboardConfig.enable_auto_refresh !== false
            };

            const result = await postData('/api/config/update', newConfig);
            if (result.success) {
                dashboardConfig = newConfig;
                closeSettings();
                refreshDashboard();
            } else {
                alert('Failed to save settings: ' + (result.error || 'Unknown error'));
            }
        }

        function exportData() {
            // Export dashboard data as JSON
            fetchData('/api/dashboard').then(data => {
                const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `obsidian-dashboard-${new Date().toISOString().split('T')[0]}.json`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            });
        }

        function formatUptime(seconds) {
            const days = Math.floor(seconds / 86400);
            const hours = Math.floor((seconds % 86400) / 3600);
            const minutes = Math.floor((seconds % 3600) / 60);
            
            if (days > 0) {
                return `${days}d ${hours}h ${minutes}m`;
            } else if (hours > 0) {
                return `${hours}h ${minutes}m`;
            } else {
                return `${minutes}m`;
            }
        }

        function formatTimeAgo(timestamp) {
            const now = Date.now() / 1000;
            const diff = now - timestamp;
            
            if (diff < 60) return 'Just now';
            if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
            if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
            return `${Math.floor(diff / 86400)}d ago`;
        }

        // Close modal when clicking outside
        window.onclick = function(event) {
            const modal = document.getElementById('settingsModal');
            if (event.target === modal) {
                closeSettings();
            }
        }
    </script>
</body>
</html>
        """
    
    def log_message(self, format, *args):
        """Override to use our logger instead of stderr."""
        self.logger.info(f"{self.address_string()} - {format % args}")


class HealthDashboardServer:
    """
    Enhanced HTTP server for the health dashboard.
    
    Provides comprehensive REST API and web interface for system health monitoring.
    """
    
    def __init__(self, health_dashboard: HealthDashboard, host: str = 'localhost', port: int = 8081):
        """Initialize health dashboard server."""
        self.health_dashboard = health_dashboard
        self.host = host
        self.port = port
        self.server: Optional[HTTPServer] = None
        self.server_thread: Optional[threading.Thread] = None
        self.logger = get_component_logger("health_dashboard_server")
        
        self.logger.info(f"Health dashboard server initialized on {host}:{port}")
    
    def start(self) -> bool:
        """Start the health dashboard server."""
        try:
            # Create handler with health dashboard reference
            handler = lambda *args, **kwargs: HealthDashboardHandler(self.health_dashboard, *args, **kwargs)
            
            self.server = HTTPServer((self.host, self.port), handler)
            
            # Start server in separate thread
            self.server_thread = threading.Thread(
                target=self.server.serve_forever,
                daemon=True
            )
            self.server_thread.start()
            
            self.logger.info(f"Health dashboard server started at http://{self.host}:{self.port}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start health dashboard server: {e}")
            return False
    
    def stop(self) -> None:
        """Stop the health dashboard server."""
        try:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            
            if self.server_thread:
                self.server_thread.join(timeout=5.0)
            
            self.logger.info("Health dashboard server stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping health dashboard server: {e}")
    
    def get_server_url(self) -> str:
        """Get the server URL."""
        return f"http://{self.host}:{self.port}"