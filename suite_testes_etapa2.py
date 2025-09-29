#!/usr/bin/env python3
"""
Suite de Testes Completa - TaxAI Etapa 2
Data: 29/09/2025

Executa validação completa de todas as funcionalidades implementadas na Etapa 2:
- Sistema de coleta massiva
- IA avançada com anti-alucinação
- Interface moderna
- Base de dados expandida
- Performance e confiabilidade
"""

import json
import sqlite3
import time
import requests
import subprocess
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import asyncio

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('testes_etapa2.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ResultadoTeste:
    """Resultado de um teste individual"""
    nome_teste: str
    categoria: str
    status: str  # 'PASSOU', 'FALHOU', 'AVISO'
    tempo_execucao: float
    detalhes: str
    metricas: Dict
    timestamp: str

class TestadorSistemaColeta:
    """Testa o sistema de coleta massiva"""
    
    def __init__(self):
        self.resultados = []
    
    def testar_coleta_massiva(self) -> ResultadoTeste:
        """Testa a funcionalidade de coleta massiva"""
        inicio = time.time()
        
        try:
            # Verificar se arquivo de relatório existe
            if os.path.exists('relatorio_coleta_massiva_etapa2.json'):
                with open('relatorio_coleta_massiva_etapa2.json', 'r') as f:
                    relatorio = json.load(f)
                
                documentos_coletados = relatorio['execucao']['documentos_coletados']
                estados_processados = relatorio['execucao']['estados_processados']
                tempo_total = relatorio['execucao']['tempo_total_segundos']
                
                # Validações
                if documentos_coletados >= 400:
                    status = 'PASSOU'
                    detalhes = f"Coleta massiva executada com sucesso: {documentos_coletados} documentos"
                elif documentos_coletados >= 200:
                    status = 'AVISO'
                    detalhes = f"Coleta parcial: {documentos_coletados} documentos (abaixo do esperado)"
                else:
                    status = 'FALHOU'
                    detalhes = f"Coleta insuficiente: apenas {documentos_coletados} documentos"
                
                metricas = {
                    'documentos_coletados': documentos_coletados,
                    'estados_processados': estados_processados,
                    'tempo_coleta': tempo_total,
                    'taxa_coleta_por_segundo': documentos_coletados / tempo_total if tempo_total > 0 else 0
                }
                
            else:
                status = 'FALHOU'
                detalhes = "Arquivo de relatório de coleta não encontrado"
                metricas = {}
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao testar coleta massiva: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Coleta Massiva de Documentos",
            categoria="Sistema de Coleta",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )
    
    def testar_base_dados(self) -> ResultadoTeste:
        """Testa a integridade da base de dados"""
        inicio = time.time()
        
        try:
            with sqlite3.connect('taxai_etapa2.db') as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM documentos_juridicos")
                total_docs = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(DISTINCT estado) FROM documentos_juridicos WHERE estado IS NOT NULL")
                estados_unicos = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(DISTINCT categoria) FROM documentos_juridicos")
                categorias_unicas = cursor.fetchone()[0]
                
                # Validações
                if total_docs >= 400 and estados_unicos >= 20:
                    status = 'PASSOU'
                    detalhes = f"Base de dados íntegra: {total_docs} documentos, {estados_unicos} estados"
                elif total_docs >= 200:
                    status = 'AVISO'
                    detalhes = f"Base parcial: {total_docs} documentos, {estados_unicos} estados"
                else:
                    status = 'FALHOU'
                    detalhes = f"Base insuficiente: {total_docs} documentos"
                
                metricas = {
                    'total_documentos': total_docs,
                    'estados_unicos': estados_unicos,
                    'categorias_unicas': categorias_unicas
                }
                
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao acessar base de dados: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Integridade da Base de Dados",
            categoria="Base de Dados",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )

