#!/usr/bin/env python3
"""
Sistema de Busca Avançada para Base Jurídica
Implementa busca semântica e filtros avançados
"""

import sqlite3
import json
import re
from datetime import datetime, timedelta
from collections import defaultdict
import hashlib

class SistemaBuscaAvancada:
    def __init__(self, db_path="juridico_local.db"):
        self.db_path = db_path
        self.cache_busca = {}
    
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def conectar_db(self):
        """Conecta ao banco SQLite"""
        return sqlite3.connect(self.db_path)
    
    def busca_textual_simples(self, termo, limite=10):
        """Busca textual simples por termo"""
        conn = self.conectar_db()
        cursor = conn.cursor()
        
        # Buscar em títulos e conteúdo
        cursor.execute("""
            SELECT d.id, d.titulo, d.tipo_documento, d.fonte, d.data_publicacao, 
                   d.categoria, d.url_original
            FROM documentos d
            WHERE d.titulo LIKE ? OR d.conteudo_completo LIKE ?
            ORDER BY d.data_publicacao DESC
            LIMIT ?
        """, (f'%{termo}%', f'%{termo}%', limite))
        
        resultados = []
        for row in cursor.fetchall():
            resultados.append({
                'id': row[0],
                'titulo': row[1],
                'tipo_documento': row[2],
                'fonte': row[3],
                'data_publicacao': row[4],
                'categoria': row[5],
                'url_original': row[6],
                'relevancia': 1.0  # Placeholder
            })
        
        conn.close()
        return resultados
    
    def busca_por_chunks(self, termo, limite=10):
        """Busca nos chunks fragmentados"""
        conn = self.conectar_db()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT c.documento_id, c.chunk_numero, c.chunk_texto, c.chunk_tamanho,
                   d.titulo, d.tipo_documento, d.fonte, d.data_publicacao, d.categoria
            FROM chunks c
            JOIN documentos d ON c.documento_id = d.id
            WHERE c.chunk_texto LIKE ?
            ORDER BY d.data_publicacao DESC, c.chunk_numero
            LIMIT ?
        """, (f'%{termo}%', limite))
        
        resultados = []
        for row in cursor.fetchall():
            # Calcular relevância baseada na frequência do termo
            chunk_texto = row[2]
            frequencia = chunk_texto.lower().count(termo.lower())
            relevancia = min(frequencia / 10.0, 1.0)  # Normalizar
            
            resultados.append({
                'documento_id': row[0],
                'chunk_numero': row[1],
                'chunk_texto': chunk_texto,
                'chunk_tamanho': row[3],
                'documento_titulo': row[4],
                'tipo_documento': row[5],
                'fonte': row[6],
                'data_publicacao': row[7],
                'categoria': row[8],
                'relevancia': relevancia,
                'termo_encontrado': termo
            })
        
        conn.close()
        return resultados
    
    def busca_avancada(self, filtros):
        """Busca avançada com múltiplos filtros"""
        conn = self.conectar_db()
        cursor = conn.cursor()
        
        # Construir query dinamicamente
        where_clauses = []
        params = []
        
        if filtros.get('termo'):
            where_clauses.append("(d.titulo LIKE ? OR d.conteudo_completo LIKE ?)")
            params.extend([f"%{filtros['termo']}%", f"%{filtros['termo']}%"])
        
        if filtros.get('tipo_documento'):
            where_clauses.append("d.tipo_documento = ?")
            params.append(filtros['tipo_documento'])
        
        if filtros.get('fonte'):
            where_clauses.append("d.fonte = ?")
            params.append(filtros['fonte'])
        
        if filtros.get('categoria'):
            where_clauses.append("d.categoria = ?")
            params.append(filtros['categoria'])
        
        if filtros.get('data_inicio'):
            where_clauses.append("d.data_publicacao >= ?")
            params.append(filtros['data_inicio'])
        
        if filtros.get('data_fim'):
            where_clauses.append("d.data_publicacao <= ?")
            params.append(filtros['data_fim'])
        
        if filtros.get('numero'):
            where_clauses.append("d.numero = ?")
            params.append(filtros['numero'])
        
        if filtros.get('ano'):
            where_clauses.append("d.ano = ?")
            params.append(filtros['ano'])
        
        # Montar query final
        base_query = """
            SELECT d.id, d.titulo, d.tipo_documento, d.numero, d.ano, d.fonte, 
                   d.orgao_emissor, d.data_publicacao, d.categoria, d.url_original,
                   d.conteudo_completo
            FROM documentos d
        """
        
        if where_clauses:
            base_query += " WHERE " + " AND ".join(where_clauses)
        
        base_query += " ORDER BY d.data_publicacao DESC"
        
        if filtros.get('limite'):
            base_query += f" LIMIT {filtros['limite']}"
        else:
            base_query += " LIMIT 50"
        
        cursor.execute(base_query, params)
        
        resultados = []
        for row in cursor.fetchall():
            resultado = {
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
                'conteudo_preview': row[10][:300] + "..." if len(row[10]) > 300 else row[10]
            }
            
            # Calcular relevância se houver termo de busca
            if filtros.get('termo'):
                termo = filtros['termo'].lower()
                titulo_score = row[1].lower().count(termo) * 2  # Título vale mais
                conteudo_score = row[10].lower().count(termo)
                resultado['relevancia'] = min((titulo_score + conteudo_score) / 10.0, 1.0)
            else:
                resultado['relevancia'] = 1.0
            
            resultados.append(resultado)
        
        conn.close()
        
        # Ordenar por relevância se houver termo de busca
        if filtros.get('termo'):
            resultados.sort(key=lambda x: x['relevancia'], reverse=True)
        
        return resultados
    
    def busca_por_linguagem_natural(self, pergunta):
        """Simula busca por linguagem natural"""
        self.log_message(f"🔍 Processando pergunta: '{pergunta}'")
        
        # Extrair palavras-chave da pergunta
        palavras_chave = self.extrair_palavras_chave(pergunta)
        
        # Identificar tipo de consulta
        tipo_consulta = self.identificar_tipo_consulta(pergunta)
        
        # Buscar documentos relevantes
        resultados_chunks = []
        
        for palavra in palavras_chave:
            chunks = self.busca_por_chunks(palavra, 20)
            resultados_chunks.extend(chunks)
        
        # Remover duplicatas e ordenar por relevância
        chunks_unicos = {}
        for chunk in resultados_chunks:
            key = f"{chunk['documento_id']}_{chunk['chunk_numero']}"
            if key not in chunks_unicos or chunk['relevancia'] > chunks_unicos[key]['relevancia']:
                chunks_unicos[key] = chunk
        
        chunks_ordenados = sorted(chunks_unicos.values(), key=lambda x: x['relevancia'], reverse=True)
        
        # Gerar resposta
        resposta = self.gerar_resposta_estruturada(pergunta, chunks_ordenados[:5], tipo_consulta)
        
        return {
            'pergunta': pergunta,
            'palavras_chave': palavras_chave,
            'tipo_consulta': tipo_consulta,
            'chunks_encontrados': len(chunks_ordenados),
            'chunks_relevantes': chunks_ordenados[:5],
            'resposta_estruturada': resposta
        }
    
    def extrair_palavras_chave(self, texto):
        """Extrai palavras-chave relevantes"""
        # Remover palavras comuns (stop words)
        stop_words = {
            'o', 'a', 'os', 'as', 'um', 'uma', 'uns', 'umas', 'de', 'do', 'da', 'dos', 'das',
            'em', 'no', 'na', 'nos', 'nas', 'por', 'para', 'com', 'sem', 'sobre', 'como',
            'que', 'qual', 'quais', 'quando', 'onde', 'porque', 'se', 'é', 'são', 'foi',
            'foram', 'será', 'serão', 'tem', 'têm', 'teve', 'tiveram', 'ter', 'tendo'
        }
        
        # Extrair palavras
        palavras = re.findall(r'\\b\\w+\\b', texto.lower())
        palavras_filtradas = [p for p in palavras if p not in stop_words and len(p) > 2]
        
        # Adicionar termos jurídicos específicos se encontrados
        termos_juridicos = {
            'icms', 'ipi', 'irpf', 'irpj', 'cofins', 'pis', 'csll',
            'licitação', 'pregão', 'contrato', 'administrativo',
            'tributário', 'fiscal', 'imposto', 'tributo',
            'decreto', 'lei', 'portaria', 'instrução', 'normativa',
            'stf', 'stj', 'receita', 'federal'
        }
        
        for termo in termos_juridicos:
            if termo in texto.lower():
                palavras_filtradas.append(termo)
        
        return list(set(palavras_filtradas))  # Remover duplicatas
    
    def identificar_tipo_consulta(self, pergunta):
        """Identifica o tipo de consulta"""
        pergunta_lower = pergunta.lower()
        
        if any(palavra in pergunta_lower for palavra in ['como', 'procedimento', 'processo']):
            return 'procedimento'
        elif any(palavra in pergunta_lower for palavra in ['valor', 'valores', 'quanto', 'alíquota']):
            return 'valores'
        elif any(palavra in pergunta_lower for palavra in ['prazo', 'prazos', 'quando', 'até']):
            return 'prazos'
        elif any(palavra in pergunta_lower for palavra in ['obrigatório', 'obrigação', 'deve', 'precisa']):
            return 'obrigacoes'
        elif any(palavra in pergunta_lower for palavra in ['lei', 'decreto', 'norma', 'legislação']):
            return 'legislacao'
        else:
            return 'geral'
    
    def gerar_resposta_estruturada(self, pergunta, chunks, tipo_consulta):
        """Gera resposta estruturada baseada nos chunks"""
        if not chunks:
            return {
                'resposta': 'Não foram encontrados documentos relevantes para sua consulta.',
                'confianca': 0.0,
                'fontes': []
            }
        
        # Extrair informações dos chunks
        fontes = []
        conteudo_relevante = []
        
        for chunk in chunks:
            fonte = {
                'documento': chunk['documento_titulo'],
                'tipo': chunk['tipo_documento'],
                'fonte': chunk['fonte'],
                'data': chunk['data_publicacao'],
                'categoria': chunk['categoria'],
                'chunk_numero': chunk['chunk_numero']
            }
            fontes.append(fonte)
            conteudo_relevante.append(chunk['chunk_texto'])
        
        # Gerar resposta baseada no tipo de consulta
        if tipo_consulta == 'valores':
            resposta = self.extrair_valores(conteudo_relevante)
        elif tipo_consulta == 'prazos':
            resposta = self.extrair_prazos(conteudo_relevante)
        elif tipo_consulta == 'procedimento':
            resposta = self.extrair_procedimentos(conteudo_relevante)
        else:
            resposta = self.gerar_resposta_geral(conteudo_relevante)
        
        # Calcular confiança baseada na relevância dos chunks
        confianca = sum(chunk['relevancia'] for chunk in chunks) / len(chunks)
        
        return {
            'resposta': resposta,
            'confianca': min(confianca, 1.0),
            'fontes': fontes[:3],  # Máximo 3 fontes principais
            'tipo_consulta': tipo_consulta
        }
    
    def extrair_valores(self, conteudos):
        """Extrai valores monetários dos conteúdos"""
        valores_encontrados = []
        
        for conteudo in conteudos:
            # Buscar padrões de valores
            patterns = [
                r'R\\$\\s*([\\d.,]+)',
                r'([\\d.,]+)\\s*reais',
                r'valor\\s+de\\s+R\\$\\s*([\\d.,]+)',
                r'([\\d.,]+)\\s*%'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, conteudo, re.IGNORECASE)
                valores_encontrados.extend(matches)
        
        if valores_encontrados:
            return f"Valores encontrados na legislação: {', '.join(set(valores_encontrados))}"
        else:
            return "Não foram encontrados valores específicos nos documentos consultados."
    
    def extrair_prazos(self, conteudos):
        """Extrai prazos dos conteúdos"""
        prazos_encontrados = []
        
        for conteudo in conteudos:
            # Buscar padrões de prazos
            patterns = [
                r'(\\d+)\\s+dias?',
                r'(\\d+)\\s+meses?',
                r'(\\d+)\\s+anos?',
                r'prazo\\s+de\\s+(\\d+\\s+\\w+)',
                r'até\\s+(\\d+\\s+\\w+)'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, conteudo, re.IGNORECASE)
                prazos_encontrados.extend(matches)
        
        if prazos_encontrados:
            return f"Prazos identificados: {', '.join(set(prazos_encontrados))}"
        else:
            return "Não foram encontrados prazos específicos nos documentos consultados."
    
    def extrair_procedimentos(self, conteudos):
        """Extrai procedimentos dos conteúdos"""
        procedimentos = []
        
        for conteudo in conteudos:
            # Buscar artigos e incisos
            artigos = re.findall(r'Art\\.\\s*\\d+[º°]?[^.]*\\.', conteudo)
            incisos = re.findall(r'[IVX]+\\s*-[^;]*;?', conteudo)
            
            procedimentos.extend(artigos[:2])  # Máximo 2 artigos
            procedimentos.extend(incisos[:3])  # Máximo 3 incisos
        
        if procedimentos:
            return "Procedimentos identificados:\\n" + "\\n".join(procedimentos[:5])
        else:
            return "Não foram encontrados procedimentos específicos nos documentos consultados."
    
    def gerar_resposta_geral(self, conteudos):
        """Gera resposta geral baseada nos conteúdos"""
        # Pegar os primeiros parágrafos mais relevantes
        resumo = []
        
        for conteudo in conteudos[:3]:
            # Pegar primeira frase significativa
            frases = conteudo.split('.')
            for frase in frases:
                if len(frase.strip()) > 50:
                    resumo.append(frase.strip() + '.')
                    break
        
        if resumo:
            return "Baseado na legislação consultada:\\n" + "\\n".join(resumo)
        else:
            return "Informações encontradas nos documentos oficiais consultados."
    
    def obter_estatisticas_base(self):
        """Obtém estatísticas da base de dados"""
        conn = self.conectar_db()
        cursor = conn.cursor()
        
        # Estatísticas gerais
        cursor.execute("SELECT COUNT(*) FROM documentos")
        total_docs = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM chunks")
        total_chunks = cursor.fetchone()[0]
        
        # Por fonte
        cursor.execute("SELECT fonte, COUNT(*) FROM documentos GROUP BY fonte")
        por_fonte = dict(cursor.fetchall())
        
        # Por tipo
        cursor.execute("SELECT tipo_documento, COUNT(*) FROM documentos GROUP BY tipo_documento")
        por_tipo = dict(cursor.fetchall())
        
        # Por categoria
        cursor.execute("SELECT categoria, COUNT(*) FROM documentos GROUP BY categoria")
        por_categoria = dict(cursor.fetchall())
        
        # Por ano
        cursor.execute("SELECT ano, COUNT(*) FROM documentos GROUP BY ano ORDER BY ano DESC")
        por_ano = dict(cursor.fetchall())
        
        # Documentos mais recentes
        cursor.execute("""
            SELECT titulo, tipo_documento, fonte, data_publicacao 
            FROM documentos 
            ORDER BY data_publicacao DESC 
            LIMIT 10
        """)
        mais_recentes = [{'titulo': row[0], 'tipo': row[1], 'fonte': row[2], 'data': row[3]} 
                        for row in cursor.fetchall()]
        
        conn.close()
        
        return {
            'total_documentos': total_docs,
            'total_chunks': total_chunks,
            'documentos_por_fonte': por_fonte,
            'documentos_por_tipo': por_tipo,
            'documentos_por_categoria': por_categoria,
            'documentos_por_ano': por_ano,
            'documentos_mais_recentes': mais_recentes,
            'data_atualizacao': datetime.now().isoformat()
        }
    
    def demonstrar_sistema_busca(self):
        """Demonstra o sistema de busca completo"""
        self.log_message("🔍 DEMONSTRAÇÃO: Sistema de Busca Avançada")
        self.log_message("=" * 60)
        
        # 1. Estatísticas da base
        stats = self.obter_estatisticas_base()
        self.log_message(f"📊 BASE DE DADOS:")
        self.log_message(f"   - Total de documentos: {stats['total_documentos']}")
        self.log_message(f"   - Total de chunks: {stats['total_chunks']}")
        self.log_message(f"   - Fontes: {stats['documentos_por_fonte']}")
        self.log_message(f"   - Categorias: {stats['documentos_por_categoria']}")
        
        # 2. Testes de busca
        testes_busca = [
            {
                'tipo': 'Busca Textual Simples',
                'termo': 'ICMS',
                'metodo': 'busca_textual_simples'
            },
            {
                'tipo': 'Busca por Chunks',
                'termo': 'imposto',
                'metodo': 'busca_por_chunks'
            },
            {
                'tipo': 'Busca Avançada',
                'filtros': {
                    'termo': 'tributário',
                    'categoria': 'tributario',
                    'limite': 5
                },
                'metodo': 'busca_avancada'
            }
        ]
        
        for teste in testes_busca:
            self.log_message(f"\\n🔍 TESTE: {teste['tipo']}")
            self.log_message("-" * 40)
            
            if teste['metodo'] == 'busca_textual_simples':
                resultados = self.busca_textual_simples(teste['termo'], 5)
            elif teste['metodo'] == 'busca_por_chunks':
                resultados = self.busca_por_chunks(teste['termo'], 5)
            elif teste['metodo'] == 'busca_avancada':
                resultados = self.busca_avancada(teste['filtros'])
            
            self.log_message(f"✅ {len(resultados)} resultados encontrados")
            
            for i, resultado in enumerate(resultados[:3], 1):
                if 'documento_titulo' in resultado:
                    titulo = resultado['documento_titulo']
                else:
                    titulo = resultado['titulo']
                
                self.log_message(f"   {i}. {titulo[:80]}...")
                
                if 'relevancia' in resultado:
                    self.log_message(f"      Relevância: {resultado['relevancia']:.3f}")
        
        # 3. Testes de linguagem natural
        perguntas_teste = [
            "Qual o valor do ICMS para comércio eletrônico?",
            "Como funciona a declaração do Imposto de Renda?",
            "Quais são os prazos para licitações públicas?"
        ]
        
        for pergunta in perguntas_teste:
            self.log_message(f"\\n🤖 BUSCA POR LINGUAGEM NATURAL")
            self.log_message("-" * 40)
            self.log_message(f"Pergunta: {pergunta}")
            
            resultado = self.busca_por_linguagem_natural(pergunta)
            
            self.log_message(f"Palavras-chave: {resultado['palavras_chave']}")
            self.log_message(f"Tipo de consulta: {resultado['tipo_consulta']}")
            self.log_message(f"Chunks encontrados: {resultado['chunks_encontrados']}")
            self.log_message(f"Confiança: {resultado['resposta_estruturada']['confianca']:.3f}")
            self.log_message(f"Resposta: {resultado['resposta_estruturada']['resposta'][:200]}...")
        
        # 4. Salvar relatório
        relatorio = {
            'demonstracao_realizada_em': datetime.now().isoformat(),
            'estatisticas_base': stats,
            'testes_realizados': len(testes_busca) + len(perguntas_teste),
            'funcionalidades_testadas': [
                'Busca textual simples',
                'Busca por chunks',
                'Busca avançada com filtros',
                'Busca por linguagem natural',
                'Extração de valores e prazos',
                'Geração de respostas estruturadas'
            ]
        }
        
        with open('relatorio_sistema_busca.json', 'w', encoding='utf-8') as f:
            json.dump(relatorio, f, ensure_ascii=False, indent=2)
        
        self.log_message(f"\\n💾 Relatório salvo em 'relatorio_sistema_busca.json'")
        self.log_message("\\n🎉 Demonstração do sistema de busca concluída!")

def main():
    """Função principal"""
    sistema = SistemaBuscaAvancada()
    sistema.demonstrar_sistema_busca()

if __name__ == "__main__":
    main()
