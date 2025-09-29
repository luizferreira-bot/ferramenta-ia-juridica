#!/usr/bin/env python3
"""
Script para correção completa de nomenclatura de "TaxAI" para "TaxAI" 
em toda a aplicação, incluindo arquivos Python
"""

import os
import re
from datetime import datetime

def criar_mapeamento_completo():
    """Define o mapeamento completo de termos antigos para novos"""
    return {
        # Textos principais
        "TaxAI": "TaxAI",
        "TaxAI": "TaxAI",
        "TAXAI": "TAXAI",
        "TaxAI": "TaxAI",
        "TaxAI": "TaxAI", 
        "TAXAI": "TAXAI",
        "TaxAI - Inteligência Artificial Tributária": "TaxAI - Inteligência Artificial Tributária",
        "TaxAI - inteligência artificial tributária": "TaxAI - inteligência artificial tributária",
        "TaxAI": "TaxAI",
        "TAXAI": "TAXAI",
        
        # Contextos específicos
        "dados tributários": "dados tributários",
        "documentos tributários": "documentos tributários", 
        "informação tributária": "informação tributária",
        "consulta tributária": "consulta tributária",
        "análise tributária": "análise tributária",
        "Análise tributária": "Análise tributária",
        "base de dados tributários": "base de dados tributários",
        "especialistas tributários": "especialistas tributários",
        "SaaS tributário": "SaaS tributário",
        "experiência em SaaS tributário": "experiência em SaaS tributário",
        "Consultoria tributária": "Consultoria tributária",
        "consultoria tributária": "consultoria tributária",
        
        # Comentários e logs
        "# TaxAI - Inteligência Artificial Tributária": "# TaxAI - Inteligência Artificial Tributária",
        "TAXAI TOTALMENTE OPERACIONAL": "TAXAI TOTALMENTE OPERACIONAL",
        "COLETA MASSIVA DE DADOS TRIBUTÁRIOS": "COLETA MASSIVA DE DADOS TRIBUTÁRIOS",
        "processamento de documentos tributários": "processamento de documentos tributários",
        "categorias tributárias": "categorias tributárias",
        
        # URLs e identificadores
        "taxai": "taxai",
        "tributaria": "tributaria",
        
        # Descrições comerciais
        "contadores e tributaristas": "contadores e tributaristas",
        "contadores": "contadores",
        "escritórios de contabilidade": "escritórios de contabilidade"
    }

def corrigir_arquivo_completo(caminho_arquivo, mapeamento):
    """Corrige a nomenclatura em um arquivo específico de forma mais abrangente"""
    print(f"🔧 Corrigindo: {caminho_arquivo}")
    
    try:
        # Ler arquivo
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        conteudo_original = conteudo
        alteracoes = 0
        
        # Aplicar substituições
        for termo_antigo, termo_novo in mapeamento.items():
            if termo_antigo in conteudo:
                ocorrencias = conteudo.count(termo_antigo)
                conteudo = conteudo.replace(termo_antigo, termo_novo)
                alteracoes += ocorrencias
                if ocorrencias > 0:
                    print(f"   📝 '{termo_antigo}' → '{termo_novo}' ({ocorrencias}x)")
        
        # Salvar se houve alterações
        if conteudo != conteudo_original:
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(conteudo)
            print(f"   ✅ Total: {alteracoes} alterações aplicadas")
            return True, alteracoes
        else:
            print(f"   ℹ️  Nenhuma alteração necessária")
            return False, 0
            
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False, 0

def obter_arquivos_para_corrigir():
    """Obtém lista de todos os arquivos que precisam ser corrigidos"""
    arquivos = []
    
    # Arquivos específicos
    arquivos_especificos = [
        'README.md',
        'requirements.txt', 
        'go_live_status.json',
        'sistema_monitoramento.json',
        'landing_page_vendas.html',
        'interface_web.html'
    ]
    
    for arquivo in arquivos_especificos:
        if os.path.exists(arquivo):
            arquivos.append(arquivo)
    
    # Todos os arquivos .py
    for root, dirs, files in os.walk('.'):
        # Excluir diretórios específicos
        dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__']]
        
        for file in files:
            if file.endswith('.py'):
                caminho_completo = os.path.join(root, file)
                if caminho_completo not in arquivos:
                    arquivos.append(caminho_completo)
    
    return arquivos

def main():
    """Função principal"""
    print("=" * 70)
    print("🔄 CORREÇÃO COMPLETA DE NOMENCLATURA - TAXAI → TAXAI")
    print("=" * 70)
    print(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    mapeamento = criar_mapeamento_completo()
    arquivos = obter_arquivos_para_corrigir()
    
    print(f"📁 Arquivos a serem processados: {len(arquivos)}")
    print()
    
    total_alteracoes = 0
    arquivos_alterados = 0
    
    # Corrigir cada arquivo
    for arquivo in arquivos:
        alterado, num_alteracoes = corrigir_arquivo_completo(arquivo, mapeamento)
        if alterado:
            arquivos_alterados += 1
            total_alteracoes += num_alteracoes
    
    # Resumo
    print("\n" + "=" * 70)
    print("📋 RESUMO DAS CORREÇÕES COMPLETAS")
    print("=" * 70)
    print(f"📝 Arquivos processados: {len(arquivos)}")
    print(f"📝 Arquivos alterados: {arquivos_alterados}")
    print(f"🔄 Total de alterações: {total_alteracoes}")
    
    # Salvar log das correções
    log_correcoes = {
        'timestamp': datetime.now().isoformat(),
        'arquivos_processados': len(arquivos),
        'arquivos_alterados': arquivos_alterados,
        'total_alteracoes': total_alteracoes,
        'mapeamento_aplicado': mapeamento,
        'arquivos_lista': arquivos
    }
    
    with open('log_correcoes_completas.json', 'w', encoding='utf-8') as f:
        import json
        json.dump(log_correcoes, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Log detalhado salvo em: log_correcoes_completas.json")
    print("\n🎉 Correção completa de nomenclatura finalizada!")
    
    return total_alteracoes > 0

if __name__ == "__main__":
    main()