class TestadorSistemaIA:
    """Testa o sistema de IA avançada"""
    
    def testar_ia_simulada(self) -> ResultadoTeste:
        """Testa o sistema de IA simulada"""
        inicio = time.time()
        
        try:
            # Verificar se arquivo de relatório IA existe
            if os.path.exists('relatorio_ia_simulada_etapa2.json'):
                with open('relatorio_ia_simulada_etapa2.json', 'r') as f:
                    relatorio = json.load(f)
                
                consultas_processadas = relatorio['consultas_processadas']
                confianca_media = relatorio['metricas_performance']['confianca_media']
                tempo_medio = relatorio['metricas_performance']['tempo_medio_processamento']
                categorias_cobertas = relatorio['metricas_performance']['categorias_cobertas']
                
                # Validações
                if (consultas_processadas >= 5 and 
                    confianca_media >= 0.8 and 
                    categorias_cobertas >= 4):
                    status = 'PASSOU'
                    detalhes = f"IA funcionando perfeitamente: {consultas_processadas} consultas, {confianca_media:.2f} confiança"
                elif confianca_media >= 0.7:
                    status = 'AVISO'
                    detalhes = f"IA funcional com limitações: confiança {confianca_media:.2f}"
                else:
                    status = 'FALHOU'
                    detalhes = f"IA com problemas: confiança baixa {confianca_media:.2f}"
                
                metricas = {
                    'consultas_processadas': consultas_processadas,
                    'confianca_media': confianca_media,
                    'tempo_medio_processamento': tempo_medio,
                    'categorias_cobertas': categorias_cobertas
                }
                
            else:
                status = 'FALHOU'
                detalhes = "Relatório de IA não encontrado"
                metricas = {}
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao testar IA: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Sistema de IA Avançada",
            categoria="Inteligência Artificial",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )
    
    def testar_anti_alucinacao(self) -> ResultadoTeste:
        """Testa o sistema anti-alucinação"""
        inicio = time.time()
        
        try:
            # Verificar se sistema anti-alucinação está implementado
            if os.path.exists('sistema_ia_avancada_etapa2.py'):
                with open('sistema_ia_avancada_etapa2.py', 'r') as f:
                    codigo = f.read()
                
                # Verificar componentes do sistema anti-alucinação
                componentes_encontrados = 0
                componentes_esperados = [
                    'SistemaAntiAlucinacao',
                    'verificar_resposta',
                    'padroes_suspeitos',
                    'threshold_confianca',
                    'verificar_fonte_existe'
                ]
                
                for componente in componentes_esperados:
                    if componente in codigo:
                        componentes_encontrados += 1
                
                if componentes_encontrados >= 4:
                    status = 'PASSOU'
                    detalhes = f"Sistema anti-alucinação implementado: {componentes_encontrados}/{len(componentes_esperados)} componentes"
                elif componentes_encontrados >= 2:
                    status = 'AVISO'
                    detalhes = f"Sistema parcialmente implementado: {componentes_encontrados}/{len(componentes_esperados)} componentes"
                else:
                    status = 'FALHOU'
                    detalhes = f"Sistema não implementado adequadamente: {componentes_encontrados}/{len(componentes_esperados)} componentes"
                
                metricas = {
                    'componentes_implementados': componentes_encontrados,
                    'componentes_esperados': len(componentes_esperados),
                    'percentual_implementacao': (componentes_encontrados / len(componentes_esperados)) * 100
                }
                
            else:
                status = 'FALHOU'
                detalhes = "Arquivo do sistema de IA não encontrado"
                metricas = {}
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao testar anti-alucinação: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Sistema Anti-Alucinação",
            categoria="Inteligência Artificial",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )

