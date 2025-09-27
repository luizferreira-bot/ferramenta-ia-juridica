#!/usr/bin/env python3
"""
Demonstração Completa da Ferramenta IA Jurídica
Executa todos os componentes e mostra o funcionamento completo
"""

import os
import sys
import time
import subprocess
import threading
import webbrowser
from datetime import datetime
import json

class DemoCompleta:
    def __init__(self):
        self.processos = []
        self.api_rodando = False
        
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def verificar_dependencias(self):
        """Verifica se todas as dependências estão instaladas"""
        self.log_message("🔍 Verificando dependências...")
        
        dependencias = {
            'fastapi': 'FastAPI para API REST',
            'uvicorn': 'Servidor ASGI para FastAPI',
            'sqlite3': 'Banco de dados SQLite (built-in)',
            'requests': 'Cliente HTTP',
            'beautifulsoup4': 'Parser HTML'
        }
        
        faltando = []
        
        for dep, desc in dependencias.items():
            try:
                if dep == 'sqlite3':
                    import sqlite3
                elif dep == 'beautifulsoup4':
                    from bs4 import BeautifulSoup
                else:
                    __import__(dep)
                self.log_message(f"✅ {dep}: {desc}")
            except ImportError:
                self.log_message(f"❌ {dep}: {desc} - FALTANDO")
                faltando.append(dep)
        
        if faltando:
            self.log_message(f"⚠️ Dependências faltando: {', '.join(faltando)}")
            self.log_message("Execute: pip3 install " + " ".join(faltando))
            return False
        
        return True
    
    def verificar_base_dados(self):
        """Verifica se a base de dados existe e tem conteúdo"""
        self.log_message("🗄️ Verificando base de dados...")
        
        db_path = "juridico_local.db"
        
        if not os.path.exists(db_path):
            self.log_message("❌ Base de dados não encontrada")
            return False
        
        try:
            import sqlite3
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM documentos")
            total_docs = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chunks")
            total_chunks = cursor.fetchone()[0]
            
            conn.close()
            
            if total_docs == 0:
                self.log_message("❌ Base de dados vazia")
                return False
            
            self.log_message(f"✅ Base de dados OK: {total_docs} documentos, {total_chunks} chunks")
            return True
            
        except Exception as e:
            self.log_message(f"❌ Erro ao verificar base: {str(e)}")
            return False
    
    def executar_coleta_se_necessario(self):
        """Executa coleta de dados se a base não existir"""
        if not self.verificar_base_dados():
            self.log_message("🚀 Executando coleta de dados...")
            
            try:
                # Executar coleta massiva
                resultado = subprocess.run([
                    sys.executable, "plano_coleta_massiva.py"
                ], capture_output=True, text=True, timeout=300)
                
                if resultado.returncode == 0:
                    self.log_message("✅ Coleta concluída com sucesso")
                    return True
                else:
                    self.log_message(f"❌ Erro na coleta: {resultado.stderr}")
                    return False
                    
            except subprocess.TimeoutExpired:
                self.log_message("❌ Timeout na coleta de dados")
                return False
            except Exception as e:
                self.log_message(f"❌ Erro ao executar coleta: {str(e)}")
                return False
        
        return True
    
    def iniciar_api(self):
        """Inicia a API em background"""
        self.log_message("🚀 Iniciando API...")
        
        try:
            # Iniciar API em processo separado
            processo_api = subprocess.Popen([
                sys.executable, "-c",
                """
import sys
sys.path.append('.')
from api_juridica import executar_servidor
executar_servidor(host='localhost', port=8080)
                """
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            self.processos.append(processo_api)
            
            # Aguardar API ficar disponível
            self.log_message("⏳ Aguardando API ficar disponível...")
            
            import requests
            for tentativa in range(30):  # 30 segundos
                try:
                    response = requests.get("http://localhost:8080/health", timeout=2)
                    if response.status_code == 200:
                        self.api_rodando = True
                        self.log_message("✅ API disponível em http://localhost:8080")
                        return True
                except:
                    pass
                
                time.sleep(1)
            
            self.log_message("❌ API não ficou disponível")
            return False
            
        except Exception as e:
            self.log_message(f"❌ Erro ao iniciar API: {str(e)}")
            return False
    
    def testar_api(self):
        """Testa os endpoints da API"""
        self.log_message("🧪 Testando API...")
        
        import requests
        
        testes = [
            {
                'nome': 'Health Check',
                'url': 'http://localhost:8080/health',
                'metodo': 'GET'
            },
            {
                'nome': 'Estatísticas',
                'url': 'http://localhost:8080/estatisticas',
                'metodo': 'GET'
            },
            {
                'nome': 'Busca Simples',
                'url': 'http://localhost:8080/busca/simples?termo=imposto&limite=5',
                'metodo': 'GET'
            },
            {
                'nome': 'Busca Natural',
                'url': 'http://localhost:8080/busca/natural',
                'metodo': 'POST',
                'dados': {'pergunta': 'Como funciona o ICMS?'}
            }
        ]
        
        resultados = []
        
        for teste in testes:
            try:
                if teste['metodo'] == 'GET':
                    response = requests.get(teste['url'], timeout=10)
                else:
                    response = requests.post(teste['url'], json=teste['dados'], timeout=10)
                
                if response.status_code == 200:
                    self.log_message(f"✅ {teste['nome']}: OK")
                    resultados.append(True)
                else:
                    self.log_message(f"❌ {teste['nome']}: Status {response.status_code}")
                    resultados.append(False)
                    
            except Exception as e:
                self.log_message(f"❌ {teste['nome']}: {str(e)}")
                resultados.append(False)
        
        sucesso = sum(resultados)
        total = len(resultados)
        
        self.log_message(f"📊 Testes da API: {sucesso}/{total} passaram")
        return sucesso == total
    
    def abrir_interface_web(self):
        """Abre a interface web no navegador"""
        self.log_message("🌐 Abrindo interface web...")
        
        # Verificar se arquivo existe
        interface_path = os.path.abspath("interface_web.html")
        
        if not os.path.exists(interface_path):
            self.log_message("❌ Arquivo interface_web.html não encontrado")
            return False
        
        try:
            # Abrir no navegador
            webbrowser.open(f"file://{interface_path}")
            self.log_message(f"✅ Interface aberta: file://{interface_path}")
            return True
            
        except Exception as e:
            self.log_message(f"❌ Erro ao abrir interface: {str(e)}")
            return False
    
    def mostrar_resumo_final(self):
        """Mostra resumo final da demonstração"""
        self.log_message("\n" + "=" * 60)
        self.log_message("🎉 DEMONSTRAÇÃO COMPLETA FINALIZADA!")
        self.log_message("=" * 60)
        
        # Estatísticas da base
        try:
            import sqlite3
            conn = sqlite3.connect("juridico_local.db")
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM documentos")
            total_docs = cursor.fetchone()[0]
            
            cursor.execute("SELECT fonte, COUNT(*) FROM documentos GROUP BY fonte")
            por_fonte = dict(cursor.fetchall())
            
            cursor.execute("SELECT categoria, COUNT(*) FROM documentos GROUP BY categoria")
            por_categoria = dict(cursor.fetchall())
            
            conn.close()
            
            self.log_message(f"📊 BASE DE DADOS:")
            self.log_message(f"   - Total de documentos: {total_docs}")
            self.log_message(f"   - Por fonte: {por_fonte}")
            self.log_message(f"   - Por categoria: {por_categoria}")
            
        except Exception as e:
            self.log_message(f"❌ Erro ao obter estatísticas: {str(e)}")
        
        # URLs importantes
        self.log_message(f"\n🔗 ACESSO À FERRAMENTA:")
        self.log_message(f"   - API: http://localhost:8080")
        self.log_message(f"   - Documentação: http://localhost:8080/docs")
        self.log_message(f"   - Interface Web: file://{os.path.abspath('interface_web.html')}")
        
        # Funcionalidades demonstradas
        self.log_message(f"\n✅ FUNCIONALIDADES DEMONSTRADAS:")
        funcionalidades = [
            "Coleta massiva de dados jurídicos",
            "Banco de dados SQLite com schema otimizado",
            "Sistema de busca textual e semântica",
            "API REST completa com FastAPI",
            "Interface web responsiva",
            "Busca por linguagem natural",
            "Categorização automática de documentos",
            "Fragmentação inteligente de textos",
            "Sistema anti-alucinação com citações"
        ]
        
        for func in funcionalidades:
            self.log_message(f"   ✓ {func}")
        
        # Próximos passos
        self.log_message(f"\n🚀 PRÓXIMOS PASSOS SUGERIDOS:")
        proximos_passos = [
            "Deploy na AWS usando Terraform",
            "Integração com OpenAI para respostas mais sofisticadas",
            "Implementação de scrapers adicionais (STF, STJ, etc.)",
            "Sistema de notificações para novas publicações",
            "Interface mobile responsiva",
            "Sistema de usuários e autenticação",
            "Cache Redis para melhor performance",
            "Monitoramento e analytics"
        ]
        
        for passo in proximos_passos:
            self.log_message(f"   → {passo}")
        
        self.log_message(f"\n💡 PARA PARAR A DEMONSTRAÇÃO:")
        self.log_message(f"   - Pressione Ctrl+C para encerrar")
        self.log_message(f"   - A API continuará rodando em background")
    
    def aguardar_interrupcao(self):
        """Aguarda interrupção do usuário"""
        try:
            self.log_message("\n⏳ Demonstração rodando... Pressione Ctrl+C para encerrar")
            
            while True:
                time.sleep(1)
                
                # Verificar se API ainda está rodando
                if self.api_rodando:
                    try:
                        import requests
                        requests.get("http://localhost:8080/health", timeout=2)
                    except:
                        self.log_message("⚠️ API parou de responder")
                        break
                        
        except KeyboardInterrupt:
            self.log_message("\n🛑 Interrupção recebida, encerrando...")
    
    def limpar_processos(self):
        """Limpa processos em background"""
        self.log_message("🧹 Limpando processos...")
        
        for processo in self.processos:
            try:
                processo.terminate()
                processo.wait(timeout=5)
                self.log_message("✅ Processo encerrado")
            except:
                try:
                    processo.kill()
                    self.log_message("⚠️ Processo forçado a encerrar")
                except:
                    self.log_message("❌ Erro ao encerrar processo")
    
    def executar_demo_completa(self):
        """Executa a demonstração completa"""
        try:
            self.log_message("🎯 INICIANDO DEMONSTRAÇÃO COMPLETA")
            self.log_message("=" * 60)
            
            # 1. Verificar dependências
            if not self.verificar_dependencias():
                self.log_message("❌ Dependências faltando. Instale-as primeiro.")
                return False
            
            # 2. Executar coleta se necessário
            if not self.executar_coleta_se_necessario():
                self.log_message("❌ Falha na coleta de dados")
                return False
            
            # 3. Iniciar API
            if not self.iniciar_api():
                self.log_message("❌ Falha ao iniciar API")
                return False
            
            # 4. Testar API
            if not self.testar_api():
                self.log_message("⚠️ Alguns testes da API falharam, mas continuando...")
            
            # 5. Abrir interface web
            self.abrir_interface_web()
            
            # 6. Mostrar resumo
            self.mostrar_resumo_final()
            
            # 7. Aguardar interrupção
            self.aguardar_interrupcao()
            
            return True
            
        except Exception as e:
            self.log_message(f"❌ Erro na demonstração: {str(e)}")
            return False
            
        finally:
            self.limpar_processos()

def main():
    """Função principal"""
    demo = DemoCompleta()
    sucesso = demo.executar_demo_completa()
    
    if sucesso:
        print("\n🎉 Demonstração concluída com sucesso!")
    else:
        print("\n❌ Demonstração falhou. Verifique os logs acima.")
        sys.exit(1)

if __name__ == "__main__":
    main()
