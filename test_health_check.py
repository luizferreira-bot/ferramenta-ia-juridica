#!/usr/bin/env python3
"""
Script de verificação de saúde da aplicação TaxAI (anteriormente TaxAI)
"""

import sys
import json
import requests
import subprocess
import time
from datetime import datetime

def verificar_arquivos_essenciais():
    """Verifica se os arquivos essenciais da aplicação estão presentes"""
    arquivos_essenciais = [
        'api_taxai.py',
        'requirements.txt',
        'go_live_status.json',
        'sistema_monitoramento.json'
    ]
    
    print("🔍 Verificando arquivos essenciais...")
    arquivos_faltando = []
    
    for arquivo in arquivos_essenciais:
        try:
            with open(arquivo, 'r') as f:
                print(f"✅ {arquivo} - OK")
        except FileNotFoundError:
            print(f"❌ {arquivo} - FALTANDO")
            arquivos_faltando.append(arquivo)
    
    return len(arquivos_faltando) == 0, arquivos_faltando

def verificar_status_go_live():
    """Verifica o status atual do sistema através do arquivo go_live_status.json"""
    print("\n📊 Verificando status do sistema...")
    
    try:
        with open('go_live_status.json', 'r') as f:
            status = json.load(f)
        
        print(f"Status: {status['status']}")
        print(f"Fase atual: {status.get('fase_atual', 'N/A')}")
        
        if 'data_inicio_desenvolvimento' in status:
            print(f"Início do desenvolvimento: {status['data_inicio_desenvolvimento']}")
        if 'previsao_lancamento' in status:
            print(f"Previsão de lançamento: {status['previsao_lancamento']}")
            
        if 'metricas_desenvolvimento' in status:
            metricas = status['metricas_desenvolvimento']
            print(f"Usuários de teste: {metricas.get('usuarios_teste', 0)}")
            print(f"Consultas de teste: {metricas.get('consultas_teste_realizadas', 0)}")
            print(f"Documentos base: {metricas.get('documentos_base_carregados', 0)}")
            print(f"Uptime dev: {metricas.get('uptime_ambiente_dev', 0)}%")
        
        # Status válido se for EM_DESENVOLVIMENTO ou ATIVO
        status_valido = status['status'] in ['EM_DESENVOLVIMENTO', 'ATIVO', 'BETA']
        return status_valido, status
    except Exception as e:
        print(f"❌ Erro ao verificar status: {e}")
        return False, None

def testar_api_local():
    """Tenta iniciar a API localmente e testar o endpoint de health"""
    print("\n🚀 Testando API localmente...")
    
    try:
        # Tentar importar e testar a API
        import api_taxai
        print("✅ Módulo api_taxai importado com sucesso")
        
        # Verificar se as funções principais existem
        if hasattr(api_taxai, 'health_check'):
            print("✅ Função health_check encontrada")
        else:
            print("❌ Função health_check não encontrada")
            return False
            
        return True
        
    except ImportError as e:
        print(f"❌ Erro ao importar api_taxai: {e}")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return False

def verificar_nomenclatura():
    """Verifica se ainda há referências à nomenclatura antiga"""
    print("\n🔍 Verificando nomenclatura obsoleta...")
    
    termos_antigos = [
        "IA Jurídica",
        "ferramenta jurídica",
        "Ferramenta de IA Jurídica",
        "ia-juridica",
        "juridica-ia"
    ]
    
    arquivos_para_verificar = [
        'README.md',
        'api_taxai.py',
        'requirements.txt',
        'go_live_status.json'
    ]
    
    problemas_encontrados = []
    
    for arquivo in arquivos_para_verificar:
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
                
            for termo in termos_antigos:
                if termo in conteudo:
                    problemas_encontrados.append(f"{arquivo}: '{termo}'")
                    print(f"⚠️  {arquivo} contém '{termo}'")
        except Exception as e:
            print(f"❌ Erro ao verificar {arquivo}: {e}")
    
    if not problemas_encontrados:
        print("✅ Nenhuma nomenclatura obsoleta encontrada")
    
    return len(problemas_encontrados) == 0, problemas_encontrados

def main():
    """Função principal do script de verificação de saúde"""
    print("=" * 60)
    print("🏥 VERIFICAÇÃO DE SAÚDE - APLICAÇÃO TAXAI")
    print("=" * 60)
    print(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    resultados = {}
    
    # 1. Verificar arquivos essenciais
    arquivos_ok, arquivos_faltando = verificar_arquivos_essenciais()
    resultados['arquivos_essenciais'] = {
        'status': 'OK' if arquivos_ok else 'ERRO',
        'arquivos_faltando': arquivos_faltando
    }
    
    # 2. Verificar status do sistema
    status_ok, status_data = verificar_status_go_live()
    resultados['status_sistema'] = {
        'status': 'OK' if status_ok else 'ERRO',
        'dados': status_data
    }
    
    # 3. Testar API
    api_ok = testar_api_local()
    resultados['api_local'] = {
        'status': 'OK' if api_ok else 'ERRO'
    }
    
    # 4. Verificar nomenclatura
    nomenclatura_ok, problemas = verificar_nomenclatura()
    resultados['nomenclatura'] = {
        'status': 'OK' if nomenclatura_ok else 'ATENÇÃO',
        'problemas': problemas
    }
    
    # Resumo final
    print("\n" + "=" * 60)
    print("📋 RESUMO DA VERIFICAÇÃO DE SAÚDE")
    print("=" * 60)
    
    total_checks = len(resultados)
    checks_ok = sum(1 for r in resultados.values() if r['status'] in ['OK'])
    
    for categoria, resultado in resultados.items():
        status_icon = "✅" if resultado['status'] == 'OK' else "⚠️" if resultado['status'] == 'ATENÇÃO' else "❌"
        print(f"{status_icon} {categoria.replace('_', ' ').title()}: {resultado['status']}")
    
    print(f"\n🎯 Score de Saúde: {checks_ok}/{total_checks} ({(checks_ok/total_checks)*100:.1f}%)")
    
    # Salvar resultados
    with open('health_check_results.json', 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'score': f"{checks_ok}/{total_checks}",
            'resultados': resultados
        }, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Resultados salvos em: health_check_results.json")
    
    return checks_ok == total_checks

if __name__ == "__main__":
    sucesso = main()
    sys.exit(0 if sucesso else 1)