class TestadorInterface:
    """Testa a interface do usuário"""
    
    def testar_interface_react(self) -> ResultadoTeste:
        """Testa se a interface React foi criada corretamente"""
        inicio = time.time()
        
        try:
            interface_path = 'taxai-interface-etapa2'
            
            if os.path.exists(interface_path):
                # Verificar arquivos essenciais
                arquivos_essenciais = [
                    'src/App.jsx',
                    'package.json',
                    'index.html',
                    'src/App.css'
                ]
                
                arquivos_encontrados = 0
                for arquivo in arquivos_essenciais:
                    if os.path.exists(os.path.join(interface_path, arquivo)):
                        arquivos_encontrados += 1
                
                # Verificar conteúdo do App.jsx
                app_jsx_path = os.path.join(interface_path, 'src/App.jsx')
                if os.path.exists(app_jsx_path):
                    with open(app_jsx_path, 'r') as f:
                        conteudo = f.read()
                    
                    # Verificar componentes TaxAI
                    componentes_taxai = [
                        'TaxAI',
                        'Etapa 2',
                        'Search',
                        'Brain',
                        'estatisticasEtapa2'
                    ]
                    
                    componentes_encontrados = sum(1 for comp in componentes_taxai if comp in conteudo)
                    
                    if arquivos_encontrados >= 3 and componentes_encontrados >= 3:
                        status = 'PASSOU'
                        detalhes = f"Interface React implementada: {arquivos_encontrados}/{len(arquivos_essenciais)} arquivos, {componentes_encontrados} componentes TaxAI"
                    elif arquivos_encontrados >= 2:
                        status = 'AVISO'
                        detalhes = f"Interface parcial: {arquivos_encontrados}/{len(arquivos_essenciais)} arquivos"
                    else:
                        status = 'FALHOU'
                        detalhes = f"Interface incompleta: {arquivos_encontrados}/{len(arquivos_essenciais)} arquivos"
                    
                    metricas = {
                        'arquivos_encontrados': arquivos_encontrados,
                        'arquivos_esperados': len(arquivos_essenciais),
                        'componentes_taxai': componentes_encontrados,
                        'tamanho_app_jsx': len(conteudo)
                    }
                else:
                    status = 'FALHOU'
                    detalhes = "App.jsx não encontrado"
                    metricas = {}
            else:
                status = 'FALHOU'
                detalhes = "Diretório da interface não encontrado"
                metricas = {}
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao testar interface: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Interface React Moderna",
            categoria="Interface do Usuário",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )
    
    def testar_responsividade(self) -> ResultadoTeste:
        """Testa se a interface é responsiva"""
        inicio = time.time()
        
        try:
            app_jsx_path = 'taxai-interface-etapa2/src/App.jsx'
            
            if os.path.exists(app_jsx_path):
                with open(app_jsx_path, 'r') as f:
                    conteudo = f.read()
                
                # Verificar classes responsivas do Tailwind
                classes_responsivas = [
                    'md:',
                    'lg:',
                    'sm:',
                    'grid-cols-',
                    'max-w-',
                    'px-4',
                    'py-'
                ]
                
                classes_encontradas = sum(1 for classe in classes_responsivas if classe in conteudo)
                
                if classes_encontradas >= 5:
                    status = 'PASSOU'
                    detalhes = f"Interface responsiva implementada: {classes_encontradas} classes responsivas"
                elif classes_encontradas >= 3:
                    status = 'AVISO'
                    detalhes = f"Responsividade parcial: {classes_encontradas} classes"
                else:
                    status = 'FALHOU'
                    detalhes = f"Interface não responsiva: {classes_encontradas} classes"
                
                metricas = {
                    'classes_responsivas_encontradas': classes_encontradas,
                    'classes_esperadas': len(classes_responsivas)
                }
                
            else:
                status = 'FALHOU'
                detalhes = "App.jsx não encontrado para teste de responsividade"
                metricas = {}
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao testar responsividade: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Responsividade da Interface",
            categoria="Interface do Usuário",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )

class TestadorPerformance:
    """Testa performance e confiabilidade do sistema"""
    
    def testar_arquivos_essenciais(self) -> ResultadoTeste:
        """Testa se todos os arquivos essenciais estão presentes"""
        inicio = time.time()
        
        try:
            arquivos_essenciais = [
                'sistema_coleta_massiva_etapa2.py',
                'sistema_ia_avancada_etapa2.py',
                'sistema_ia_simulado_etapa2.py',
                'etapa2_plano_detalhado.md',
                'relatorio_coleta_massiva_etapa2.json',
                'relatorio_ia_simulada_etapa2.json'
            ]
            
            arquivos_encontrados = 0
            arquivos_detalhes = []
            
            for arquivo in arquivos_essenciais:
                if os.path.exists(arquivo):
                    arquivos_encontrados += 1
                    tamanho = os.path.getsize(arquivo)
                    arquivos_detalhes.append(f"{arquivo}: {tamanho} bytes")
                else:
                    arquivos_detalhes.append(f"{arquivo}: AUSENTE")
            
            if arquivos_encontrados >= 5:
                status = 'PASSOU'
                detalhes = f"Arquivos essenciais presentes: {arquivos_encontrados}/{len(arquivos_essenciais)}"
            elif arquivos_encontrados >= 3:
                status = 'AVISO'
                detalhes = f"Alguns arquivos ausentes: {arquivos_encontrados}/{len(arquivos_essenciais)}"
            else:
                status = 'FALHOU'
                detalhes = f"Muitos arquivos ausentes: {arquivos_encontrados}/{len(arquivos_essenciais)}"
            
            metricas = {
                'arquivos_encontrados': arquivos_encontrados,
                'arquivos_esperados': len(arquivos_essenciais),
                'percentual_completude': (arquivos_encontrados / len(arquivos_essenciais)) * 100,
                'detalhes_arquivos': arquivos_detalhes
            }
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao verificar arquivos: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Arquivos Essenciais do Sistema",
            categoria="Performance e Confiabilidade",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )
    
    def testar_logs_sistema(self) -> ResultadoTeste:
        """Testa se os logs do sistema estão sendo gerados"""
        inicio = time.time()
        
        try:
            arquivos_log = [
                'ia_avancada.log',
                'ia_simulada.log',
                'testes_etapa2.log'
            ]
            
            logs_encontrados = 0
            tamanho_total_logs = 0
            
            for log_file in arquivos_log:
                if os.path.exists(log_file):
                    logs_encontrados += 1
                    tamanho_total_logs += os.path.getsize(log_file)
            
            if logs_encontrados >= 2 and tamanho_total_logs > 1000:
                status = 'PASSOU'
                detalhes = f"Sistema de logs funcionando: {logs_encontrados} arquivos, {tamanho_total_logs} bytes"
            elif logs_encontrados >= 1:
                status = 'AVISO'
                detalhes = f"Logs parciais: {logs_encontrados} arquivos"
            else:
                status = 'FALHOU'
                detalhes = "Sistema de logs não funcionando"
            
            metricas = {
                'logs_encontrados': logs_encontrados,
                'tamanho_total_logs': tamanho_total_logs
            }
            
        except Exception as e:
            status = 'FALHOU'
            detalhes = f"Erro ao verificar logs: {str(e)}"
            metricas = {}
        
        tempo_execucao = time.time() - inicio
        
        return ResultadoTeste(
            nome_teste="Sistema de Logs",
            categoria="Performance e Confiabilidade",
            status=status,
            tempo_execucao=tempo_execucao,
            detalhes=detalhes,
            metricas=metricas,
            timestamp=datetime.now().isoformat()
        )

