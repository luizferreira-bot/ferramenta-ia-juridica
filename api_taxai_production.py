#!/usr/bin/env python3
"""
API REST para TaxAI - Inteligência Artificial Tributária (Produção)
Versão otimizada para deploy em Railway
"""

import os
import logging
from fastapi import FastAPI, HTTPException, Query, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sqlite3
import json
from datetime import datetime, date
import uvicorn
from contextlib import asynccontextmanager
import asyncio
import time

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Importar sistema de busca com tratamento de erro
try:
    from sistema_busca_avancada import SistemaBuscaAvancada
    sistema_busca = SistemaBuscaAvancada()
    logger.info("✅ Sistema de busca inicializado")
except Exception as e:
    logger.error(f"❌ Erro ao inicializar sistema de busca: {e}")
    sistema_busca = None

# Modelos Pydantic
class DocumentoResponse(BaseModel):
    id: int
    titulo: str
    tipo_documento: str
    numero: Optional[str]
    ano: Optional[int]
    fonte: str
    orgao_emissor: Optional[str]
    data_publicacao: str
    categoria: str
    url_original: Optional[str]
    relevancia: Optional[float]

class ChunkResponse(BaseModel):
    documento_id: int
    chunk_numero: int
    chunk_texto: str
    documento_titulo: str
    tipo_documento: str
    fonte: str
    categoria: str
    relevancia: float

class BuscaAvancadaRequest(BaseModel):
    termo: Optional[str] = None
    tipo_documento: Optional[str] = None
    fonte: Optional[str] = None
    categoria: Optional[str] = None
    data_inicio: Optional[str] = None
    data_fim: Optional[str] = None
    numero: Optional[str] = None
    ano: Optional[int] = None
    limite: Optional[int] = 50

class BuscaNaturalRequest(BaseModel):
    pergunta: str

class BuscaNaturalResponse(BaseModel):
    pergunta: str
    palavras_chave: List[str]
    tipo_consulta: str
    chunks_encontrados: int
    chunks_relevantes: List[ChunkResponse]
    resposta_estruturada: Dict[str, Any]

class EstatisticasResponse(BaseModel):
    total_documentos: int
    total_chunks: int
    documentos_por_fonte: Dict[str, int]
    documentos_por_tipo: Dict[str, int]
    documentos_por_categoria: Dict[str, int]
    documentos_por_ano: Dict[str, int]
    data_atualizacao: str

# Contexto de inicialização
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 Iniciando TaxAI API...")
    
    # Verificar variáveis de ambiente
    required_vars = ['DATABASE_URL', 'OPENAI_API_KEY']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.warning(f"⚠️ Variáveis de ambiente faltando: {missing_vars}")
    else:
        logger.info("✅ Variáveis de ambiente configuradas")
    
    yield
    
    # Shutdown
    logger.info("🛑 Encerrando TaxAI API...")

# Inicializar FastAPI
app = FastAPI(
    title="TaxAI API",
    description="API para busca e consulta de documentos tributários com IA",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if os.getenv("ENVIRONMENT") != "production" else None,
    redoc_url="/redoc" if os.getenv("ENVIRONMENT") != "production" else None
)

# Middleware de segurança
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["*"]  # Configurar domínios específicos em produção
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configurar origens específicas em produção
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Middleware de rate limiting simples
request_counts = {}
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host
    current_time = time.time()
    
    # Limpar contadores antigos
    request_counts[client_ip] = [
        timestamp for timestamp in request_counts.get(client_ip, [])
        if current_time - timestamp < 60
    ]
    
    # Verificar limite
    if len(request_counts.get(client_ip, [])) >= RATE_LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"}
        )
    
    # Adicionar timestamp atual
    if client_ip not in request_counts:
        request_counts[client_ip] = []
    request_counts[client_ip].append(current_time)
    
    response = await call_next(request)
    return response

# Dependency para verificar se a base existe
def verificar_base_dados():
    if not sistema_busca:
        raise HTTPException(
            status_code=503, 
            detail="Sistema de busca não inicializado"
        )
    
    try:
        conn = sqlite3.connect(sistema_busca.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM documentos")
        total = cursor.fetchone()[0]
        conn.close()
        
        if total == 0:
            raise HTTPException(
                status_code=503, 
                detail="Base de dados vazia. Execute a coleta primeiro."
            )
        
        return total
    except sqlite3.Error as e:
        logger.error(f"Erro na base de dados: {e}")
        raise HTTPException(
            status_code=503, 
            detail="Base de dados não encontrada. Execute a coleta primeiro."
        )

# Endpoints

@app.get("/", summary="Informações da API")
async def root():
    """Endpoint raiz com informações da API"""
    return {
        "nome": "TaxAI API",
        "versao": "1.0.0",
        "descricao": "API para busca e consulta de documentos tributários com IA",
        "status": "online",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "busca_simples": "/busca/simples",
            "busca_chunks": "/busca/chunks", 
            "busca_avancada": "/busca/avancada",
            "busca_natural": "/busca/natural",
            "estatisticas": "/estatisticas",
            "documento": "/documento/{id}",
            "saude": "/health"
        }
    }

