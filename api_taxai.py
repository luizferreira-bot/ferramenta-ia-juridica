#!/usr/bin/env python3
"""
API REST para TaxAI - Inteligência Artificial Tributária
Fornece endpoints para busca e consulta de documentos tributários
"""

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sqlite3
import json
from datetime import datetime, date
import uvicorn
from sistema_busca_avancada import SistemaBuscaAvancada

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

# Inicializar FastAPI
app = FastAPI(
    title="API Jurídica IA",
    description="API para busca e consulta de documentos jurídicos com IA",
    version="1.0.0"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instância do sistema de busca
sistema_busca = SistemaBuscaAvancada()

# Dependency para verificar se a base existe
def verificar_base_dados():
    try:
        conn = sqlite3.connect(sistema_busca.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM documentos")
        total = cursor.fetchone()[0]
        conn.close()
        
        if total == 0:
            raise HTTPException(status_code=503, detail="Base de dados vazia. Execute a coleta primeiro.")
        
        return total
    except sqlite3.Error:
        raise HTTPException(status_code=503, detail="Base de dados não encontrada. Execute a coleta primeiro.")

# Endpoints

@app.get("/", summary="Informações da API")
async def root():
    """Endpoint raiz com informações da API"""
    return {
        "nome": "API Jurídica IA",
        "versao": "1.0.0",
        "descricao": "API para busca e consulta de documentos jurídicos com IA",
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
        total_docs = verificar_base_dados()
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "base_dados": {
                "status": "conectada",
                "total_documentos": total_docs
            }
        }
    except HTTPException as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "erro": e.detail
        }

@app.get("/estatisticas", response_model=EstatisticasResponse, summary="Estatísticas da base")
async def obter_estatisticas(total_docs: int = Depends(verificar_base_dados)):
    """Obtém estatísticas gerais da base de dados"""
    stats = sistema_busca.obter_estatisticas_base()
    return EstatisticasResponse(**stats)

@app.get("/busca/simples", response_model=List[DocumentoResponse], summary="Busca textual simples")
async def busca_simples(
    termo: str = Query(..., description="Termo de busca"),
    limite: int = Query(10, ge=1, le=100, description="Limite de resultados"),
    _: int = Depends(verificar_base_dados)
):
    """Busca textual simples por termo"""
    resultados = sistema_busca.busca_textual_simples(termo, limite)
    return [DocumentoResponse(**doc) for doc in resultados]

@app.get("/busca/chunks", response_model=List[ChunkResponse], summary="Busca em fragmentos")
async def busca_chunks(
    termo: str = Query(..., description="Termo de busca"),
    limite: int = Query(10, ge=1, le=100, description="Limite de resultados"),
    _: int = Depends(verificar_base_dados)
):
    """Busca em fragmentos (chunks) de documentos"""
    resultados = sistema_busca.busca_por_chunks(termo, limite)
    return [ChunkResponse(**chunk) for chunk in resultados]

@app.post("/busca/avancada", response_model=List[DocumentoResponse], summary="Busca avançada")
async def busca_avancada(
    filtros: BuscaAvancadaRequest,
    _: int = Depends(verificar_base_dados)
):
    """Busca avançada com múltiplos filtros"""
    filtros_dict = filtros.dict(exclude_none=True)
    resultados = sistema_busca.busca_avancada(filtros_dict)
    return [DocumentoResponse(**doc) for doc in resultados]

@app.post("/busca/natural", response_model=BuscaNaturalResponse, summary="Busca por linguagem natural")
async def busca_natural(
    request: BuscaNaturalRequest,
    _: int = Depends(verificar_base_dados)
):
    """Busca por linguagem natural com IA"""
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

@app.get("/documento/{documento_id}", summary="Obter documento específico")
async def obter_documento(
    documento_id: int,
    _: int = Depends(verificar_base_dados)
):
    """Obtém um documento específico pelo ID"""
    conn = sqlite3.connect(sistema_busca.db_path)
    cursor = conn.cursor()
    
    # Buscar documento
    cursor.execute("""
        SELECT id, titulo, tipo_documento, numero, ano, fonte, orgao_emissor,
               data_publicacao, categoria, url_original, conteudo_completo
        FROM documentos 
        WHERE id = ?
    """, (documento_id,))
    
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    # Buscar chunks do documento
    cursor.execute("""
        SELECT chunk_numero, chunk_texto, chunk_tamanho
        FROM chunks 
        WHERE documento_id = ?
        ORDER BY chunk_numero
    """, (documento_id,))
    
    chunks = [
        {
            "chunk_numero": chunk[0],
            "chunk_texto": chunk[1],
            "chunk_tamanho": chunk[2]
        }
        for chunk in cursor.fetchall()
    ]
    
    conn.close()
    
    documento = {
        "id": row[0],
        "titulo": row[1],
        "tipo_documento": row[2],
        "numero": row[3],
        "ano": row[4],
        "fonte": row[5],
        "orgao_emissor": row[6],
        "data_publicacao": row[7],
        "categoria": row[8],
        "url_original": row[9],
        "conteudo_completo": row[10],
        "chunks": chunks,
        "total_chunks": len(chunks)
    }
    
    return documento

@app.get("/tipos-documento", summary="Listar tipos de documento")
async def listar_tipos_documento(_: int = Depends(verificar_base_dados)):
    """Lista todos os tipos de documento disponíveis"""
    conn = sqlite3.connect(sistema_busca.db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT DISTINCT tipo_documento FROM documentos ORDER BY tipo_documento")
    tipos = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    return {"tipos_documento": tipos}

@app.get("/fontes", summary="Listar fontes")
async def listar_fontes(_: int = Depends(verificar_base_dados)):
    """Lista todas as fontes disponíveis"""
    conn = sqlite3.connect(sistema_busca.db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT DISTINCT fonte FROM documentos ORDER BY fonte")
    fontes = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    return {"fontes": fontes}

@app.get("/categorias", summary="Listar categorias")
async def listar_categorias(_: int = Depends(verificar_base_dados)):
    """Lista todas as categorias disponíveis"""
    conn = sqlite3.connect(sistema_busca.db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT DISTINCT categoria FROM documentos ORDER BY categoria")
    categorias = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    return {"categorias": categorias}

@app.get("/documentos/recentes", response_model=List[DocumentoResponse], summary="Documentos recentes")
async def documentos_recentes(
    limite: int = Query(10, ge=1, le=50, description="Limite de resultados"),
    _: int = Depends(verificar_base_dados)
):
    """Lista os documentos mais recentes"""
    conn = sqlite3.connect(sistema_busca.db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, titulo, tipo_documento, numero, ano, fonte, orgao_emissor,
               data_publicacao, categoria, url_original
        FROM documentos 
        ORDER BY data_publicacao DESC, id DESC
        LIMIT ?
    """, (limite,))
    
    resultados = []
    for row in cursor.fetchall():
        resultados.append({
            'id': row[0],
            'titulo': row[1],
            'tipo_documento': row[2],
            'numero': row[3],
            'ano': row[4],
            'fonte': row[5],
            'orgao_emissor': row[6],
            'data_publicacao': row[7],
            'categoria': row[8],
            'url_original': row[9],
            'relevancia': 1.0
        })
    
    conn.close()
    return [DocumentoResponse(**doc) for doc in resultados]

# Função para executar o servidor
def executar_servidor(host="0.0.0.0", port=8080):
    """Executa o servidor da API"""
    print(f"🚀 Iniciando API Jurídica IA em http://{host}:{port}")
    print(f"📖 Documentação disponível em http://{host}:{port}/docs")
    print(f"🔍 Teste a API em http://{host}:{port}/health")
    
    uvicorn.run(app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    executar_servidor()
