#!/usr/bin/env python3
"""
Sistema de Monitoramento Completo - TaxAI
Data: 29/09/2025
Funcionalidades:
- Monitoramento de saúde da aplicação
- Alertas por email e Slack
- Métricas de performance
- Logs estruturados
- Dashboard em tempo real
"""

import os
import json
import time
import psutil
import requests
import smtplib
import logging
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from typing import Dict, List, Optional
import sqlite3
from dataclasses import dataclass
from flask import Flask, jsonify, render_template_string
import threading

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/taxai/monitoring.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class HealthMetric:
    """Classe para métricas de saúde"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    response_time: float
    status_code: int
    active_connections: int

@dataclass
class Alert:
    """Classe para alertas"""
    id: str
    type: str
    severity: str
    message: str
    timestamp: datetime
    resolved: bool = False

class DatabaseManager:
    """Gerenciador de banco de dados para métricas"""
    
    def __init__(self, db_path: str = "/var/log/taxai/monitoring.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa o banco de dados"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS health_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    cpu_percent REAL,
                    memory_percent REAL,
                    disk_percent REAL,
                    response_time REAL,
                    status_code INTEGER,
                    active_connections INTEGER
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    resolved BOOLEAN DEFAULT FALSE
                )
            """)
    
    def save_metric(self, metric: HealthMetric):
        """Salva métrica no banco"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO health_metrics 
                (timestamp, cpu_percent, memory_percent, disk_percent, 
                 response_time, status_code, active_connections)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                metric.timestamp.isoformat(),
                metric.cpu_percent,
                metric.memory_percent,
                metric.disk_percent,
                metric.response_time,
                metric.status_code,
                metric.active_connections
            ))
    
    def save_alert(self, alert: Alert):
        """Salva alerta no banco"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO alerts 
                (id, type, severity, message, timestamp, resolved)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                alert.id,
                alert.type,
                alert.severity,
                alert.message,
                alert.timestamp.isoformat(),
                alert.resolved
            ))
    
    def get_recent_metrics(self, hours: int = 24) -> List[Dict]:
        """Obtém métricas recentes"""
        since = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM health_metrics 
                WHERE timestamp > ? 
                ORDER BY timestamp DESC
            """, (since.isoformat(),))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_active_alerts(self) -> List[Dict]:
        """Obtém alertas ativos"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM alerts 
                WHERE resolved = FALSE 
                ORDER BY timestamp DESC
            """)
            
            return [dict(row) for row in cursor.fetchall()]

class HealthChecker:
    """Verificador de saúde da aplicação"""
    
    def __init__(self, app_url: str = "http://localhost:5000"):
        self.app_url = app_url
        self.db = DatabaseManager()
    
    def check_system_resources(self) -> Dict:
        """Verifica recursos do sistema"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
            'load_average': os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0
        }
    
    def check_application_health(self) -> Dict:
        """Verifica saúde da aplicação"""
        try:
            start_time = time.time()
            response = requests.get(f"{self.app_url}/health", timeout=10)
            response_time = (time.time() - start_time) * 1000  # ms
            
            return {
                'status_code': response.status_code,
                'response_time': response_time,
                'is_healthy': response.status_code == 200,
                'response_data': response.json() if response.status_code == 200 else None
            }
        except Exception as e:
            logger.error(f"Erro ao verificar saúde da aplicação: {e}")
            return {
                'status_code': 0,
                'response_time': 0,
                'is_healthy': False,
                'error': str(e)
            }
    
    def get_active_connections(self) -> int:
        """Conta conexões ativas"""
        try:
            connections = psutil.net_connections(kind='inet')
            return len([c for c in connections if c.status == 'ESTABLISHED'])
        except:
            return 0
    
    def perform_health_check(self) -> HealthMetric:
        """Executa verificação completa de saúde"""
        system_resources = self.check_system_resources()
        app_health = self.check_application_health()
        active_connections = self.get_active_connections()
        
        metric = HealthMetric(
            timestamp=datetime.now(),
            cpu_percent=system_resources['cpu_percent'],
            memory_percent=system_resources['memory_percent'],
            disk_percent=system_resources['disk_percent'],
            response_time=app_health['response_time'],
            status_code=app_health['status_code'],
            active_connections=active_connections
        )
        
        self.db.save_metric(metric)
        return metric