@app.get("/health", summary="Status da API")
async def health_check():
    """Verifica o status da API e da base de dados"""
    try:
        # Verificar sistema de busca
        if not sistema_busca:
            return {
                "status": "unhealthy",
                "timestamp": datetime.now().isoformat(),
                "erro": "Sistema de busca não inicializado"
            }
        
        # Verificar base de dados
        total_docs = verificar_base_dados()
        
        # Verificar variáveis de ambiente
        env_status = {
            "DATABASE_URL": bool(os.getenv("DATABASE_URL")),
            "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY")),
            "REDIS_URL": bool(os.getenv("REDIS_URL"))
        }
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "base_dados": {
                "status": "conectada",
                "total_documentos": total_docs
            },
            "ambiente": env_status,
            "sistema_busca": "ativo"
        }
    except HTTPException as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "erro": e.detail
        }
    except Exception as e:
        logger.error(f"Erro no health check: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "erro": str(e)
        }

@app.get("/estatisticas", response_model=EstatisticasResponse, summary="Estatísticas da base")
async def obter_estatisticas(total_docs: int = Depends(verificar_base_dados)):
    """Obtém estatísticas gerais da base de dados"""
    try:
        stats = sistema_busca.obter_estatisticas_base()
        return EstatisticasResponse(**stats)
    except Exception as e:
        logger.error(f"Erro ao obter estatísticas: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/busca/simples", response_model=List[DocumentoResponse], summary="Busca textual simples")
async def busca_simples(
    termo: str = Query(..., description="Termo de busca"),
    limite: int = Query(10, ge=1, le=100, description="Limite de resultados"),
    _: int = Depends(verificar_base_dados)
):
    """Busca textual simples por termo"""
    try:
        resultados = sistema_busca.busca_textual_simples(termo, limite)
        return [DocumentoResponse(**doc) for doc in resultados]
    except Exception as e:
        logger.error(f"Erro na busca simples: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/busca/chunks", response_model=List[ChunkResponse], summary="Busca em fragmentos")
async def busca_chunks(
    termo: str = Query(..., description="Termo de busca"),
    limite: int = Query(10, ge=1, le=100, description="Limite de resultados"),
    _: int = Depends(verificar_base_dados)
):
    """Busca em fragmentos (chunks) de documentos"""
    try:
        resultados = sistema_busca.busca_por_chunks(termo, limite)
        return [ChunkResponse(**chunk) for chunk in resultados]
    except Exception as e:
        logger.error(f"Erro na busca por chunks: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.post("/busca/avancada", response_model=List[DocumentoResponse], summary="Busca avançada")
async def busca_avancada(
    filtros: BuscaAvancadaRequest,
    _: int = Depends(verificar_base_dados)
):
    """Busca avançada com múltiplos filtros"""
    try:
        filtros_dict = filtros.dict(exclude_none=True)
        resultados = sistema_busca.busca_avancada(filtros_dict)
        return [DocumentoResponse(**doc) for doc in resultados]
    except Exception as e:
        logger.error(f"Erro na busca avançada: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.post("/busca/natural", response_model=BuscaNaturalResponse, summary="Busca por linguagem natural")
async def busca_natural(
    request: BuscaNaturalRequest,
    _: int = Depends(verificar_base_dados)
):
    """Busca por linguagem natural com IA"""
    try:
        resultado = sistema_busca.busca_por_linguagem_natural(request.pergunta)
        
        # Converter chunks para o modelo de resposta
        chunks_response = [
            ChunkResponse(**chunk) for chunk in resultado['chunks_relevantes']
        ]
        
        return BuscaNaturalResponse(
            pergunta=resultado['pergunta'],
            palavras_chave=resultado['palavras_chave'],
            tipo_consulta=resultado['tipo_consulta'],
            chunks_encontrados=resultado['chunks_encontrados'],
            chunks_relevantes=chunks_response,
            resposta_estruturada=resultado['resposta_estruturada']
        )
    except Exception as e:
        logger.error(f"Erro na busca natural: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

# Endpoint de métricas para monitoramento
@app.get("/metrics", summary="Métricas da aplicação")
async def metrics():
    """Endpoint para métricas de monitoramento"""
    if os.getenv("ENABLE_METRICS", "false").lower() != "true":
        raise HTTPException(status_code=404, detail="Métricas desabilitadas")
    
    try:
        import psutil
        
        # Métricas do sistema
        cpu_percent = psutil.cpu_percent()
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Métricas da aplicação
        total_requests = sum(len(timestamps) for timestamps in request_counts.values())
        
        return {
            "sistema": {
                "cpu_percent": cpu_percent,
                "memoria_percent": memory.percent,
                "memoria_disponivel_gb": round(memory.available / (1024**3), 2),
                "disco_percent": disk.percent,
                "disco_livre_gb": round(disk.free / (1024**3), 2)
            },
            "aplicacao": {
                "total_requests": total_requests,
                "clientes_ativos": len(request_counts),
                "timestamp": datetime.now().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Erro ao obter métricas: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

# Handler de erro global
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Erro não tratado: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno do servidor"}
    )

# Função para executar o servidor
def executar_servidor(host="0.0.0.0", port=8080):
    """Executa o servidor da API"""
    logger.info(f"🚀 Iniciando TaxAI API em http://{host}:{port}")
    logger.info(f"📖 Documentação disponível em http://{host}:{port}/docs")
    logger.info(f"🔍 Teste a API em http://{host}:{port}/health")
    
    uvicorn.run(
        app, 
        host=host, 
        port=port, 
        log_level="info",
        access_log=True
    )

if __name__ == "__main__":
    # Usar porta do ambiente ou padrão
    port = int(os.getenv("PORT", "8080"))
    executar_servidor(port=port)