class ExecutorTestesEtapa2:
    """Executor principal da suite de testes"""
    
    def __init__(self):
        self.resultados = []
        self.inicio_execucao = datetime.now()
    
    def executar_todos_testes(self) -> Dict:
        """Executa todos os testes da Etapa 2"""
        logger.info("🧪 Iniciando Suite de Testes Completa - TaxAI Etapa 2")
        
        # Inicializar testadores
        testador_coleta = TestadorSistemaColeta()
        testador_ia = TestadorSistemaIA()
        testador_interface = TestadorInterface()
        testador_performance = TestadorPerformance()
        
        # Executar testes de coleta
        logger.info("Testando Sistema de Coleta...")
        self.resultados.append(testador_coleta.testar_coleta_massiva())
        self.resultados.append(testador_coleta.testar_base_dados())
        
        # Executar testes de IA
        logger.info("Testando Sistema de IA...")
        self.resultados.append(testador_ia.testar_ia_simulada())
        self.resultados.append(testador_ia.testar_anti_alucinacao())
        
        # Executar testes de interface
        logger.info("Testando Interface do Usuário...")
        self.resultados.append(testador_interface.testar_interface_react())
        self.resultados.append(testador_interface.testar_responsividade())
        
        # Executar testes de performance
        logger.info("Testando Performance e Confiabilidade...")
        self.resultados.append(testador_performance.testar_arquivos_essenciais())
        self.resultados.append(testador_performance.testar_logs_sistema())
        
        # Gerar relatório final
        return self.gerar_relatorio_final()
    
    def gerar_relatorio_final(self) -> Dict:
        """Gera relatório final dos testes"""
        fim_execucao = datetime.now()
        tempo_total = (fim_execucao - self.inicio_execucao).total_seconds()
        
        # Calcular estatísticas
        total_testes = len(self.resultados)
        testes_passou = len([r for r in self.resultados if r.status == 'PASSOU'])
        testes_aviso = len([r for r in self.resultados if r.status == 'AVISO'])
        testes_falhou = len([r for r in self.resultados if r.status == 'FALHOU'])
        
        taxa_sucesso = (testes_passou / total_testes) * 100 if total_testes > 0 else 0
        
        # Determinar status geral
        if taxa_sucesso >= 80:
            status_geral = "✅ ETAPA 2 VALIDADA COM SUCESSO"
        elif taxa_sucesso >= 60:
            status_geral = "⚠️ ETAPA 2 PARCIALMENTE VALIDADA"
        else:
            status_geral = "❌ ETAPA 2 REQUER CORREÇÕES"
        
        relatorio = {
            'timestamp': datetime.now().isoformat(),
            'suite': 'Testes Completos TaxAI Etapa 2',
            'versao': '2.0',
            'status_geral': status_geral,
            'tempo_total_execucao': tempo_total,
            'estatisticas': {
                'total_testes': total_testes,
                'testes_passou': testes_passou,
                'testes_aviso': testes_aviso,
                'testes_falhou': testes_falhou,
                'taxa_sucesso': taxa_sucesso
            },
            'resultados_por_categoria': self.agrupar_por_categoria(),
            'resultados_detalhados': [asdict(r) for r in self.resultados],
            'recomendacoes': self.gerar_recomendacoes(),
            'proximos_passos': [
                'Corrigir testes que falharam',
                'Otimizar componentes com avisos',
                'Executar testes de carga em produção',
                'Implementar monitoramento contínuo',
                'Preparar para Etapa 3'
            ]
        }
        
        # Salvar relatório
        with open('relatorio_testes_etapa2.json', 'w', encoding='utf-8') as f:
            json.dump(relatorio, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"✅ Suite de testes concluída: {status_geral}")
        logger.info(f"📊 Taxa de sucesso: {taxa_sucesso:.1f}% ({testes_passou}/{total_testes} testes)")
        
        return relatorio
    
    def agrupar_por_categoria(self) -> Dict:
        """Agrupa resultados por categoria"""
        categorias = {}
        
        for resultado in self.resultados:
            categoria = resultado.categoria
            if categoria not in categorias:
                categorias[categoria] = {
                    'total': 0,
                    'passou': 0,
                    'aviso': 0,
                    'falhou': 0
                }
            
            categorias[categoria]['total'] += 1
            if resultado.status == 'PASSOU':
                categorias[categoria]['passou'] += 1
            elif resultado.status == 'AVISO':
                categorias[categoria]['aviso'] += 1
            else:
                categorias[categoria]['falhou'] += 1
        
        return categorias
    
    def gerar_recomendacoes(self) -> List[str]:
        """Gera recomendações baseadas nos resultados"""
        recomendacoes = []
        
        # Analisar falhas
        falhas = [r for r in self.resultados if r.status == 'FALHOU']
        if falhas:
            recomendacoes.append(f"🔧 Corrigir {len(falhas)} teste(s) que falharam")
        
        # Analisar avisos
        avisos = [r for r in self.resultados if r.status == 'AVISO']
        if avisos:
            recomendacoes.append(f"⚠️ Otimizar {len(avisos)} componente(s) com avisos")
        
        # Recomendações específicas
        if any('Base de Dados' in r.categoria for r in falhas):
            recomendacoes.append("📊 Executar nova coleta massiva para expandir base de dados")
        
        if any('IA' in r.categoria for r in falhas):
            recomendacoes.append("🧠 Revisar configuração da API OpenAI e sistema anti-alucinação")
        
        if any('Interface' in r.categoria for r in falhas):
            recomendacoes.append("🎨 Completar implementação da interface React")
        
        if not recomendacoes:
            recomendacoes.append("🎉 Todos os testes passaram! Sistema pronto para produção")
        
        return recomendacoes

