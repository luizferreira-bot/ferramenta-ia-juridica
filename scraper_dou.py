#!/usr/bin/env python3
"""
Scraper para o Diário Oficial da União (DOU)
Coleta publicações diárias e processa para o banco de dados
"""

import os
import sys
import requests
import hashlib
import psycopg2
import chromadb
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from sentence_transformers import SentenceTransformer
import re
import time
import json

class ScraperDOU:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Configurações do banco
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 5432)),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'JuridicoIA2025!'),
            'database': 'juridico_db'
        }
        
        # Configurações do ChromaDB
        self.chroma_host = os.getenv('CHROMA_HOST', 'localhost')
        self.chroma_port = int(os.getenv('CHROMA_PORT', 8000))
        
        # Modelo para embeddings
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Estatísticas
        self.stats = {
            'documentos_processados': 0,
            'documentos_novos': 0,
            'documentos_atualizados': 0,
            'erros': 0
        }
    
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def conectar_banco(self):
        """Conecta ao banco PostgreSQL"""
        try:
            conn = psycopg2.connect(**self.db_config)
            return conn
        except Exception as e:
            self.log_message(f"❌ Erro ao conectar ao banco: {str(e)}")
            return None
    
    def conectar_chromadb(self):
        """Conecta ao ChromaDB"""
        try:
            client = chromadb.HttpClient(host=self.chroma_host, port=self.chroma_port)
            collection = client.get_or_create_collection(
                name="documentos_juridicos",
                metadata={"description": "Documentos jurídicos para busca semântica"}
            )
            return client, collection
        except Exception as e:
            self.log_message(f"❌ Erro ao conectar ao ChromaDB: {str(e)}")
            return None, None
    
    def calcular_hash(self, conteudo):
        """Calcula hash MD5 do conteúdo"""
        return hashlib.md5(conteudo.encode('utf-8')).hexdigest()
    
    def identificar_tipo_documento(self, titulo, conteudo):
        """Identifica o tipo de documento baseado no título e conteúdo"""
        titulo_lower = titulo.lower()
        conteudo_lower = conteudo.lower()
        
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
        elif any(palavra in titulo_lower for palavra in ['ato declaratório']):
            return 'ato_declaratorio'
        else:
            return 'outros'
    
    def extrair_numero_ano(self, titulo):
        """Extrai número e ano do documento"""
        # Padrões comuns: "Lei nº 12.345, de 2023", "Decreto n° 1.234/2023"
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
    
    def categorizar_documento(self, titulo, conteudo):
        """Categoriza automaticamente o documento"""
        texto_completo = f"{titulo} {conteudo}".lower()
        categorias = []
        
        # Mapeamento de palavras-chave para categorias
        palavras_categorias = {
            'tributario': ['tributo', 'imposto', 'taxa', 'contribuição', 'icms', 'ipi', 'irpf', 'irpj', 'cofins', 'pis', 'csll'],
            'trabalhista': ['trabalho', 'emprego', 'salário', 'férias', 'rescisão', 'clt', 'fgts', 'inss'],
            'previdenciario': ['previdência', 'aposentadoria', 'pensão', 'benefício'],
            'civil': ['civil', 'contrato', 'propriedade', 'família'],
            'comercial': ['empresa', 'sociedade', 'comercial', 'mercantil']
        }
        
        for categoria, palavras in palavras_categorias.items():
            score = sum(1 for palavra in palavras if palavra in texto_completo)
            if score > 0:
                categorias.append((categoria, score / len(palavras)))
        
        # Retorna a categoria com maior score
        if categorias:
            return max(categorias, key=lambda x: x[1])[0]
        return 'outros'
    
    def fragmentar_texto(self, texto, max_tokens=500):
        """Fragmenta texto em chunks menores"""
        # Dividir por parágrafos primeiro
        paragrafos = texto.split('\n\n')
        chunks = []
        chunk_atual = ""
        
        for paragrafo in paragrafos:
            # Estimativa simples: ~4 caracteres por token
            if len(chunk_atual) + len(paragrafo) < max_tokens * 4:
                chunk_atual += paragrafo + "\n\n"
            else:
                if chunk_atual.strip():
                    chunks.append(chunk_atual.strip())
                chunk_atual = paragrafo + "\n\n"
        
        if chunk_atual.strip():
            chunks.append(chunk_atual.strip())
        
        return chunks
    
    def buscar_publicacoes_dou(self, data=None):
        """Busca publicações do DOU para uma data específica"""
        if data is None:
            data = datetime.now().date()
        
        self.log_message(f"🔍 Buscando publicações do DOU para {data.strftime('%d/%m/%Y')}")
        
        # URL do DOU
        url_base = "https://www.in.gov.br/consulta/-/buscar/dou"
        
        params = {
            'q': '*',
            'exactDate': data.strftime('%d-%m-%Y'),
            'sortType': '0',
            'delta': '20'
        }
        
        try:
            response = self.session.get(url_base, params=params, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Encontrar links para documentos
            documentos = []
            links = soup.find_all('a', href=True)
            
            for link in links:
                href = link.get('href')
                if href and '/web/dou/' in href and '/materia/' in href:
                    titulo = link.get_text(strip=True)
                    if titulo and len(titulo) > 10:  # Filtrar títulos muito curtos
                        documentos.append({
                            'titulo': titulo,
                            'url': href if href.startswith('http') else f"https://www.in.gov.br{href}",
                            'data_publicacao': data
                        })
            
            self.log_message(f"📄 Encontrados {len(documentos)} documentos")
            return documentos
            
        except Exception as e:
            self.log_message(f"❌ Erro ao buscar publicações: {str(e)}")
            return []
    
    def processar_documento(self, doc_info):
        """Processa um documento individual"""
        try:
            self.log_message(f"📖 Processando: {doc_info['titulo'][:100]}...")
            
            # Baixar conteúdo do documento
            response = self.session.get(doc_info['url'], timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extrair conteúdo principal
            conteudo_elem = soup.find('div', class_='texto-dou') or soup.find('div', class_='conteudo')
            if not conteudo_elem:
                # Fallback: pegar todo o texto da página
                conteudo_elem = soup.find('body')
            
            if not conteudo_elem:
                self.log_message(f"⚠️ Não foi possível extrair conteúdo de {doc_info['url']}")
                return None
            
            conteudo = conteudo_elem.get_text(separator='\n', strip=True)
            
            # Limpar conteúdo
            conteudo = re.sub(r'\n\s*\n', '\n\n', conteudo)  # Remover linhas vazias excessivas
            conteudo = re.sub(r'\s+', ' ', conteudo)  # Normalizar espaços
            
            if len(conteudo) < 100:  # Conteúdo muito pequeno
                self.log_message(f"⚠️ Conteúdo muito pequeno para {doc_info['titulo']}")
                return None
            
            # Extrair metadados
            numero, ano = self.extrair_numero_ano(doc_info['titulo'])
            tipo_documento = self.identificar_tipo_documento(doc_info['titulo'], conteudo)
            categoria = self.categorizar_documento(doc_info['titulo'], conteudo)
            
            # Calcular hash
            hash_conteudo = self.calcular_hash(conteudo)
            
            documento = {
                'titulo': doc_info['titulo'],
                'tipo_documento': tipo_documento,
                'numero': numero,
                'ano': ano,
                'fonte': 'DOU',
                'data_publicacao': doc_info['data_publicacao'],
                'url_original': doc_info['url'],
                'conteudo_completo': conteudo,
                'hash_conteudo': hash_conteudo,
                'categoria': categoria
            }
            
            self.stats['documentos_processados'] += 1
            return documento
            
        except Exception as e:
            self.log_message(f"❌ Erro ao processar documento {doc_info['url']}: {str(e)}")
            self.stats['erros'] += 1
            return None
    
    def salvar_documento(self, documento):
        """Salva documento no banco PostgreSQL"""
        conn = self.conectar_banco()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            
            # Verificar se documento já existe
            cursor.execute(
                "SELECT id FROM documentos WHERE hash_conteudo = %s",
                (documento['hash_conteudo'],)
            )
            
            if cursor.fetchone():
                self.log_message(f"📋 Documento já existe: {documento['titulo'][:50]}...")
                cursor.close()
                conn.close()
                return None
            
            # Inserir documento
            insert_sql = """
            INSERT INTO documentos (
                titulo, tipo_documento, numero, ano, fonte, data_publicacao,
                url_original, conteudo_completo, hash_conteudo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """
            
            cursor.execute(insert_sql, (
                documento['titulo'],
                documento['tipo_documento'],
                documento['numero'],
                documento['ano'],
                documento['fonte'],
                documento['data_publicacao'],
                documento['url_original'],
                documento['conteudo_completo'],
                documento['hash_conteudo']
            ))
            
            doc_id = cursor.fetchone()[0]
            conn.commit()
            
            self.log_message(f"✅ Documento salvo com ID {doc_id}")
            self.stats['documentos_novos'] += 1
            
            cursor.close()
            conn.close()
            
            return doc_id
            
        except Exception as e:
            self.log_message(f"❌ Erro ao salvar documento: {str(e)}")
            conn.rollback()
            cursor.close()
            conn.close()
            return None
    
    def processar_para_chromadb(self, doc_id, documento):
        """Processa documento para busca semântica no ChromaDB"""
        try:
            client, collection = self.conectar_chromadb()
            if not client or not collection:
                return False
            
            # Fragmentar texto
            chunks = self.fragmentar_texto(documento['conteudo_completo'])
            
            # Processar cada chunk
            for i, chunk in enumerate(chunks):
                # Gerar embedding
                embedding = self.embedding_model.encode([chunk])[0].tolist()
                
                # ID único para o chunk
                chunk_id = f"doc_{doc_id}_chunk_{i}"
                
                # Metadados
                metadata = {
                    'documento_id': doc_id,
                    'chunk_numero': i,
                    'tipo_documento': documento['tipo_documento'],
                    'fonte': documento['fonte'],
                    'data_publicacao': documento['data_publicacao'].isoformat(),
                    'categoria': documento.get('categoria', 'outros')
                }
                
                # Adicionar ao ChromaDB
                collection.add(
                    ids=[chunk_id],
                    embeddings=[embedding],
                    documents=[chunk],
                    metadatas=[metadata]
                )
                
                # Salvar referência no PostgreSQL
                conn = self.conectar_banco()
                if conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO conteudo_chunks (
                            documento_id, chunk_numero, chunk_texto, 
                            chunk_tamanho, embedding_id
                        ) VALUES (%s, %s, %s, %s, %s)
                    """, (doc_id, i, chunk, len(chunk), chunk_id))
                    conn.commit()
                    cursor.close()
                    conn.close()
            
            self.log_message(f"🔍 {len(chunks)} chunks processados para busca semântica")
            return True
            
        except Exception as e:
            self.log_message(f"❌ Erro ao processar para ChromaDB: {str(e)}")
            return False
    
    def executar_coleta(self, data=None, max_documentos=50):
        """Executa a coleta completa"""
        inicio = time.time()
        self.log_message("🚀 Iniciando coleta do DOU")
        
        # Buscar publicações
        publicacoes = self.buscar_publicacoes_dou(data)
        
        if not publicacoes:
            self.log_message("❌ Nenhuma publicação encontrada")
            return
        
        # Limitar número de documentos para teste
        publicacoes = publicacoes[:max_documentos]
        
        # Processar cada documento
        for i, pub in enumerate(publicacoes, 1):
            self.log_message(f"📄 Processando {i}/{len(publicacoes)}")
            
            # Processar documento
            documento = self.processar_documento(pub)
            if not documento:
                continue
            
            # Salvar no banco
            doc_id = self.salvar_documento(documento)
            if not doc_id:
                continue
            
            # Processar para busca semântica
            self.processar_para_chromadb(doc_id, documento)
            
            # Pequena pausa para não sobrecarregar o servidor
            time.sleep(1)
        
        # Registrar estatísticas
        tempo_total = time.time() - inicio
        self.registrar_log_atualizacao(tempo_total)
        
        self.log_message("🎉 Coleta concluída!")
        self.log_message(f"📊 Estatísticas:")
        self.log_message(f"   - Documentos processados: {self.stats['documentos_processados']}")
        self.log_message(f"   - Documentos novos: {self.stats['documentos_novos']}")
        self.log_message(f"   - Erros: {self.stats['erros']}")
        self.log_message(f"   - Tempo total: {tempo_total:.2f}s")
    
    def registrar_log_atualizacao(self, tempo_processamento):
        """Registra log da atualização"""
        conn = self.conectar_banco()
        if not conn:
            return
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO log_atualizacoes (
                    fonte, tipo_operacao, documentos_processados,
                    documentos_novos, documentos_atualizados, erros_encontrados,
                    tempo_processamento, detalhes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                'DOU',
                'coleta_diaria',
                self.stats['documentos_processados'],
                self.stats['documentos_novos'],
                self.stats['documentos_atualizados'],
                self.stats['erros'],
                f"{tempo_processamento} seconds",
                json.dumps(self.stats)
            ))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            self.log_message(f"❌ Erro ao registrar log: {str(e)}")

def main():
    """Função principal"""
    scraper = ScraperDOU()
    
    # Verificar argumentos
    if len(sys.argv) > 1:
        try:
            data_str = sys.argv[1]
            data = datetime.strptime(data_str, '%Y-%m-%d').date()
        except ValueError:
            print("Formato de data inválido. Use YYYY-MM-DD")
            sys.exit(1)
    else:
        data = None  # Usar data atual
    
    # Executar coleta
    scraper.executar_coleta(data)

if __name__ == "__main__":
    main()
