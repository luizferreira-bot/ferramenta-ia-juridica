#!/usr/bin/env python3
"""
Script de inicialização do projeto Ferramenta IA Jurídica
Cria a estrutura inicial do banco de dados e testa as conexões
"""

import os
import sys
import psycopg2
import requests
import time
from datetime import datetime

def log_message(message):
    """Log com timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")

def wait_for_service(host, port, service_name, max_attempts=30):
    """Aguarda um serviço ficar disponível"""
    log_message(f"Aguardando {service_name} em {host}:{port}...")
    
    for attempt in range(max_attempts):
        try:
            if service_name == "PostgreSQL":
                # Tenta conectar ao PostgreSQL
                conn = psycopg2.connect(
                    host=host,
                    port=port,
                    database="postgres",
                    user="postgres",
                    password="JuridicoIA2025!"
                )
                conn.close()
                log_message(f"✅ {service_name} está disponível!")
                return True
            elif service_name == "ChromaDB":
                # Testa endpoint do ChromaDB
                response = requests.get(f"http://{host}:{port}/api/v1/heartbeat", timeout=5)
                if response.status_code == 200:
                    log_message(f"✅ {service_name} está disponível!")
                    return True
        except Exception as e:
            log_message(f"Tentativa {attempt + 1}/{max_attempts} - {service_name} não disponível: {str(e)}")
            time.sleep(10)
    
    log_message(f"❌ {service_name} não ficou disponível após {max_attempts} tentativas")
    return False

def create_database_schema(db_config):
    """Cria o schema inicial do banco de dados"""
    log_message("Criando schema do banco de dados...")
    
    try:
        # Conectar ao PostgreSQL
        conn = psycopg2.connect(**db_config)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Criar database se não existir
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'juridico_db'")
        if not cursor.fetchone():
            cursor.execute("CREATE DATABASE juridico_db")
            log_message("✅ Database 'juridico_db' criado")
        
        cursor.close()
        conn.close()
        
        # Conectar ao database específico
        db_config['database'] = 'juridico_db'
        conn = psycopg2.connect(**db_config)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Criar extensões
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        log_message("✅ Extensão vector criada")
        
        # Criar tabelas
        schema_sql = """
        -- Tabela principal de documentos
        CREATE TABLE IF NOT EXISTS documentos (
            id SERIAL PRIMARY KEY,
            titulo VARCHAR(500) NOT NULL,
            tipo_documento VARCHAR(50) NOT NULL,
            numero VARCHAR(50),
            ano INTEGER,
            fonte VARCHAR(100) NOT NULL,
            orgao_emissor VARCHAR(200),
            data_publicacao DATE NOT NULL,
            data_vigencia_inicio DATE,
            data_vigencia_fim DATE,
            status_vigencia VARCHAR(20) DEFAULT 'vigente',
            url_original TEXT,
            hash_conteudo VARCHAR(64) UNIQUE,
            conteudo_completo TEXT,
            resumo TEXT,
            palavras_chave TEXT[],
            created_at TIMESTAMP DEFAULT NOW(),
            updated_at TIMESTAMP DEFAULT NOW()
        );

        -- Hierarquia de categorias jurídicas
        CREATE TABLE IF NOT EXISTS categorias (
            id SERIAL PRIMARY KEY,
            nome VARCHAR(100) NOT NULL,
            codigo VARCHAR(20) UNIQUE,
            categoria_pai_id INTEGER REFERENCES categorias(id),
            nivel INTEGER NOT NULL,
            descricao TEXT,
            ativa BOOLEAN DEFAULT true
        );

        -- Relacionamento documentos-categorias
        CREATE TABLE IF NOT EXISTS documento_categorias (
            documento_id INTEGER REFERENCES documentos(id),
            categoria_id INTEGER REFERENCES categorias(id),
            relevancia DECIMAL(3,2) DEFAULT 1.0,
            PRIMARY KEY (documento_id, categoria_id)
        );

        -- Fragmentos de texto para busca semântica
        CREATE TABLE IF NOT EXISTS conteudo_chunks (
            id SERIAL PRIMARY KEY,
            documento_id INTEGER REFERENCES documentos(id),
            chunk_numero INTEGER NOT NULL,
            chunk_texto TEXT NOT NULL,
            chunk_tamanho INTEGER,
            embedding_id VARCHAR(50) UNIQUE,
            secao VARCHAR(100),
            importancia DECIMAL(3,2) DEFAULT 1.0,
            created_at TIMESTAMP DEFAULT NOW()
        );

        -- Jurisprudência e decisões
        CREATE TABLE IF NOT EXISTS jurisprudencia (
            id SERIAL PRIMARY KEY,
            tribunal VARCHAR(50) NOT NULL,
            numero_processo VARCHAR(50) NOT NULL,
            classe_processual VARCHAR(50),
            relator VARCHAR(200),
            data_julgamento DATE,
            data_publicacao DATE,
            ementa TEXT,
            decisao TEXT,
            votacao VARCHAR(50),
            status VARCHAR(20) DEFAULT 'definitivo',
            url_original TEXT,
            created_at TIMESTAMP DEFAULT NOW()
        );

        -- Histórico de alterações legislativas
        CREATE TABLE IF NOT EXISTS alteracoes_legislativas (
            id SERIAL PRIMARY KEY,
            documento_original_id INTEGER REFERENCES documentos(id),
            documento_alterador_id INTEGER REFERENCES documentos(id),
            tipo_alteracao VARCHAR(50),
            artigos_afetados TEXT[],
            descricao_alteracao TEXT,
            data_alteracao DATE,
            created_at TIMESTAMP DEFAULT NOW()
        );

        -- Log de atualizações
        CREATE TABLE IF NOT EXISTS log_atualizacoes (
            id SERIAL PRIMARY KEY,
            fonte VARCHAR(100),
            tipo_operacao VARCHAR(20),
            documentos_processados INTEGER,
            documentos_novos INTEGER,
            documentos_atualizados INTEGER,
            erros_encontrados INTEGER,
            tempo_processamento INTERVAL,
            detalhes JSONB,
            created_at TIMESTAMP DEFAULT NOW()
        );
        """
        
        cursor.execute(schema_sql)
        log_message("✅ Schema do banco criado com sucesso")
        
        # Criar índices
        indices_sql = """
        CREATE INDEX IF NOT EXISTS idx_documentos_tipo_data ON documentos(tipo_documento, data_publicacao DESC);
        CREATE INDEX IF NOT EXISTS idx_documentos_vigencia ON documentos(status_vigencia, data_vigencia_fim);
        CREATE INDEX IF NOT EXISTS idx_documentos_fonte ON documentos(fonte, data_publicacao DESC);
        CREATE INDEX IF NOT EXISTS idx_documentos_hash ON documentos(hash_conteudo);
        CREATE INDEX IF NOT EXISTS idx_chunks_documento ON conteudo_chunks(documento_id, chunk_numero);
        CREATE INDEX IF NOT EXISTS idx_jurisprudencia_tribunal ON jurisprudencia(tribunal, data_julgamento DESC);
        """
        
        cursor.execute(indices_sql)
        log_message("✅ Índices criados com sucesso")
        
        # Inserir categorias iniciais
        categorias_iniciais = """
        INSERT INTO categorias (nome, codigo, nivel, descricao) VALUES
        ('Tributário', 'TRIB', 1, 'Direito Tributário'),
        ('Trabalhista', 'TRAB', 1, 'Direito Trabalhista'),
        ('Previdenciário', 'PREV', 1, 'Direito Previdenciário'),
        ('Civil', 'CIVIL', 1, 'Direito Civil'),
        ('Comercial', 'COMER', 1, 'Direito Comercial')
        ON CONFLICT (codigo) DO NOTHING;
        
        INSERT INTO categorias (nome, codigo, categoria_pai_id, nivel, descricao) VALUES
        ('ICMS', 'TRIB_ICMS', 1, 2, 'Imposto sobre Circulação de Mercadorias e Serviços'),
        ('IPI', 'TRIB_IPI', 1, 2, 'Imposto sobre Produtos Industrializados'),
        ('IRPF', 'TRIB_IRPF', 1, 2, 'Imposto de Renda Pessoa Física'),
        ('IRPJ', 'TRIB_IRPJ', 1, 2, 'Imposto de Renda Pessoa Jurídica'),
        ('CLT', 'TRAB_CLT', 2, 2, 'Consolidação das Leis do Trabalho')
        ON CONFLICT (codigo) DO NOTHING;
        """
        
        cursor.execute(categorias_iniciais)
        log_message("✅ Categorias iniciais inseridas")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        log_message(f"❌ Erro ao criar schema: {str(e)}")
        return False

def test_chromadb_connection(host, port):
    """Testa conexão com ChromaDB"""
    log_message("Testando conexão com ChromaDB...")
    
    try:
        import chromadb
        
        # Conectar ao ChromaDB
        client = chromadb.HttpClient(host=host, port=port)
        
        # Criar uma coleção de teste
        collection = client.get_or_create_collection(name="test_collection")
        
        # Adicionar um documento de teste
        collection.add(
            documents=["Este é um documento de teste para validar a conexão com ChromaDB"],
            metadatas=[{"source": "test"}],
            ids=["test_doc_1"]
        )
        
        # Fazer uma busca de teste
        results = collection.query(
            query_texts=["documento teste"],
            n_results=1
        )
        
        if results['documents']:
            log_message("✅ ChromaDB funcionando corretamente")
            
            # Limpar dados de teste
            collection.delete(ids=["test_doc_1"])
            return True
        else:
            log_message("❌ ChromaDB não retornou resultados esperados")
            return False
            
    except Exception as e:
        log_message(f"❌ Erro ao testar ChromaDB: {str(e)}")
        return False

def main():
    """Função principal"""
    log_message("🚀 Iniciando setup do projeto Ferramenta IA Jurídica")
    
    # Configurações (serão obtidas das variáveis de ambiente ou Terraform outputs)
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', 5432)),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'JuridicoIA2025!'),
        'database': 'postgres'
    }
    
    chroma_host = os.getenv('CHROMA_HOST', 'localhost')
    chroma_port = int(os.getenv('CHROMA_PORT', 8000))
    
    # Aguardar serviços ficarem disponíveis
    if not wait_for_service(db_config['host'], db_config['port'], "PostgreSQL"):
        log_message("❌ PostgreSQL não está disponível. Abortando...")
        sys.exit(1)
    
    if not wait_for_service(chroma_host, chroma_port, "ChromaDB"):
        log_message("❌ ChromaDB não está disponível. Abortando...")
        sys.exit(1)
    
    # Criar schema do banco
    if not create_database_schema(db_config):
        log_message("❌ Falha ao criar schema do banco. Abortando...")
        sys.exit(1)
    
    # Testar ChromaDB
    if not test_chromadb_connection(chroma_host, chroma_port):
        log_message("❌ Falha ao testar ChromaDB. Abortando...")
        sys.exit(1)
    
    log_message("🎉 Setup concluído com sucesso!")
    log_message("📊 Próximos passos:")
    log_message("   1. Configurar credenciais da OpenAI")
    log_message("   2. Executar o primeiro scraper do DOU")
    log_message("   3. Testar a API de busca")

if __name__ == "__main__":
    main()