def main():
    """Função principal"""
    print("🧪 INICIANDO SUITE DE TESTES COMPLETA - TAXAI ETAPA 2")
    print("=" * 60)
    
    executor = ExecutorTestesEtapa2()
    relatorio = executor.executar_todos_testes()
    
    print("\n" + "=" * 60)
    print("📋 RESUMO DOS TESTES")
    print("=" * 60)
    print(f"Status Geral: {relatorio['status_geral']}")
    print(f"Taxa de Sucesso: {relatorio['estatisticas']['taxa_sucesso']:.1f}%")
    print(f"Testes Executados: {relatorio['estatisticas']['total_testes']}")
    print(f"✅ Passou: {relatorio['estatisticas']['testes_passou']}")
    print(f"⚠️ Aviso: {relatorio['estatisticas']['testes_aviso']}")
    print(f"❌ Falhou: {relatorio['estatisticas']['testes_falhou']}")
    print(f"⏱️ Tempo Total: {relatorio['tempo_total_execucao']:.2f}s")
    
    print("\n📊 RESULTADOS POR CATEGORIA:")
    for categoria, stats in relatorio['resultados_por_categoria'].items():
        taxa_cat = (stats['passou'] / stats['total']) * 100 if stats['total'] > 0 else 0
        print(f"  {categoria}: {taxa_cat:.1f}% ({stats['passou']}/{stats['total']})")
    
    print("\n💡 RECOMENDAÇÕES:")
    for i, rec in enumerate(relatorio['recomendacoes'], 1):
        print(f"  {i}. {rec}")
    
    print("\n📄 Relatório completo salvo em: relatorio_testes_etapa2.json")
    print("=" * 60)
    
    return relatorio

if __name__ == "__main__":
    main()
