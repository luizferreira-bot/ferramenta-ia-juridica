#!/usr/bin/env python3
"""
Suite de Testes de Carga e Performance - TaxAI
Data: 29/09/2025

Funcionalidades:
- Testes de carga progressiva
- Testes de stress
- Testes de performance de API
- Testes de concorrência
- Análise de bottlenecks
- Relatórios detalhados
"""

import asyncio
import aiohttp
import time
import json
import statistics
import concurrent.futures
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
import matplotlib.pyplot as plt
import pandas as pd
import requests
import threading
import queue
import psutil
import logging

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/taxai/performance_tests.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class TestResult:
    """Resultado de um teste individual"""
    timestamp: datetime
    response_time: float
    status_code: int
    success: bool
    error_message: Optional[str] = None
    payload_size: int = 0

@dataclass
class LoadTestConfig:
    """Configuração de teste de carga"""
    name: str
    url: str
    method: str = "GET"
    payload: Optional[Dict] = None
    headers: Optional[Dict] = None
    concurrent_users: int = 10
    duration_seconds: int = 60
    ramp_up_seconds: int = 10

@dataclass
class TestSummary:
    """Resumo dos resultados de teste"""
    test_name: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_response_time: float
    min_response_time: float
    max_response_time: float
    p95_response_time: float
    p99_response_time: float
    requests_per_second: float
    error_rate: float
    throughput_mb_per_sec: float

