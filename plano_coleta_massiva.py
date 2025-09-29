#!/usr/bin/env python3
"""
Plano de Coleta Massiva de Dados Jurídicos
Coordena múltiplos scrapers para construir uma base robusta
"""

import os
import json
import sqlite3
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

class ColetorMassivo:
    def __init__(self):
        self.db_path = "juridico_local.db"
        self.stats = {
            'total_documentos': 0,
            'documentos_novos': 0,
            'erros': 0,
            'fontes_processadas': 0,
            'tempo_inicio': None,
            'tempo_fim': None
        }
        
        # Configurar banco local SQLite para desenvolvimento
        self.setup_database()
    
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
        
        # Salvar log em arquivo
        with open("coleta_massiva.log", "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {message}\n")
    
    def setup_database(self):
        """Configura banco SQLite local para desenvolvimento"""
        self.log_message("🗄️ Configurando banco de dados local...")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Criar tabelas
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS documentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            tipo_documento TEXT NOT NULL,
            numero TEXT,
            ano INTEGER,
            fonte TEXT NOT NULL,
            orgao_emissor TEXT,
            data_publicacao DATE NOT NULL,
            url_original TEXT,
            hash_conteudo TEXT UNIQUE,
            conteudo_completo TEXT,
            categoria TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            documento_id INTEGER,
            chunk_numero INTEGER,
            chunk_texto TEXT,
            chunk_tamanho INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (documento_id) REFERENCES documentos (id)
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS log_coleta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fonte TEXT,
            data_coleta DATE,
            documentos_coletados INTEGER,
            documentos_novos INTEGER,
            erros INTEGER,
            tempo_processamento REAL,
            detalhes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Criar índices
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_documentos_fonte ON documentos(fonte)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_documentos_data ON documentos(data_publicacao)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_documentos_hash ON documentos(hash_conteudo)")
        
        conn.commit()
        conn.close()
        
        self.log_message("✅ Banco de dados configurado")
    
    def get_database_stats(self):
        """Obtém estatísticas do banco"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM documentos")
        total_docs = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM chunks")
        total_chunks = cursor.fetchone()[0]
        
        cursor.execute("SELECT fonte, COUNT(*) FROM documentos GROUP BY fonte")
        docs_por_fonte = dict(cursor.fetchall())
        
        cursor.execute("SELECT tipo_documento, COUNT(*) FROM documentos GROUP BY tipo_documento")
        docs_por_tipo = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            'total_documentos': total_docs,
            'total_chunks': total_chunks,
            'documentos_por_fonte': docs_por_fonte,
            'documentos_por_tipo': docs_por_tipo
        }
    
    def plano_coleta_historica(self):
        """Define plano de coleta histórica"""
        hoje = datetime.now().date()
        
        # Plano de coleta por fonte e período
        plano = {
            'DOU': {
                'periodo_dias': 90,  # Últimos 3 meses
                'prioridade': 1,
                'estimativa_docs_dia': 200,
                'tempo_estimado_horas': 8
            },
            'Receita_Federal': {
                'periodo_dias': 180,  # Últimos 6 meses
                'prioridade': 2,
                'estimativa_docs_dia': 50,
                'tempo_estimado_horas': 4
            },
            'STF': {
                'periodo_dias': 365,  # Último ano
                'prioridade': 3,
                'estimativa_docs_dia': 20,
                'tempo_estimado_horas': 2
            },
            'STJ': {
                'periodo_dias': 180,  # Últimos 6 meses
                'prioridade': 4,
                'estimativa_docs_dia': 30,
                'tempo_estimado_horas': 3
            }
        }
        
        # Calcular cronograma
        cronograma = []
        data_inicio = hoje
        
        for fonte, config in sorted(plano.items(), key=lambda x: x[1]['prioridade']):
            data_fim = data_inicio - timedelta(days=config['periodo_dias'])
            
            cronograma.append({
                'fonte': fonte,
                'data_inicio_coleta': data_inicio.isoformat(),
                'data_fim_coleta': data_fim.isoformat(),
                'periodo_dias': config['periodo_dias'],
                'estimativa_documentos': config['estimativa_docs_dia'] * config['periodo_dias'],
                'tempo_estimado_horas': config['tempo_estimado_horas'],
                'prioridade': config['prioridade']
            })
        
        return cronograma
    
    def executar_coleta_dou_historica(self, dias_historico=30):
        """Executa coleta histórica do DOU"""
        self.log_message(f"📅 Iniciando coleta histórica DOU - {dias_historico} dias")
        
        hoje = datetime.now().date()
        documentos_coletados = 0
        erros = 0
        
        for i in range(dias_historico):
            data_coleta = hoje - timedelta(days=i)
            
            # Pular fins de semana (DOU não publica)
            if data_coleta.weekday() >= 5:  # Sábado=5, Domingo=6
                continue
            
            self.log_message(f"📄 Coletando DOU de {data_coleta.strftime('%d/%m/%Y')}")
            
            try:
                # Simular coleta (em produção, usaria o scraper real)
                docs_simulados = self.simular_coleta_dou_dia(data_coleta)
                
                for doc in docs_simulados:
                    if self.salvar_documento_local(doc):
                        documentos_coletados += 1
                
                self.log_message(f"✅ {len(docs_simulados)} documentos processados para {data_coleta}")
                
                # Pausa entre dias para não sobrecarregar
                time.sleep(1)
                
            except Exception as e:
                self.log_message(f"❌ Erro ao coletar {data_coleta}: {str(e)}")
                erros += 1
        
        # Registrar estatísticas
        self.registrar_log_coleta('DOU', documentos_coletados, erros, time.time())
        
        return documentos_coletados, erros
    
    def simular_coleta_dou_dia(self, data):
        """Simula coleta de um dia do DOU (para demonstração)"""
        import random
        import hashlib
        
        # Tipos de documentos comuns no DOU
        tipos_docs = ['lei', 'decreto', 'portaria', 'instrucao_normativa', 'resolucao']
        orgaos = ['Presidência da República', 'Ministério da Fazenda', 'Receita Federal', 'Ministério do Trabalho']
        
        # Gerar entre 5-15 documentos por dia
        num_docs = random.randint(5, 15)
        documentos = []
        
        for i in range(num_docs):
            tipo = random.choice(tipos_docs)
            numero = random.randint(1000, 9999)
            orgao = random.choice(orgaos)
            
            titulo = f"{tipo.replace('_', ' ').title()} nº {numero}, de {data.strftime('%d de %B de %Y')}"
            
            conteudo = f"""
            {titulo}
            
            O {orgao} resolve:
            
            Art. 1º Esta norma estabelece procedimentos para...
            
            Art. 2º Para os efeitos desta norma, considera-se:
            I - {tipo}: documento normativo que...
            II - procedimento: conjunto de ações que...
            
            Art. 3º Os interessados deverão observar as seguintes regras:
            I - apresentar documentação completa;
            II - cumprir os prazos estabelecidos;
            III - atender aos requisitos técnicos.
            
            Art. 4º Esta norma entra em vigor na data de sua publicação.
            
            {orgao}
            Data: {data.strftime('%d/%m/%Y')}
            """
            
            hash_conteudo = hashlib.md5(conteudo.encode()).hexdigest()
            
            documento = {
                'titulo': titulo,
                'tipo_documento': tipo,
                'numero': str(numero),
                'ano': data.year,
                'fonte': 'DOU',
                'orgao_emissor': orgao,
                'data_publicacao': data.isoformat(),
                'url_original': f"https://www.in.gov.br/web/dou/-/{numero}",
                'conteudo_completo': conteudo.strip(),
                'hash_conteudo': hash_conteudo,
                'categoria': self.categorizar_automatico(titulo, conteudo)
            }
            
            documentos.append(documento)
        
        return documentos
    
    def categorizar_automatico(self, titulo, conteudo):
        """Categorização automática simples"""
        texto = f"{titulo} {conteudo}".lower()
        
        if any(palavra in texto for palavra in ['imposto', 'tributo', 'receita', 'fiscal']):
            return 'tributario'
        elif any(palavra in texto for palavra in ['trabalho', 'emprego', 'salário']):
            return 'trabalhista'
        elif any(palavra in texto for palavra in ['licitação', 'contrato', 'pregão']):
            return 'licitacoes'
        elif any(palavra in texto for palavra in ['previdência', 'aposentadoria', 'pensão']):
            return 'previdenciario'
        else:
            return 'administrativo'
    
    def salvar_documento_local(self, documento):
        """Salva documento no banco SQLite local"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Verificar se já existe
            cursor.execute("SELECT id FROM documentos WHERE hash_conteudo = ?", (documento['hash_conteudo'],))
            if cursor.fetchone():
                conn.close()
                return False  # Já existe
            
            # Inserir documento
            cursor.execute("""
                INSERT INTO documentos (
                    titulo, tipo_documento, numero, ano, fonte, orgao_emissor,
                    data_publicacao, url_original, conteudo_completo, hash_conteudo, categoria
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                documento['titulo'],
                documento['tipo_documento'],
                documento['numero'],
                documento['ano'],
                documento['fonte'],
                documento['orgao_emissor'],
                documento['data_publicacao'],
                documento['url_original'],
                documento['conteudo_completo'],
                documento['hash_conteudo'],
                documento['categoria']
            ))
            
            doc_id = cursor.lastrowid
            
            # Fragmentar e salvar chunks
            chunks = self.fragmentar_texto(documento['conteudo_completo'])
            for i, chunk in enumerate(chunks):
                cursor.execute("""
                    INSERT INTO chunks (documento_id, chunk_numero, chunk_texto, chunk_tamanho)
                    VALUES (?, ?, ?, ?)
                """, (doc_id, i, chunk, len(chunk)))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            self.log_message(f"❌ Erro ao salvar documento: {str(e)}")
            conn.rollback()
            conn.close()
            return False
    
    def fragmentar_texto(self, texto, max_chars=500):
        """Fragmenta texto em chunks"""
        import re
        
        # Dividir por artigos
        artigos = re.split(r'\n\s*Art\.', texto)
        chunks = []
        
        for i, artigo in enumerate(artigos):
            if i > 0:
                artigo = "Art." + artigo
            
            if len(artigo) <= max_chars:
                chunks.append(artigo.strip())
            else:
                # Dividir em parágrafos
                paragrafos = artigo.split('\n\n')
                chunk_atual = ""
                
                for paragrafo in paragrafos:
                    if len(chunk_atual) + len(paragrafo) <= max_chars:
                        chunk_atual += paragrafo + "\n\n"
                    else:
                        if chunk_atual.strip():
                            chunks.append(chunk_atual.strip())
                        chunk_atual = paragrafo + "\n\n"
                
                if chunk_atual.strip():
                    chunks.append(chunk_atual.strip())
        
        return [chunk for chunk in chunks if len(chunk.strip()) > 50]
    
    def registrar_log_coleta(self, fonte, docs_coletados, erros, tempo):
        """Registra log da coleta"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO log_coleta (
                fonte, data_coleta, documentos_coletados, documentos_novos, 
                erros, tempo_processamento
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (fonte, datetime.now().date().isoformat(), docs_coletados, docs_coletados, erros, tempo))
        
        conn.commit()
        conn.close()
    
    def executar_coleta_massiva_completa(self):
        """Executa coleta massiva de todas as fontes"""
        self.log_message("🚀 INICIANDO COLETA MASSIVA DE DADOS TRIBUTÁRIOS")
        self.log_message("=" * 60)
        
        self.stats['tempo_inicio'] = time.time()
        
        # 1. Mostrar plano
        cronograma = self.plano_coleta_historica()
        self.log_message("📋 CRONOGRAMA DE COLETA:")
        
        for item in cronograma:
            self.log_message(f"   {item['fonte']}: {item['estimativa_documentos']} docs estimados ({item['tempo_estimado_horas']}h)")
        
        # 2. Executar coleta DOU (prioritária)
        self.log_message("\n🔍 FASE 1: Coleta DOU (Últimos 30 dias)")
        docs_dou, erros_dou = self.executar_coleta_dou_historica(30)
        
        # 3. Simular outras fontes (para demonstração)
        self.log_message("\n🔍 FASE 2: Simulação de outras fontes")
        
        # Receita Federal (simulado)
        self.log_message("📄 Simulando coleta Receita Federal...")
        docs_rf = self.simular_coleta_receita_federal(15)  # 15 dias
        
        # STF (simulado)
        self.log_message("📄 Simulando coleta STF...")
        docs_stf = self.simular_coleta_stf(30)  # 30 dias
        
        # 4. Estatísticas finais
        self.stats['tempo_fim'] = time.time()
        tempo_total = self.stats['tempo_fim'] - self.stats['tempo_inicio']
        
        stats_db = self.get_database_stats()
        
        self.log_message("\n🎉 COLETA MASSIVA CONCLUÍDA!")
        self.log_message("=" * 60)
        self.log_message(f"📊 ESTATÍSTICAS FINAIS:")
        self.log_message(f"   - Total de documentos: {stats_db['total_documentos']}")
        self.log_message(f"   - Total de chunks: {stats_db['total_chunks']}")
        self.log_message(f"   - Tempo total: {tempo_total:.2f}s")
        self.log_message(f"   - Documentos por fonte: {stats_db['documentos_por_fonte']}")
        self.log_message(f"   - Documentos por tipo: {stats_db['documentos_por_tipo']}")
        
        # Salvar relatório
        relatorio = {
            'coleta_concluida_em': datetime.now().isoformat(),
            'tempo_total_segundos': tempo_total,
            'estatisticas': stats_db,
            'cronograma_executado': cronograma
        }
        
        with open('relatorio_coleta_massiva.json', 'w', encoding='utf-8') as f:
            json.dump(relatorio, f, ensure_ascii=False, indent=2)
        
        self.log_message(f"💾 Relatório salvo em 'relatorio_coleta_massiva.json'")
        
        return stats_db
    
    def simular_coleta_receita_federal(self, dias):
        """Simula coleta da Receita Federal"""
        import random
        
        docs_coletados = 0
        for i in range(dias):
            # Simular 2-5 documentos por dia
            num_docs = random.randint(2, 5)
            
            for j in range(num_docs):
                data = datetime.now().date() - timedelta(days=i)
                numero = random.randint(2000, 2999)
                
                doc = {
                    'titulo': f'Instrução Normativa RFB nº {numero}, de {data.strftime("%d de %B de %Y")}',
                    'tipo_documento': 'instrucao_normativa',
                    'numero': str(numero),
                    'ano': data.year,
                    'fonte': 'Receita Federal',
                    'orgao_emissor': 'Receita Federal do Brasil',
                    'data_publicacao': data.isoformat(),
                    'url_original': f'https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/legislacao/instrucoes-normativas/{numero}',
                    'conteudo_completo': f'Instrução Normativa sobre procedimentos tributários. Art. 1º Esta instrução estabelece... (Documento {numero})',
                    'hash_conteudo': f'rf_{numero}_{data}',
                    'categoria': 'tributario'
                }
                
                if self.salvar_documento_local(doc):
                    docs_coletados += 1
        
        self.log_message(f"✅ Receita Federal: {docs_coletados} documentos coletados")
        return docs_coletados
    
    def simular_coleta_stf(self, dias):
        """Simula coleta do STF"""
        import random
        
        docs_coletados = 0
        for i in range(dias):
            # Simular 1-3 decisões por dia
            num_docs = random.randint(1, 3)
            
            for j in range(num_docs):
                data = datetime.now().date() - timedelta(days=i)
                numero = random.randint(1000, 9999)
                
                doc = {
                    'titulo': f'ADI {numero} - Ação Direta de Inconstitucionalidade',
                    'tipo_documento': 'decisao_judicial',
                    'numero': str(numero),
                    'ano': data.year,
                    'fonte': 'STF',
                    'orgao_emissor': 'Supremo Tribunal Federal',
                    'data_publicacao': data.isoformat(),
                    'url_original': f'https://portal.stf.jus.br/processos/detalhe.asp?incidente={numero}',
                    'conteudo_completo': f'Decisão do STF sobre constitucionalidade. Ementa: ... (Processo {numero})',
                    'hash_conteudo': f'stf_{numero}_{data}',
                    'categoria': 'constitucional'
                }
                
                if self.salvar_documento_local(doc):
                    docs_coletados += 1
        
        self.log_message(f"✅ STF: {docs_coletados} documentos coletados")
        return docs_coletados

def main():
    """Função principal"""
    coletor = ColetorMassivo()
    coletor.executar_coleta_massiva_completa()

if __name__ == "__main__":
    main()
