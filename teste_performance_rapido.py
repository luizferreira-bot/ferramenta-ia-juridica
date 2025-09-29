#!/usr/bin/env python3
"""
Teste de Performance Rápido - TaxAI
Data: 29/09/2025
Teste simplificado para validar performance básica
"""

import requests
import time
import json
import statistics
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class QuickPerformanceTest:
    """Teste rápido de performance"""
    
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.results = []
        self.lock = threading.Lock()
    
    def test_endpoint(self, endpoint, method="GET", payload=None, headers=None):
        """Testa um endpoint específico"""
        start_time = time.time()
        
        try:
            url = f"{self.base_url}{endpoint}"
            
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, timeout=10)
            elif method.upper() == "POST":
                response = requests.post(url, json=payload, headers=headers, timeout=10)
            
            response_time = (time.time() - start_time) * 1000  # ms
            
            result = {
                'endpoint': endpoint,
                'method': method,
                'status_code': response.status_code,
                'response_time': response_time,
                'success': 200 <= response.status_code < 400,
                'timestamp': datetime.now().isoformat()
            }
            
            with self.lock:
                self.results.append(result)
            
            return result
            
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            result = {
                'endpoint': endpoint,
                'method': method,
                'status_code': 0,
                'response_time': response_time,
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            
            with self.lock:
                self.results.append(result)
            
            return result
    
    def run_concurrent_test(self, endpoint, method="GET", payload=None, headers=None, 
                          concurrent_users=10, requests_per_user=5):
        """Executa teste com usuários concorrentes"""
        print(f"🚀 Testando {endpoint} com {concurrent_users} usuários concorrentes...")
        
        def user_requests():
            for _ in range(requests_per_user):
                self.test_endpoint(endpoint, method, payload, headers)
                time.sleep(0.1)  # Pequena pausa entre requisições
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            futures = [executor.submit(user_requests) for _ in range(concurrent_users)]
            
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    print(f"Erro em thread: {e}")
        
        duration = time.time() - start_time
        
        # Filtrar resultados deste teste
        test_results = [r for r in self.results if r['endpoint'] == endpoint]
        
        if test_results:
            successful = [r for r in test_results if r['success']]
            response_times = [r['response_time'] for r in test_results]
            
            summary = {
                'endpoint': endpoint,
                'total_requests': len(test_results),
                'successful_requests': len(successful),
                'failed_requests': len(test_results) - len(successful),
                'success_rate': len(successful) / len(test_results) * 100,
                'avg_response_time': statistics.mean(response_times),
                'min_response_time': min(response_times),
                'max_response_time': max(response_times),
                'requests_per_second': len(test_results) / duration,
                'duration': duration
            }
            
            print(f"✅ Resultado: {summary['requests_per_second']:.2f} RPS, "
                  f"Sucesso: {summary['success_rate']:.1f}%, "
                  f"Tempo médio: {summary['avg_response_time']:.0f}ms")
            
            return summary
        
        return None
    
    def run_basic_tests(self):
        """Executa testes básicos de performance"""
        print("🤖 TaxAI - Teste de Performance Rápido")
        print("=" * 50)
        
        summaries = []
        
        # 1. Teste de Health Check
        print("\n1. Testando Health Check...")
        summary = self.run_concurrent_test("/health", concurrent_users=20, requests_per_user=3)
        if summary:
            summaries.append(summary)
        
        # 2. Teste de API básica (se existir)
        print("\n2. Testando API básica...")
        try:
            # Primeiro verificar se endpoint existe
            response = requests.get(f"{self.base_url}/api/status", timeout=5)
            if response.status_code == 200:
                summary = self.run_concurrent_test("/api/status", concurrent_users=15, requests_per_user=3)
                if summary:
                    summaries.append(summary)
        except:
            print("⚠️ Endpoint /api/status não disponível")
        
        # 3. Teste de busca (se existir)
        print("\n3. Testando busca...")
        try:
            test_payload = {"query": "teste performance"}
            headers = {"Content-Type": "application/json"}
            
            # Verificar se endpoint existe
            response = requests.post(f"{self.base_url}/busca", 
                                   json=test_payload, headers=headers, timeout=5)
            
            if response.status_code in [200, 400]:  # 400 pode ser resposta válida para query inválida
                summary = self.run_concurrent_test("/busca", method="POST", 
                                                 payload=test_payload, headers=headers,
                                                 concurrent_users=10, requests_per_user=2)
                if summary:
                    summaries.append(summary)
        except:
            print("⚠️ Endpoint /busca não disponível")
        
        return summaries
    
    def generate_simple_report(self, summaries):
        """Gera relatório simples"""
        print("\n" + "=" * 50)
        print("📊 RELATÓRIO DE PERFORMANCE")
        print("=" * 50)
        
        if not summaries:
            print("❌ Nenhum teste foi executado com sucesso")
            return
        
        for summary in summaries:
            print(f"\n🔍 {summary['endpoint']}")
            print(f"   Requisições: {summary['total_requests']}")
            print(f"   Sucesso: {summary['success_rate']:.1f}%")
            print(f"   RPS: {summary['requests_per_second']:.2f}")
            print(f"   Tempo médio: {summary['avg_response_time']:.0f}ms")
            print(f"   Tempo min/max: {summary['min_response_time']:.0f}ms / {summary['max_response_time']:.0f}ms")
        
        # Análise geral
        print(f"\n📈 ANÁLISE GERAL")
        avg_rps = statistics.mean([s['requests_per_second'] for s in summaries])
        avg_response_time = statistics.mean([s['avg_response_time'] for s in summaries])
        avg_success_rate = statistics.mean([s['success_rate'] for s in summaries])
        
        print(f"   RPS médio: {avg_rps:.2f}")
        print(f"   Tempo de resposta médio: {avg_response_time:.0f}ms")
        print(f"   Taxa de sucesso média: {avg_success_rate:.1f}%")
        
        # Recomendações
        print(f"\n💡 RECOMENDAÇÕES")
        if avg_success_rate < 95:
            print("   ⚠️ Taxa de sucesso baixa - verificar logs de erro")
        if avg_response_time > 2000:
            print("   🐌 Tempo de resposta alto - otimizar performance")
        if avg_rps < 10:
            print("   📉 Throughput baixo - considerar scaling")
        
        if avg_success_rate >= 95 and avg_response_time <= 2000 and avg_rps >= 10:
            print("   ✅ Performance dentro dos parâmetros aceitáveis")
        
        # Salvar resultados
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'summaries': summaries,
            'overall': {
                'avg_rps': avg_rps,
                'avg_response_time': avg_response_time,
                'avg_success_rate': avg_success_rate
            }
        }
        
        with open('quick_performance_report.json', 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        print(f"\n💾 Relatório salvo em: quick_performance_report.json")

def main():
    """Função principal"""
    tester = QuickPerformanceTest()
    
    # Verificar se aplicação está rodando
    try:
        response = requests.get("http://localhost:5000/health", timeout=5)
        print(f"✅ Aplicação TaxAI detectada (Status: {response.status_code})")
    except:
        print("❌ Aplicação TaxAI não encontrada em http://localhost:5000")
        print("💡 Iniciando teste com API mock...")
        
        # Criar um servidor mock simples para teste
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import threading
        import json
        
        class MockHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/health':
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'status': 'healthy'}).encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            
            def do_POST(self):
                if self.path == '/busca':
                    time.sleep(0.1)  # Simular processamento
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'resultado': 'teste'}).encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            
            def log_message(self, format, *args):
                pass  # Suprimir logs do servidor mock
        
        # Iniciar servidor mock em thread separada
        server = HTTPServer(('localhost', 5000), MockHandler)
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.daemon = True
        server_thread.start()
        
        print("🔧 Servidor mock iniciado para demonstração")
        time.sleep(1)
    
    # Executar testes
    summaries = tester.run_basic_tests()
    
    # Gerar relatório
    tester.generate_simple_report(summaries)

if __name__ == "__main__":
    main()
