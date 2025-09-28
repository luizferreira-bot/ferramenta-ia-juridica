#!/usr/bin/env python3
"""
Script para corrigir nomenclatura de "IA Jurídica" para "TaxAI" em toda a aplicação
"""

import os
import json
import re
from datetime import datetime

def criar_mapeamento_nomenclatura():
    """Define o mapeamento de termos antigos para novos"""
    return {
        # Textos principais
        "IA Jurídica": "TaxAI",
        "ia-juridica": "taxai",
        "Ferramenta de IA Jurídica": "TaxAI - Inteligência Artificial Tributária",
        "ferramenta-ia-juridica": "taxai-tributaria",
        
        # URLs e domínios
        "https://ia-juridica.com.br": "https://taxai.com.br",
        "https://api.ia-juridica.com.br": "https://api.taxai.com.br",
        "https://docs.ia-juridica.com.br": "https://docs.taxai.com.br",
        
        # Descrições técnicas
        "plataforma de inteligência artificial para profissionais do direito": "plataforma de inteligência artificial tributária para contadores e tributaristas",
        "profissionais do direito e contabilidade": "contadores, tributaristas e profissionais da área fiscal",
        
        # Comentários em código
        "# Ferramenta de IA Jurídica": "# TaxAI - Inteligência Artificial Tributária",
        "Ferramenta IA Jurídica": "TaxAI",
        
        # Nomes de variáveis e funções (mantendo compatibilidade)
        "api_juridica": "api_taxai",
        "juridica": "tributaria"
    }

def corrigir_arquivo(caminho_arquivo, mapeamento):
    """Corrige a nomenclatura em um arquivo específico"""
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
                conteudo = conteudo.replace(termo_antigo, termo_novo)
                alteracoes += conteudo_original.count(termo_antigo)
        
        # Salvar se houve alterações
        if conteudo != conteudo_original:
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(conteudo)
            print(f"   ✅ {alteracoes} alterações aplicadas")
            return True, alteracoes
        else:
            print(f"   ℹ️  Nenhuma alteração necessária")
            return False, 0
            
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False, 0

def corrigir_urls_especiais():
    """Corrige URLs específicas no arquivo go_live_status.json"""
    print("\n🌐 Corrigindo URLs no arquivo de status...")
    
    try:
        with open('go_live_status.json', 'r', encoding='utf-8') as f:
            status = json.load(f)
        
        # Atualizar URLs
        if 'urls_ativas' in status:
            urls_antigas = status['urls_ativas']
            urls_novas = [
                "https://taxai.com.br",
                "https://api.taxai.com.br", 
                "https://docs.taxai.com.br"
            ]
            status['urls_ativas'] = urls_novas
            
            with open('go_live_status.json', 'w', encoding='utf-8') as f:
                json.dump(status, f, indent=2, ensure_ascii=False)
            
            print(f"   ✅ URLs atualizadas: {urls_antigas} → {urls_novas}")
            return True
        
    except Exception as e:
        print(f"   ❌ Erro ao corrigir URLs: {e}")
        return False

def renomear_arquivo_api():
    """Renomeia api_juridica.py para api_taxai.py"""
    print("\n📁 Renomeando arquivo principal da API...")
    
    try:
        if os.path.exists('api_juridica.py'):
            os.rename('api_juridica.py', 'api_taxai.py')
            print("   ✅ api_juridica.py → api_taxai.py")
            return True
        else:
            print("   ℹ️  Arquivo api_juridica.py não encontrado")
            return False
    except Exception as e:
        print(f"   ❌ Erro ao renomear: {e}")
        return False

def main():
    """Função principal"""
    print("=" * 60)
    print("🔄 CORREÇÃO DE NOMENCLATURA - IA JURÍDICA → TAXAI")
    print("=" * 60)
    print(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    mapeamento = criar_mapeamento_nomenclatura()
    
    # Arquivos para corrigir
    arquivos_para_corrigir = [
        'README.md',
        'api_juridica.py',
        'requirements.txt',
        'go_live_status.json',
        'sistema_monitoramento.json',
        'landing_page_vendas.html',
        'interface_web.html'
    ]
    
    total_alteracoes = 0
    arquivos_alterados = 0
    
    # Corrigir cada arquivo
    for arquivo in arquivos_para_corrigir:
        if os.path.exists(arquivo):
            alterado, num_alteracoes = corrigir_arquivo(arquivo, mapeamento)
            if alterado:
                arquivos_alterados += 1
                total_alteracoes += num_alteracoes
        else:
            print(f"⚠️  Arquivo não encontrado: {arquivo}")
    
    # Corrigir URLs especiais
    urls_corrigidas = corrigir_urls_especiais()
    
    # Renomear arquivo da API
    api_renomeada = renomear_arquivo_api()
    
    # Resumo
    print("\n" + "=" * 60)
    print("📋 RESUMO DAS CORREÇÕES")
    print("=" * 60)
    print(f"📝 Arquivos corrigidos: {arquivos_alterados}")
    print(f"🔄 Total de alterações: {total_alteracoes}")
    print(f"🌐 URLs corrigidas: {'Sim' if urls_corrigidas else 'Não'}")
    print(f"📁 API renomeada: {'Sim' if api_renomeada else 'Não'}")
    
    # Salvar log das correções
    log_correcoes = {
        'timestamp': datetime.now().isoformat(),
        'arquivos_corrigidos': arquivos_alterados,
        'total_alteracoes': total_alteracoes,
        'urls_corrigidas': urls_corrigidas,
        'api_renomeada': api_renomeada,
        'mapeamento_aplicado': mapeamento
    }
    
    with open('log_correcoes_nomenclatura.json', 'w', encoding='utf-8') as f:
        json.dump(log_correcoes, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Log salvo em: log_correcoes_nomenclatura.json")
    print("\n🎉 Correção de nomenclatura concluída!")

if __name__ == "__main__":
    main()