class PerformanceMonitor:
    """Monitor de performance do sistema durante testes"""
    
    def __init__(self):
        self.monitoring = False
        self.metrics = []
        self.monitor_thread = None
    
    def start_monitoring(self):
        """Inicia monitoramento de recursos"""
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.start()
        logger.info("Monitoramento de performance iniciado")
    
    def stop_monitoring(self):
        """Para monitoramento de recursos"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join()
        logger.info("Monitoramento de performance parado")
    
    def _monitor_loop(self):
        """Loop de monitoramento"""
        while self.monitoring:
            try:
                metric = {
                    'timestamp': datetime.now(),
                    'cpu_percent': psutil.cpu_percent(interval=1),
                    'memory_percent': psutil.virtual_memory().percent,
                    'disk_io_read': psutil.disk_io_counters().read_bytes if psutil.disk_io_counters() else 0,
                    'disk_io_write': psutil.disk_io_counters().write_bytes if psutil.disk_io_counters() else 0,
                    'network_sent': psutil.net_io_counters().bytes_sent,
                    'network_recv': psutil.net_io_counters().bytes_recv,
                    'active_connections': len(psutil.net_connections())
                }
                self.metrics.append(metric)
                time.sleep(5)  # Coleta a cada 5 segundos
            except Exception as e:
                logger.error(f"Erro no monitoramento: {e}")
    
    def get_metrics_summary(self) -> Dict:
        """Retorna resumo das métricas coletadas"""
        if not self.metrics:
            return {}
        
        cpu_values = [m['cpu_percent'] for m in self.metrics]
        memory_values = [m['memory_percent'] for m in self.metrics]
        
        return {
            'avg_cpu_percent': statistics.mean(cpu_values),
            'max_cpu_percent': max(cpu_values),
            'avg_memory_percent': statistics.mean(memory_values),
            'max_memory_percent': max(memory_values),
            'peak_connections': max(m['active_connections'] for m in self.metrics),
            'monitoring_duration': len(self.metrics) * 5  # segundos
        }

class LoadTester:
    """Executor de testes de carga"""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url
        self.results = []
        self.monitor = PerformanceMonitor()
    
    async def _make_request(self, session: aiohttp.ClientSession, config: LoadTestConfig) -> TestResult:
        """Faz uma requisição HTTP assíncrona"""
        start_time = time.time()
        
        try:
            url = f"{self.base_url}{config.url}"
            
            if config.method.upper() == "GET":
                async with session.get(url, headers=config.headers) as response:
                    content = await response.read()
                    response_time = (time.time() - start_time) * 1000  # ms
                    
                    return TestResult(
                        timestamp=datetime.now(),
                        response_time=response_time,
                        status_code=response.status,
                        success=200 <= response.status < 400,
                        payload_size=len(content)
                    )
            
            elif config.method.upper() == "POST":
                async with session.post(url, json=config.payload, headers=config.headers) as response:
                    content = await response.read()
                    response_time = (time.time() - start_time) * 1000  # ms
                    
                    return TestResult(
                        timestamp=datetime.now(),
                        response_time=response_time,
                        status_code=response.status,
                        success=200 <= response.status < 400,
                        payload_size=len(content)
                    )
        
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return TestResult(
                timestamp=datetime.now(),
                response_time=response_time,
                status_code=0,
                success=False,
                error_message=str(e)
            )
    
    async def _user_simulation(self, config: LoadTestConfig, user_id: int, results_queue: queue.Queue):
        """Simula um usuário fazendo requisições"""
        async with aiohttp.ClientSession() as session:
            end_time = time.time() + config.duration_seconds
            
            while time.time() < end_time:
                result = await self._make_request(session, config)
                results_queue.put(result)
                
                # Pequena pausa entre requisições (simula comportamento real)
                await asyncio.sleep(0.1)
    
    async def run_load_test(self, config: LoadTestConfig) -> TestSummary:
        """Executa teste de carga"""
        logger.info(f"Iniciando teste de carga: {config.name}")
        logger.info(f"Usuários concorrentes: {config.concurrent_users}")
        logger.info(f"Duração: {config.duration_seconds}s")
        
        # Iniciar monitoramento
        self.monitor.start_monitoring()
        
        results_queue = queue.Queue()
        start_time = time.time()
        
        # Criar tasks para usuários concorrentes
        tasks = []
        for user_id in range(config.concurrent_users):
            task = asyncio.create_task(
                self._user_simulation(config, user_id, results_queue)
            )
            tasks.append(task)
            
            # Ramp-up gradual
            if config.ramp_up_seconds > 0:
                await asyncio.sleep(config.ramp_up_seconds / config.concurrent_users)
        
        # Aguardar conclusão de todos os usuários
        await asyncio.gather(*tasks)
        
        # Parar monitoramento
        self.monitor.stop_monitoring()
        
        # Coletar resultados
        results = []
        while not results_queue.empty():
            results.append(results_queue.get())
        
        # Calcular estatísticas
        summary = self._calculate_summary(config.name, results, time.time() - start_time)
        
        logger.info(f"Teste concluído: {summary.total_requests} requisições em {time.time() - start_time:.2f}s")
        
        return summary
    
    def _calculate_summary(self, test_name: str, results: List[TestResult], duration: float) -> TestSummary:
        """Calcula resumo estatístico dos resultados"""
        if not results:
            return TestSummary(
                test_name=test_name,
                total_requests=0,
                successful_requests=0,
                failed_requests=0,
                avg_response_time=0,
                min_response_time=0,
                max_response_time=0,
                p95_response_time=0,
                p99_response_time=0,
                requests_per_second=0,
                error_rate=0,
                throughput_mb_per_sec=0
            )
        
        successful_results = [r for r in results if r.success]
        response_times = [r.response_time for r in results]
        total_bytes = sum(r.payload_size for r in results)
        
        return TestSummary(
            test_name=test_name,
            total_requests=len(results),
            successful_requests=len(successful_results),
            failed_requests=len(results) - len(successful_results),
            avg_response_time=statistics.mean(response_times) if response_times else 0,
            min_response_time=min(response_times) if response_times else 0,
            max_response_time=max(response_times) if response_times else 0,
            p95_response_time=statistics.quantiles(response_times, n=20)[18] if len(response_times) > 20 else 0,
            p99_response_time=statistics.quantiles(response_times, n=100)[98] if len(response_times) > 100 else 0,
            requests_per_second=len(results) / duration if duration > 0 else 0,
            error_rate=(len(results) - len(successful_results)) / len(results) * 100,
            throughput_mb_per_sec=(total_bytes / (1024 * 1024)) / duration if duration > 0 else 0
        )
    
    def run_stress_test(self, base_config: LoadTestConfig, max_users: int = 100, step: int = 10) -> List[TestSummary]:
        """Executa teste de stress com carga crescente"""
        logger.info(f"Iniciando teste de stress: {base_config.name}")
        logger.info(f"Usuários: {step} até {max_users} (incremento de {step})")
        
        summaries = []
        
        for users in range(step, max_users + 1, step):
            config = LoadTestConfig(
                name=f"{base_config.name}_stress_{users}users",
                url=base_config.url,
                method=base_config.method,
                payload=base_config.payload,
                headers=base_config.headers,
                concurrent_users=users,
                duration_seconds=30,  # Testes mais curtos para stress
                ramp_up_seconds=5
            )
            
            summary = asyncio.run(self.run_load_test(config))
            summaries.append(summary)
            
            logger.info(f"Stress test {users} usuários: {summary.requests_per_second:.2f} RPS, "
                       f"Erro: {summary.error_rate:.2f}%")
            
            # Pausa entre testes
            time.sleep(10)
        
        return summaries

class TaxAIPerformanceTester:
    """Testador específico para TaxAI"""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url
        self.load_tester = LoadTester(base_url)
        
        # Queries de teste para TaxAI
        self.test_queries = [
            "Como calcular ICMS no comércio eletrônico?",
            "Quais são os valores para declaração do Imposto de Renda 2026?",
            "O que é necessário para licitações públicas?",
            "Como funciona a Reforma Tributária de 2026?",
            "Quais são as alíquotas do ISS por município?",
            "Como calcular PIS e COFINS?",
            "Regras para MEI em 2025",
            "Tributação de criptomoedas no Brasil",
            "LGPD e proteção de dados pessoais",
            "Contratos de trabalho e CLT"
        ]
    
    def create_test_configs(self) -> List[LoadTestConfig]:
        """Cria configurações de teste para TaxAI"""
        configs = []
        
        # Teste de health check
        configs.append(LoadTestConfig(
            name="health_check",
            url="/health",
            method="GET",
            concurrent_users=50,
            duration_seconds=60
        ))
        
        # Teste de busca simples
        configs.append(LoadTestConfig(
            name="busca_simples",
            url="/busca",
            method="POST",
            payload={"query": "ICMS comércio eletrônico"},
            headers={"Content-Type": "application/json"},
            concurrent_users=20,
            duration_seconds=120
        ))
        
        # Teste de busca complexa
        configs.append(LoadTestConfig(
            name="busca_complexa",
            url="/busca",
            method="POST",
            payload={
                "query": "Como calcular ICMS no comércio eletrônico considerando a Reforma Tributária?",
                "filtros": {"area": "tributario", "ano": "2024"}
            },
            headers={"Content-Type": "application/json"},
            concurrent_users=15,
            duration_seconds=180
        ))
        
        # Teste de API de documentos
        configs.append(LoadTestConfig(
            name="listar_documentos",
            url="/api/documentos",
            method="GET",
            concurrent_users=30,
            duration_seconds=90
        ))
        
        return configs
    
    def run_comprehensive_tests(self) -> Dict:
        """Executa suite completa de testes"""
        logger.info("🚀 Iniciando testes de performance completos do TaxAI")
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'load_tests': [],
            'stress_tests': [],
            'system_metrics': {},
            'recommendations': []
        }
        
        # 1. Testes de carga básicos
        logger.info("📊 Executando testes de carga básicos...")
        configs = self.create_test_configs()
        
        for config in configs:
            summary = asyncio.run(self.load_tester.run_load_test(config))
            results['load_tests'].append(asdict(summary))
            
            # Pausa entre testes
            time.sleep(30)
        
        # 2. Teste de stress na busca principal
        logger.info("⚡ Executando teste de stress...")
        stress_config = LoadTestConfig(
            name="stress_busca",
            url="/busca",
            method="POST",
            payload={"query": "ICMS comércio eletrônico"},
            headers={"Content-Type": "application/json"}
        )
        
        stress_summaries = self.load_tester.run_stress_test(stress_config, max_users=50, step=5)
        results['stress_tests'] = [asdict(s) for s in stress_summaries]
        
        # 3. Métricas do sistema
        results['system_metrics'] = self.load_tester.monitor.get_metrics_summary()
        
        # 4. Análise e recomendações
        results['recommendations'] = self._generate_recommendations(results)
        
        return results
    
    def _generate_recommendations(self, results: Dict) -> List[str]:
        """Gera recomendações baseadas nos resultados"""
        recommendations = []
        
        # Analisar testes de carga
        for test in results['load_tests']:
            if test['error_rate'] > 5:
                recommendations.append(f"⚠️ Alto índice de erro no teste {test['test_name']}: {test['error_rate']:.2f}%")
            
            if test['avg_response_time'] > 2000:
                recommendations.append(f"🐌 Tempo de resposta alto no teste {test['test_name']}: {test['avg_response_time']:.0f}ms")
            
            if test['requests_per_second'] < 10:
                recommendations.append(f"📉 Baixo throughput no teste {test['test_name']}: {test['requests_per_second']:.2f} RPS")
        
        # Analisar stress tests
        if results['stress_tests']:
            last_stress = results['stress_tests'][-1]
            if last_stress['error_rate'] > 10:
                recommendations.append("🔥 Sistema não suporta carga máxima testada - considere otimizações")
        
        # Analisar métricas do sistema
        if results['system_metrics']:
            if results['system_metrics'].get('max_cpu_percent', 0) > 90:
                recommendations.append("💻 Alto uso de CPU detectado - considere scaling horizontal")
            
            if results['system_metrics'].get('max_memory_percent', 0) > 85:
                recommendations.append("🧠 Alto uso de memória detectado - otimize uso de memória")
        
        if not recommendations:
            recommendations.append("✅ Performance dentro dos parâmetros aceitáveis")
        
        return recommendations
    
    def generate_report(self, results: Dict, output_file: str = "performance_report.html"):
        """Gera relatório HTML dos testes"""
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>TaxAI - Relatório de Performance</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background: #2c3e50; color: white; padding: 20px; border-radius: 5px; }}
                .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                .metric {{ display: inline-block; margin: 10px; padding: 10px; background: #f8f9fa; border-radius: 3px; }}
                .success {{ color: #28a745; }}
                .warning {{ color: #ffc107; }}
                .error {{ color: #dc3545; }}
                table {{ width: 100%; border-collapse: collapse; }}
                th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🤖 TaxAI - Relatório de Performance</h1>
                <p>Gerado em: {results['timestamp']}</p>
            </div>
            
            <div class="section">
                <h2>📊 Resumo dos Testes de Carga</h2>
                <table>
                    <tr>
                        <th>Teste</th>
                        <th>Requisições</th>
                        <th>Sucesso</th>
                        <th>Erro (%)</th>
                        <th>Tempo Médio (ms)</th>
                        <th>RPS</th>
                    </tr>
        """
        
        for test in results['load_tests']:
            html_content += f"""
                    <tr>
                        <td>{test['test_name']}</td>
                        <td>{test['total_requests']}</td>
                        <td>{test['successful_requests']}</td>
                        <td class="{'error' if test['error_rate'] > 5 else 'success'}">{test['error_rate']:.2f}%</td>
                        <td class="{'warning' if test['avg_response_time'] > 2000 else 'success'}">{test['avg_response_time']:.0f}</td>
                        <td>{test['requests_per_second']:.2f}</td>
                    </tr>
            """
        
        html_content += """
                </table>
            </div>
            
            <div class="section">
                <h2>⚡ Teste de Stress</h2>
                <p>Resultados do teste de carga crescente:</p>
        """
        
        if results['stress_tests']:
            html_content += "<ul>"
            for test in results['stress_tests']:
                users = test['test_name'].split('_')[-1]
                html_content += f"<li>{users}: {test['requests_per_second']:.2f} RPS, Erro: {test['error_rate']:.2f}%</li>"
            html_content += "</ul>"
        
        html_content += """
            </div>
            
            <div class="section">
                <h2>🔍 Recomendações</h2>
                <ul>
        """
        
        for rec in results['recommendations']:
            html_content += f"<li>{rec}</li>"
        
        html_content += """
                </ul>
            </div>
        </body>
        </html>
        """
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Relatório gerado: {output_file}")

def main():
    """Função principal"""
    tester = TaxAIPerformanceTester()
    
    try:
        # Verificar se aplicação está rodando
        response = requests.get("http://localhost:5000/health", timeout=5)
        if response.status_code != 200:
            logger.error("Aplicação TaxAI não está respondendo corretamente")
            return
    except:
        logger.error("Não foi possível conectar à aplicação TaxAI em http://localhost:5000")
        logger.info("Certifique-se de que a aplicação está rodando antes de executar os testes")
        return
    
    # Executar testes
    results = tester.run_comprehensive_tests()
    
    # Gerar relatórios
    tester.generate_report(results)
    
    # Salvar resultados em JSON
    with open('performance_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    
    logger.info("✅ Testes de performance concluídos!")
    logger.info("📄 Relatório: performance_report.html")
    logger.info("📊 Dados: performance_results.json")

if __name__ == "__main__":
    main()
