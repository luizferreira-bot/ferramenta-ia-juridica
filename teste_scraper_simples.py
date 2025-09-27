#!/usr/bin/env python3
"""
Teste simples do scraper DOU - versão sem dependências pesadas
Demonstra a coleta básica de dados do DOU
"""

import requests
import re
from datetime import datetime
from bs4 import BeautifulSoup
import hashlib
import json

class TesteScraperDOU:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        self.documentos_coletados = []
    
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def calcular_hash(self, conteudo):
        """Calcula hash MD5 do conteúdo"""
        return hashlib.md5(conteudo.encode('utf-8')).hexdigest()
    
    def identificar_tipo_documento(self, titulo):
        """Identifica o tipo de documento baseado no título"""
        titulo_lower = titulo.lower()
        
        if any(palavra in titulo_lower for palavra in ['lei nº', 'lei n°', 'lei federal']):
            return 'lei'
        elif any(palavra in titulo_lower for palavra in ['decreto nº', 'decreto n°']):
            return 'decreto'
        elif any(palavra in titulo_lower for palavra in ['portaria nº', 'portaria n°']):
            return 'portaria'
        elif any(palavra in titulo_lower for palavra in ['instrução normativa', 'in nº', 'in n°']):
            return 'instrucao_normativa'
        elif any(palavra in titulo_lower for palavra in ['resolução nº', 'resolução n°']):
            return 'resolucao'
        elif any(palavra in titulo_lower for palavra in ['medida provisória', 'mp nº', 'mp n°']):
            return 'medida_provisoria'
        else:
            return 'outros'
    
    def extrair_numero_ano(self, titulo):
        """Extrai número e ano do documento"""
        patterns = [
            r'n[º°]\s*(\d+(?:\.\d+)*)[,\s]*de\s*(\d{4})',
            r'n[º°]\s*(\d+(?:\.\d+)*)/(\d{4})',
            r'n[º°]\s*(\d+(?:\.\d+)*)[,\s]*(\d{4})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, titulo, re.IGNORECASE)
            if match:
                numero = match.group(1).replace('.', '')
                ano = int(match.group(2))
                return numero, ano
        
        return None, None
    
    def buscar_publicacoes_dou_simples(self, data=None):
        """Busca publicações do DOU - versão simplificada"""
        if data is None:
            data = datetime.now().date()
        
        self.log_message(f"🔍 Buscando publicações do DOU para {data.strftime('%d/%m/%Y')}")
        
        # URL simplificada do DOU
        url = f"https://www.in.gov.br/consulta/-/buscar/dou?q=*&exactDate={data.strftime('%d-%m-%Y')}&sortType=0"
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse básico do HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar por links que contenham matérias do DOU
            documentos = []
            
            # Procurar por diferentes padrões de links
            for link in soup.find_all('a', href=True):
                href = link.get('href')
                texto = link.get_text(strip=True)
                
                # Filtrar links relevantes
                if (href and texto and 
                    ('/materia/' in href or '/web/dou/' in href) and 
                    len(texto) > 20):
                    
                    # Construir URL completa se necessário
                    if not href.startswith('http'):
                        href = f"https://www.in.gov.br{href}"
                    
                    documentos.append({
                        'titulo': texto[:200],  # Limitar tamanho
                        'url': href,
                        'data_publicacao': data
                    })
            
            # Remover duplicatas baseado na URL
            urls_vistas = set()
            documentos_unicos = []
            for doc in documentos:
                if doc['url'] not in urls_vistas:
                    urls_vistas.add(doc['url'])
                    documentos_unicos.append(doc)
            
            self.log_message(f"📄 Encontrados {len(documentos_unicos)} documentos únicos")
            return documentos_unicos[:10]  # Limitar para teste
            
        except Exception as e:
            self.log_message(f"❌ Erro ao buscar publicações: {str(e)}")
            return []
    
    def processar_documento_simples(self, doc_info):
        """Processa um documento - versão simplificada"""
        try:
            self.log_message(f"📖 Processando: {doc_info['titulo'][:80]}...")
            
            # Tentar baixar o conteúdo
            response = self.session.get(doc_info['url'], timeout=20)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extrair texto principal
            # Tentar diferentes seletores
            conteudo_elem = (
                soup.find('div', class_='texto-dou') or
                soup.find('div', class_='conteudo') or
                soup.find('div', class_='texto') or
                soup.find('main') or
                soup.find('article')
            )
            
            if conteudo_elem:
                conteudo = conteudo_elem.get_text(separator=' ', strip=True)
            else:
                # Fallback: pegar todo o texto
                conteudo = soup.get_text(separator=' ', strip=True)
            
            # Limpar conteúdo
            conteudo = re.sub(r'\s+', ' ', conteudo)
            
            if len(conteudo) < 50:
                self.log_message(f"⚠️ Conteúdo muito pequeno")
                return None
            
            # Extrair metadados
            numero, ano = self.extrair_numero_ano(doc_info['titulo'])
            tipo_documento = self.identificar_tipo_documento(doc_info['titulo'])
            hash_conteudo = self.calcular_hash(conteudo)
            
            documento = {
                'titulo': doc_info['titulo'],
                'tipo_documento': tipo_documento,
                'numero': numero,
                'ano': ano,
                'fonte': 'DOU',
                'data_publicacao': doc_info['data_publicacao'].isoformat(),
                'url_original': doc_info['url'],
                'conteudo_preview': conteudo[:500] + "..." if len(conteudo) > 500 else conteudo,
                'tamanho_conteudo': len(conteudo),
                'hash_conteudo': hash_conteudo
            }
            
            return documento
            
        except Exception as e:
            self.log_message(f"❌ Erro ao processar documento: {str(e)}")
            return None
    
    def executar_teste(self, max_documentos=5):
        """Executa teste de coleta"""
        self.log_message("🚀 Iniciando teste de coleta do DOU")
        
        # Buscar publicações
        publicacoes = self.buscar_publicacoes_dou_simples()
        
        if not publicacoes:
            self.log_message("❌ Nenhuma publicação encontrada")
            return
        
        # Limitar para teste
        publicacoes = publicacoes[:max_documentos]
        
        # Processar documentos
        for i, pub in enumerate(publicacoes, 1):
            self.log_message(f"📄 Processando {i}/{len(publicacoes)}")
            
            documento = self.processar_documento_simples(pub)
            if documento:
                self.documentos_coletados.append(documento)
                self.log_message(f"✅ Documento processado: {documento['tipo_documento']}")
            
            # Pausa entre requisições
            import time
            time.sleep(2)
        
        # Mostrar resultados
        self.mostrar_resultados()
    
    def mostrar_resultados(self):
        """Mostra resultados da coleta"""
        self.log_message("🎉 Teste concluído!")
        self.log_message(f"📊 Documentos coletados: {len(self.documentos_coletados)}")
        
        if self.documentos_coletados:
            self.log_message("\n📋 Resumo dos documentos:")
            
            tipos = {}
            for doc in self.documentos_coletados:
                tipo = doc['tipo_documento']
                tipos[tipo] = tipos.get(tipo, 0) + 1
            
            for tipo, count in tipos.items():
                self.log_message(f"   - {tipo}: {count}")
            
            # Salvar resultados em arquivo
            with open('teste_resultados.json', 'w', encoding='utf-8') as f:
                json.dump(self.documentos_coletados, f, ensure_ascii=False, indent=2, default=str)
            
            self.log_message(f"💾 Resultados salvos em 'teste_resultados.json'")
            
            # Mostrar exemplo de documento
            if self.documentos_coletados:
                exemplo = self.documentos_coletados[0]
                self.log_message(f"\n📄 Exemplo de documento coletado:")
                self.log_message(f"   Título: {exemplo['titulo'][:100]}...")
                self.log_message(f"   Tipo: {exemplo['tipo_documento']}")
                self.log_message(f"   Tamanho: {exemplo['tamanho_conteudo']} caracteres")
                if exemplo['numero'] and exemplo['ano']:
                    self.log_message(f"   Número: {exemplo['numero']}/{exemplo['ano']}")

def main():
    """Função principal"""
    teste = TesteScraperDOU()
    teste.executar_teste()

if __name__ == "__main__":
    main()