class AlertManager:
    """Gerenciador de alertas"""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.thresholds = {
            'cpu_critical': 90,
            'cpu_warning': 75,
            'memory_critical': 90,
            'memory_warning': 75,
            'disk_critical': 90,
            'disk_warning': 80,
            'response_time_critical': 5000,  # ms
            'response_time_warning': 2000,   # ms
        }
    
    def check_thresholds(self, metric: HealthMetric) -> List[Alert]:
        """Verifica se métricas excedem limites"""
        alerts = []
        timestamp = datetime.now()
        
        # CPU
        if metric.cpu_percent >= self.thresholds['cpu_critical']:
            alerts.append(Alert(
                id=f"cpu_critical_{int(timestamp.timestamp())}",
                type="cpu",
                severity="critical",
                message=f"CPU usage crítico: {metric.cpu_percent:.1f}%",
                timestamp=timestamp
            ))
        elif metric.cpu_percent >= self.thresholds['cpu_warning']:
            alerts.append(Alert(
                id=f"cpu_warning_{int(timestamp.timestamp())}",
                type="cpu",
                severity="warning",
                message=f"CPU usage alto: {metric.cpu_percent:.1f}%",
                timestamp=timestamp
            ))
        
        # Memória
        if metric.memory_percent >= self.thresholds['memory_critical']:
            alerts.append(Alert(
                id=f"memory_critical_{int(timestamp.timestamp())}",
                type="memory",
                severity="critical",
                message=f"Uso de memória crítico: {metric.memory_percent:.1f}%",
                timestamp=timestamp
            ))
        elif metric.memory_percent >= self.thresholds['memory_warning']:
            alerts.append(Alert(
                id=f"memory_warning_{int(timestamp.timestamp())}",
                type="memory",
                severity="warning",
                message=f"Uso de memória alto: {metric.memory_percent:.1f}%",
                timestamp=timestamp
            ))
        
        # Disco
        if metric.disk_percent >= self.thresholds['disk_critical']:
            alerts.append(Alert(
                id=f"disk_critical_{int(timestamp.timestamp())}",
                type="disk",
                severity="critical",
                message=f"Uso de disco crítico: {metric.disk_percent:.1f}%",
                timestamp=timestamp
            ))
        elif metric.disk_percent >= self.thresholds['disk_warning']:
            alerts.append(Alert(
                id=f"disk_warning_{int(timestamp.timestamp())}",
                type="disk",
                severity="warning",
                message=f"Uso de disco alto: {metric.disk_percent:.1f}%",
                timestamp=timestamp
            ))
        
        # Tempo de resposta
        if metric.response_time >= self.thresholds['response_time_critical']:
            alerts.append(Alert(
                id=f"response_critical_{int(timestamp.timestamp())}",
                type="response_time",
                severity="critical",
                message=f"Tempo de resposta crítico: {metric.response_time:.0f}ms",
                timestamp=timestamp
            ))
        elif metric.response_time >= self.thresholds['response_time_warning']:
            alerts.append(Alert(
                id=f"response_warning_{int(timestamp.timestamp())}",
                type="response_time",
                severity="warning",
                message=f"Tempo de resposta alto: {metric.response_time:.0f}ms",
                timestamp=timestamp
            ))
        
        # Aplicação offline
        if metric.status_code != 200:
            alerts.append(Alert(
                id=f"app_down_{int(timestamp.timestamp())}",
                type="application",
                severity="critical",
                message=f"Aplicação offline - Status: {metric.status_code}",
                timestamp=timestamp
            ))
        
        return alerts
    
    def send_alert(self, alert: Alert):
        """Envia alerta por email/Slack"""
        try:
            # Salvar no banco
            self.db.save_alert(alert)
            
            # Log do alerta
            logger.warning(f"ALERTA {alert.severity.upper()}: {alert.message}")
            
            # Enviar por email (se configurado)
            self.send_email_alert(alert)
            
            # Enviar para Slack (se configurado)
            self.send_slack_alert(alert)
            
        except Exception as e:
            logger.error(f"Erro ao enviar alerta: {e}")
    
    def send_email_alert(self, alert: Alert):
        """Envia alerta por email"""
        email_config = {
            'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
            'smtp_port': int(os.getenv('SMTP_PORT', '587')),
            'email_user': os.getenv('EMAIL_USER'),
            'email_password': os.getenv('EMAIL_PASSWORD'),
            'alert_recipients': os.getenv('ALERT_RECIPIENTS', '').split(',')
        }
        
        if not email_config['email_user'] or not email_config['alert_recipients'][0]:
            return
        
        try:
            msg = MimeMultipart()
            msg['From'] = email_config['email_user']
            msg['To'] = ', '.join(email_config['alert_recipients'])
            msg['Subject'] = f"TaxAI Alert - {alert.severity.upper()}: {alert.type}"
            
            body = f"""
            ALERTA TAXAI - {alert.severity.upper()}
            
            Tipo: {alert.type}
            Severidade: {alert.severity}
            Mensagem: {alert.message}
            Timestamp: {alert.timestamp}
            
            Dashboard: http://localhost:8080/dashboard
            """
            
            msg.attach(MimeText(body, 'plain'))
            
            server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
            server.starttls()
            server.login(email_config['email_user'], email_config['email_password'])
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Alerta enviado por email: {alert.id}")
            
        except Exception as e:
            logger.error(f"Erro ao enviar email: {e}")
    
    def send_slack_alert(self, alert: Alert):
        """Envia alerta para Slack"""
        webhook_url = os.getenv('SLACK_WEBHOOK_URL')
        if not webhook_url:
            return
        
        try:
            color = "danger" if alert.severity == "critical" else "warning"
            
            payload = {
                "attachments": [{
                    "color": color,
                    "title": f"TaxAI Alert - {alert.severity.upper()}",
                    "fields": [
                        {"title": "Tipo", "value": alert.type, "short": True},
                        {"title": "Severidade", "value": alert.severity, "short": True},
                        {"title": "Mensagem", "value": alert.message, "short": False},
                        {"title": "Timestamp", "value": alert.timestamp.strftime("%Y-%m-%d %H:%M:%S"), "short": True}
                    ]
                }]
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            if response.status_code == 200:
                logger.info(f"Alerta enviado para Slack: {alert.id}")
            else:
                logger.error(f"Erro ao enviar para Slack: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Erro ao enviar para Slack: {e}")

class MonitoringDashboard:
    """Dashboard web para monitoramento"""
    
    def __init__(self, port: int = 8080):
        self.port = port
        self.app = Flask(__name__)
        self.db = DatabaseManager()
        self.setup_routes()
    
    def setup_routes(self):
        """Configura rotas do dashboard"""
        
        @self.app.route('/')
        def index():
            return """
            <h1>TaxAI Monitoring Dashboard</h1>
            <ul>
                <li><a href="/dashboard">Dashboard Principal</a></li>
                <li><a href="/metrics">Métricas (JSON)</a></li>
                <li><a href="/alerts">Alertas Ativos</a></li>
                <li><a href="/health">Health Check</a></li>
            </ul>
            """
        
        @self.app.route('/dashboard')
        def dashboard():
            return render_template_string(self.get_dashboard_template())
        
        @self.app.route('/metrics')
        def metrics():
            recent_metrics = self.db.get_recent_metrics(24)
            return jsonify(recent_metrics)
        
        @self.app.route('/alerts')
        def alerts():
            active_alerts = self.db.get_active_alerts()
            return jsonify(active_alerts)
        
        @self.app.route('/health')
        def health():
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'service': 'taxai-monitoring'
            })
    
    def get_dashboard_template(self):
        """Template HTML do dashboard"""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>TaxAI Monitoring Dashboard</title>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .metric-card { 
                    border: 1px solid #ddd; 
                    padding: 15px; 
                    margin: 10px; 
                    border-radius: 5px; 
                    display: inline-block; 
                    width: 200px; 
                }
                .critical { border-color: #ff4444; background-color: #ffe6e6; }
                .warning { border-color: #ffaa00; background-color: #fff3e0; }
                .healthy { border-color: #44ff44; background-color: #e6ffe6; }
                .chart-container { width: 800px; height: 400px; margin: 20px 0; }
            </style>
        </head>
        <body>
            <h1>🤖 TaxAI - Dashboard de Monitoramento</h1>
            
            <div id="status-cards"></div>
            
            <div class="chart-container">
                <canvas id="metricsChart"></canvas>
            </div>
            
            <div id="alerts-section">
                <h2>🚨 Alertas Ativos</h2>
                <div id="alerts-list"></div>
            </div>
            
            <script>
                // Atualizar dashboard a cada 30 segundos
                setInterval(updateDashboard, 30000);
                updateDashboard();
                
                function updateDashboard() {
                    fetch('/metrics')
                        .then(response => response.json())
                        .then(data => {
                            updateStatusCards(data);
                            updateChart(data);
                        });
                    
                    fetch('/alerts')
                        .then(response => response.json())
                        .then(data => updateAlerts(data));
                }
                
                function updateStatusCards(metrics) {
                    if (metrics.length === 0) return;
                    
                    const latest = metrics[0];
                    const cardsHtml = `
                        <div class="metric-card ${getStatusClass(latest.cpu_percent, 75, 90)}">
                            <h3>CPU</h3>
                            <p>${latest.cpu_percent}%</p>
                        </div>
                        <div class="metric-card ${getStatusClass(latest.memory_percent, 75, 90)}">
                            <h3>Memória</h3>
                            <p>${latest.memory_percent}%</p>
                        </div>
                        <div class="metric-card ${getStatusClass(latest.disk_percent, 80, 90)}">
                            <h3>Disco</h3>
                            <p>${latest.disk_percent}%</p>
                        </div>
                        <div class="metric-card ${latest.response_time > 2000 ? 'warning' : 'healthy'}">
                            <h3>Resposta</h3>
                            <p>${latest.response_time}ms</p>
                        </div>
                    `;
                    document.getElementById('status-cards').innerHTML = cardsHtml;
                }
                
                function getStatusClass(value, warning, critical) {
                    if (value >= critical) return 'critical';
                    if (value >= warning) return 'warning';
                    return 'healthy';
                }
                
                function updateChart(metrics) {
                    const ctx = document.getElementById('metricsChart').getContext('2d');
                    
                    const labels = metrics.slice(-20).reverse().map(m => 
                        new Date(m.timestamp).toLocaleTimeString()
                    );
                    
                    new Chart(ctx, {
                        type: 'line',
                        data: {
                            labels: labels,
                            datasets: [{
                                label: 'CPU %',
                                data: metrics.slice(-20).reverse().map(m => m.cpu_percent),
                                borderColor: 'rgb(255, 99, 132)',
                                tension: 0.1
                            }, {
                                label: 'Memória %',
                                data: metrics.slice(-20).reverse().map(m => m.memory_percent),
                                borderColor: 'rgb(54, 162, 235)',
                                tension: 0.1
                            }]
                        },
                        options: {
                            responsive: true,
                            scales: {
                                y: {
                                    beginAtZero: true,
                                    max: 100
                                }
                            }
                        }
                    });
                }
                
                function updateAlerts(alerts) {
                    const alertsHtml = alerts.map(alert => `
                        <div class="metric-card ${alert.severity}">
                            <h4>${alert.type.toUpperCase()}</h4>
                            <p>${alert.message}</p>
                            <small>${new Date(alert.timestamp).toLocaleString()}</small>
                        </div>
                    `).join('');
                    
                    document.getElementById('alerts-list').innerHTML = 
                        alertsHtml || '<p>Nenhum alerta ativo</p>';
                }
            </script>
        </body>
        </html>
        """
    
    def run(self):
        """Executa o dashboard"""
        self.app.run(host='0.0.0.0', port=self.port, debug=False)

class TaxAIMonitor:
    """Monitor principal do TaxAI"""
    
    def __init__(self):
        self.health_checker = HealthChecker()
        self.alert_manager = AlertManager()
        self.dashboard = MonitoringDashboard()
        self.running = False
    
    def start_monitoring(self, interval: int = 60):
        """Inicia monitoramento contínuo"""
        self.running = True
        logger.info("Iniciando monitoramento TaxAI...")
        
        # Iniciar dashboard em thread separada
        dashboard_thread = threading.Thread(target=self.dashboard.run)
        dashboard_thread.daemon = True
        dashboard_thread.start()
        
        while self.running:
            try:
                # Executar verificação de saúde
                metric = self.health_checker.perform_health_check()
                
                # Verificar alertas
                alerts = self.alert_manager.check_thresholds(metric)
                
                # Enviar alertas se necessário
                for alert in alerts:
                    self.alert_manager.send_alert(alert)
                
                # Log de status
                logger.info(f"Health check: CPU={metric.cpu_percent:.1f}% "
                          f"MEM={metric.memory_percent:.1f}% "
                          f"DISK={metric.disk_percent:.1f}% "
                          f"RT={metric.response_time:.0f}ms")
                
                time.sleep(interval)
                
            except KeyboardInterrupt:
                logger.info("Monitoramento interrompido pelo usuário")
                break
            except Exception as e:
                logger.error(f"Erro no monitoramento: {e}")
                time.sleep(interval)
    
    def stop_monitoring(self):
        """Para o monitoramento"""
        self.running = False

def main():
    """Função principal"""
    monitor = TaxAIMonitor()
    
    try:
        monitor.start_monitoring(interval=30)  # Check a cada 30 segundos
    except KeyboardInterrupt:
        logger.info("Encerrando monitoramento...")
    finally:
        monitor.stop_monitoring()

if __name__ == "__main__":
    main()
