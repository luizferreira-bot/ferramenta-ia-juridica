#!/usr/bin/env python3
"""
Script de inicialização para produção - TaxAI
Prepara o ambiente e inicia a aplicação
"""

import os
import sys
import logging
from pathlib import Path
import subprocess
import time

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def verificar_variaveis_ambiente():
    """Verifica se as variáveis de ambiente essenciais estão configuradas"""
    variaveis_essenciais = [
        'DATABASE_URL',
        'OPENAI_API_KEY',
        'SECRET_KEY'
    ]
    
    faltando = []
    for var in variaveis_essenciais:
        if not os.getenv(var):
            faltando.append(var)
    
    if faltando:
        logger.error(f"Variáveis de ambiente faltando: {', '.join(faltando)}")
        return False
    
    logger.info("✅ Todas as variáveis de ambiente essenciais estão configuradas")
    return True

def criar_diretorios():
    """Cria diretórios necessários"""
    diretorios = [
        '/app/data',
        '/app/logs',
        '/app/data/chromadb',
        '/app/data/uploads'
    ]
    
    for diretorio in diretorios:
        Path(diretorio).mkdir(parents=True, exist_ok=True)
        logger.info(f"✅ Diretório criado/verificado: {diretorio}")

def verificar_banco_dados():
    """Verifica conexão com banco de dados"""
    try:
        import psycopg2
        from urllib.parse import urlparse
        
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("❌ DATABASE_URL não configurada")
            return False
        
        # Parse da URL do banco
        parsed = urlparse(database_url)
        
        # Tentar conexão
        conn = psycopg2.connect(
            host=parsed.hostname,
            port=parsed.port,
            database=parsed.path[1:],  # Remove '/' inicial
            user=parsed.username,
            password=parsed.password
        )
        conn.close()
        
        logger.info("✅ Conexão com banco de dados verificada")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao conectar com banco de dados: {e}")
        return False

def verificar_redis():
    """Verifica conexão com Redis"""
    try:
        import redis
        from urllib.parse import urlparse
        
        redis_url = os.getenv('REDIS_URL')
        if not redis_url:
            logger.warning("⚠️ REDIS_URL não configurada (opcional)")
            return True
        
        # Parse da URL do Redis
        parsed = urlparse(redis_url)
        
        # Tentar conexão
        r = redis.Redis(
            host=parsed.hostname,
            port=parsed.port,
            password=parsed.password,
            decode_responses=True
        )
        r.ping()
        
        logger.info("✅ Conexão com Redis verificada")
        return True
        
    except Exception as e:
        logger.warning(f"⚠️ Redis não disponível: {e}")
        return True  # Redis é opcional

def verificar_openai():
    """Verifica API da OpenAI"""
    try:
        import openai
        
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            logger.error("❌ OPENAI_API_KEY não configurada")
            return False
        
        # Configurar cliente
        client = openai.OpenAI(api_key=api_key)
        
        # Teste simples
        response = client.models.list()
        
        logger.info("✅ API OpenAI verificada")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao verificar API OpenAI: {e}")
        return False

def inicializar_chromadb():
    """Inicializa ChromaDB"""
    try:
        import chromadb
        
        chroma_path = os.getenv('CHROMADB_PATH', '/app/data/chromadb')
        
        # Criar cliente ChromaDB
        client = chromadb.PersistentClient(path=chroma_path)
        
        # Verificar/criar coleção
        collection_name = os.getenv('CHROMADB_COLLECTION', 'taxai_documents')
        try:
            collection = client.get_collection(collection_name)
            logger.info(f"✅ Coleção ChromaDB '{collection_name}' encontrada")
        except:
            collection = client.create_collection(collection_name)
            logger.info(f"✅ Coleção ChromaDB '{collection_name}' criada")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar ChromaDB: {e}")
        return False

def baixar_modelos_spacy():
    """Baixa modelos do spaCy se necessário"""
    try:
        import spacy
        
        # Tentar carregar modelo português
        try:
            nlp = spacy.load("pt_core_news_sm")
            logger.info("✅ Modelo spaCy português já disponível")
        except OSError:
            logger.info("📥 Baixando modelo spaCy português...")
            subprocess.run([
                sys.executable, "-m", "spacy", "download", "pt_core_news_sm"
            ], check=True)
            logger.info("✅ Modelo spaCy português baixado")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao configurar spaCy: {e}")
        return False

def executar_verificacoes():
    """Executa todas as verificações de inicialização"""
    logger.info("🚀 Iniciando verificações de produção...")
    
    verificacoes = [
        ("Variáveis de ambiente", verificar_variaveis_ambiente),
        ("Diretórios", criar_diretorios),
        ("Banco de dados", verificar_banco_dados),
        ("Redis", verificar_redis),
        ("OpenAI API", verificar_openai),
        ("ChromaDB", inicializar_chromadb),
        ("Modelos spaCy", baixar_modelos_spacy)
    ]
    
    sucesso = True
    for nome, funcao in verificacoes:
        logger.info(f"🔍 Verificando: {nome}")
        try:
            if not funcao():
                sucesso = False
                logger.error(f"❌ Falha na verificação: {nome}")
        except Exception as e:
            sucesso = False
            logger.error(f"❌ Erro na verificação {nome}: {e}")
    
    return sucesso

def iniciar_aplicacao():
    """Inicia a aplicação FastAPI"""
    logger.info("🚀 Iniciando aplicação TaxAI...")
    
    # Configurações do servidor
    host = os.getenv('API_HOST', '0.0.0.0')
    port = int(os.getenv('PORT', os.getenv('API_PORT', '8080')))
    workers = int(os.getenv('API_WORKERS', '2'))
    
    # Comando uvicorn
    cmd = [
        'uvicorn',
        'api_taxai:app',
        '--host', host,
        '--port', str(port),
        '--workers', str(workers),
        '--log-level', 'info',
        '--access-log'
    ]
    
    logger.info(f"🌐 Servidor será iniciado em http://{host}:{port}")
    logger.info(f"👥 Workers: {workers}")
    
    # Executar servidor
    subprocess.run(cmd)

def main():
    """Função principal"""
    logger.info("=" * 60)
    logger.info("🏥 TAXAI - INICIALIZAÇÃO DE PRODUÇÃO")
    logger.info("=" * 60)
    
    # Executar verificações
    if not executar_verificacoes():
        logger.error("❌ Falha nas verificações de inicialização")
        sys.exit(1)
    
    logger.info("✅ Todas as verificações passaram!")
    logger.info("🚀 Iniciando aplicação...")
    
    # Aguardar um momento
    time.sleep(2)
    
    # Iniciar aplicação
    iniciar_aplicacao()

if __name__ == "__main__":
    main()
