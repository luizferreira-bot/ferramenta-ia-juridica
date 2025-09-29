#!/usr/bin/env python3
"""
Demonstração do funcionamento da ferramenta com dados simulados
Mostra como seria o processamento de documentos tributários
"""

import json
import hashlib
from datetime import datetime, date
import re

class DemoFerramentaIA:
    def __init__(self):
        self.documentos_simulados = [
            {
                'titulo': 'Lei nº 14.133, de 1º de abril de 2021 - Nova Lei de Licitações',
                'conteudo': '''
                Dispõe sobre licitações e contratos administrativos.
                
                Art. 1º Esta Lei estabelece normas gerais de licitação e contratação para as administrações públicas diretas, autárquicas e fundacionais da União, dos Estados, do Distrito Federal e dos Municípios.
                
                Art. 2º Aplicam-se as disposições desta Lei às licitações e aos contratos:
                I - da administração pública direta, autárquica e fundacional;
                II - dos fundos especiais;
                III - das empresas públicas e das sociedades de economia mista controladas direta ou indiretamente pela União, pelos Estados, pelo Distrito Federal ou pelos Municípios;
                
                Art. 3º As licitações e contratações realizadas em decorrência desta Lei têm por objetivos:
                I - assegurar a seleção da proposta apta a gerar o resultado de contratação mais vantajoso para a Administração Pública;
                II - assegurar tratamento isonômico entre os licitantes;
                III - promover o desenvolvimento nacional sustentável.
                ''',
                'fonte': 'DOU',
                'data_publicacao': '2021-04-01'
            },
            {
                'titulo': 'Instrução Normativa RFB nº 2.121, de 18 de setembro de 2025',
                'conteudo': '''
                Dispõe sobre o preenchimento da Declaração de Imposto de Renda da Pessoa Física referente ao exercício de 2026, ano-calendário de 2025.
                
                Art. 1º A Declaração de Imposto de Renda da Pessoa Física (DIRPF) referente ao exercício de 2026, ano-calendário de 2025, deverá ser apresentada pela pessoa física residente no Brasil que, no ano-calendário de 2025:
                
                I - recebeu rendimentos tributáveis sujeitos ao ajuste anual na declaração, cuja soma foi superior a R$ 30.639,90;
                II - recebeu rendimentos isentos, não tributáveis ou tributados exclusivamente na fonte, cuja soma foi superior a R$ 200.000,00;
                III - obteve, em qualquer mês, ganho de capital na alienação de bens ou direitos sujeito à incidência do imposto;
                IV - realizou operações em bolsas de valores, de mercadorias, de futuros e assemelhadas;
                V - teve, em 31 de dezembro, a posse ou a propriedade de bens ou direitos, inclusive terra nua, de valor total superior a R$ 800.000,00.
                ''',
                'fonte': 'DOU',
                'data_publicacao': '2025-09-18'
            },
            {
                'titulo': 'Decreto nº 11.456, de 15 de setembro de 2025',
                'conteudo': '''
                Regulamenta a aplicação do ICMS nas operações de comércio eletrônico.
                
                Art. 1º Este Decreto regulamenta a aplicação do Imposto sobre Operações relativas à Circulação de Mercadorias e sobre Prestações de Serviços de Transporte Interestadual e Intermunicipal e de Comunicação - ICMS nas operações de comércio eletrônico.
                
                Art. 2º Para os efeitos deste Decreto, considera-se:
                I - comércio eletrônico: a modalidade de comércio que utiliza plataformas digitais para a realização de transações comerciais;
                II - marketplace: plataforma digital que conecta vendedores e compradores;
                III - dropshipping: modelo de negócio em que o vendedor não mantém estoque próprio.
                
                Art. 3º Nas operações de venda por meio de comércio eletrônico, o ICMS será devido:
                I - ao Estado de origem, quando destinadas a consumidor final não contribuinte do imposto;
                II - ao Estado de destino, quando destinadas a contribuinte do imposto.
                ''',
                'fonte': 'DOU',
                'data_publicacao': '2025-09-15'
            }
        ]
    
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def calcular_hash(self, conteudo):
        """Calcula hash MD5 do conteúdo"""
        return hashlib.md5(conteudo.encode('utf-8')).hexdigest()
    
    def identificar_tipo_documento(self, titulo):
        """Identifica o tipo de documento"""
        titulo_lower = titulo.lower()
        
        if 'lei nº' in titulo_lower or 'lei n°' in titulo_lower:
            return 'lei'
        elif 'decreto nº' in titulo_lower or 'decreto n°' in titulo_lower:
            return 'decreto'
        elif 'instrução normativa' in titulo_lower or 'in nº' in titulo_lower:
            return 'instrucao_normativa'
        elif 'portaria nº' in titulo_lower:
            return 'portaria'
        else:
            return 'outros'
    
    def extrair_numero_ano(self, titulo):
        """Extrai número e ano do documento"""
        patterns = [
            r'n[º°]\s*(\d+(?:\.\d+)*)[,\s]*de\s*.*?(\d{4})',
            r'n[º°]\s*(\d+(?:\.\d+)*)[,\s]*de\s*(\d{4})',
            r'n[º°]\s*(\d+(?:\.\d+)*)/(\d{4})'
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
        
        # Palavras-chave por categoria
        categorias = {
            'tributario': ['imposto', 'tributo', 'icms', 'ipi', 'irpf', 'irpj', 'receita federal', 'declaração'],
            'licitacoes': ['licitação', 'contrato administrativo', 'pregão', 'concorrência'],
            'trabalhista': ['trabalho', 'emprego', 'clt', 'salário', 'férias'],
            'comercial': ['comércio eletrônico', 'marketplace', 'empresa', 'sociedade'],
            'administrativo': ['administração pública', 'servidor público', 'órgão público']
        }
        
        scores = {}
        for categoria, palavras in categorias.items():
            score = sum(1 for palavra in palavras if palavra in texto_completo)
            if score > 0:
                scores[categoria] = score
        
        if scores:
            return max(scores, key=scores.get)
        return 'outros'
    
    def fragmentar_texto(self, texto, max_chars=500):
        """Fragmenta texto em chunks menores"""
        # Dividir por artigos primeiro
        artigos = re.split(r'\n\s*Art\.', texto)
        chunks = []
        
        for i, artigo in enumerate(artigos):
            if i > 0:  # Adicionar "Art." de volta (exceto no primeiro)
                artigo = "Art." + artigo
            
            if len(artigo) <= max_chars:
                chunks.append(artigo.strip())
            else:
                # Dividir artigo longo em parágrafos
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
    
    def simular_embedding(self, texto):
        """Simula geração de embedding (vetor)"""
        # Em produção, usaríamos sentence-transformers
        # Aqui vamos simular com hash
        hash_obj = hashlib.md5(texto.encode())
        # Converter para "vetor" de 10 dimensões para demonstração
        hash_bytes = hash_obj.digest()[:10]
        return [b / 255.0 for b in hash_bytes]
    
    def processar_documentos(self):
        """Processa todos os documentos simulados"""
        self.log_message("🚀 Iniciando processamento de documentos simulados")
        
        documentos_processados = []
        
        for i, doc_raw in enumerate(self.documentos_simulados, 1):
            self.log_message(f"📄 Processando documento {i}/{len(self.documentos_simulados)}")
            
            # Extrair metadados
            numero, ano = self.extrair_numero_ano(doc_raw['titulo'])
            tipo_documento = self.identificar_tipo_documento(doc_raw['titulo'])
            categoria = self.categorizar_documento(doc_raw['titulo'], doc_raw['conteudo'])
            hash_conteudo = self.calcular_hash(doc_raw['conteudo'])
            
            # Fragmentar texto
            chunks = self.fragmentar_texto(doc_raw['conteudo'])
            
            # Processar chunks para busca semântica
            chunks_processados = []
            for j, chunk in enumerate(chunks):
                embedding = self.simular_embedding(chunk)
                chunks_processados.append({
                    'chunk_numero': j,
                    'texto': chunk,
                    'embedding': embedding,
                    'tamanho': len(chunk)
                })
            
            documento_processado = {
                'id': i,
                'titulo': doc_raw['titulo'],
                'tipo_documento': tipo_documento,
                'numero': numero,
                'ano': ano,
                'fonte': doc_raw['fonte'],
                'data_publicacao': doc_raw['data_publicacao'],
                'categoria': categoria,
                'hash_conteudo': hash_conteudo,
                'conteudo_completo': doc_raw['conteudo'],
                'chunks': chunks_processados,
                'total_chunks': len(chunks_processados)
            }
            
            documentos_processados.append(documento_processado)
            
            self.log_message(f"✅ Documento processado: {tipo_documento} - {categoria}")
            self.log_message(f"   📊 {len(chunks_processados)} chunks gerados")
        
        return documentos_processados
    
    def simular_busca_semantica(self, documentos, pergunta):
        """Simula busca semântica"""
        self.log_message(f"🔍 Simulando busca para: '{pergunta}'")
        
        # Simular embedding da pergunta
        pergunta_embedding = self.simular_embedding(pergunta)
        
        # Calcular "similaridade" com cada chunk
        resultados = []
        
        for doc in documentos:
            for chunk in doc['chunks']:
                # Simular cálculo de similaridade (produto escalar simplificado)
                similaridade = sum(a * b for a, b in zip(pergunta_embedding, chunk['embedding']))
                
                if similaridade > 0.3:  # Threshold simulado
                    resultados.append({
                        'documento_id': doc['id'],
                        'documento_titulo': doc['titulo'],
                        'chunk_numero': chunk['chunk_numero'],
                        'texto': chunk['texto'],
                        'similaridade': similaridade,
                        'categoria': doc['categoria'],
                        'tipo_documento': doc['tipo_documento']
                    })
        
        # Ordenar por similaridade
        resultados.sort(key=lambda x: x['similaridade'], reverse=True)
        
        return resultados[:5]  # Top 5 resultados
    
    def simular_resposta_ia(self, pergunta, contexto_chunks):
        """Simula resposta da IA baseada no contexto"""
        self.log_message("🤖 Gerando resposta baseada no contexto encontrado...")
        
        # Simular resposta baseada nos chunks encontrados
        fontes = []
        for chunk in contexto_chunks:
            fontes.append(f"{chunk['documento_titulo']} (Chunk {chunk['chunk_numero']})")
        
        resposta = f"""
Baseado na legislação brasileira encontrada, posso responder sua pergunta sobre "{pergunta}":

{contexto_chunks[0]['texto'] if contexto_chunks else 'Nenhum contexto relevante encontrado.'}

**Fontes consultadas:**
{chr(10).join(f"- {fonte}" for fonte in fontes[:3])}

**Observação:** Esta resposta é baseada exclusivamente nos documentos oficiais encontrados na base de dados.
        """
        
        return resposta.strip()
    
    def demonstrar_funcionamento(self):
        """Demonstra o funcionamento completo da ferramenta"""
        self.log_message("🎯 DEMONSTRAÇÃO: TaxAI - Inteligência Artificial Tributária")
        self.log_message("=" * 60)
        
        # 1. Processar documentos
        documentos = self.processar_documentos()
        
        self.log_message(f"\n📊 ESTATÍSTICAS DO BANCO DE DADOS:")
        self.log_message(f"   - Total de documentos: {len(documentos)}")
        
        tipos = {}
        categorias = {}
        total_chunks = 0
        
        for doc in documentos:
            tipos[doc['tipo_documento']] = tipos.get(doc['tipo_documento'], 0) + 1
            categorias[doc['categoria']] = categorias.get(doc['categoria'], 0) + 1
            total_chunks += doc['total_chunks']
        
        self.log_message(f"   - Total de chunks: {total_chunks}")
        self.log_message(f"   - Tipos de documento: {dict(tipos)}")
        self.log_message(f"   - Categorias: {dict(categorias)}")
        
        # 2. Demonstrar buscas
        perguntas_teste = [
            "Como funciona o ICMS no comércio eletrônico?",
            "Quais são os valores para declaração do Imposto de Renda 2026?",
            "O que é necessário para licitações públicas?"
        ]
        
        for pergunta in perguntas_teste:
            self.log_message(f"\n" + "=" * 60)
            self.log_message(f"🔍 TESTE DE BUSCA: {pergunta}")
            self.log_message("=" * 60)
            
            # Buscar chunks relevantes
            resultados = self.simular_busca_semantica(documentos, pergunta)
            
            if resultados:
                self.log_message(f"✅ Encontrados {len(resultados)} resultados relevantes:")
                
                for i, resultado in enumerate(resultados[:3], 1):
                    self.log_message(f"\n📄 Resultado {i}:")
                    self.log_message(f"   Documento: {resultado['documento_titulo'][:80]}...")
                    self.log_message(f"   Categoria: {resultado['categoria']}")
                    self.log_message(f"   Similaridade: {resultado['similaridade']:.3f}")
                    self.log_message(f"   Trecho: {resultado['texto'][:200]}...")
                
                # Gerar resposta da IA
                resposta = self.simular_resposta_ia(pergunta, resultados)
                self.log_message(f"\n🤖 RESPOSTA DA IA:")
                self.log_message(resposta)
            else:
                self.log_message("❌ Nenhum resultado relevante encontrado")
        
        # 3. Salvar resultados
        resultado_demo = {
            'documentos_processados': len(documentos),
            'total_chunks': total_chunks,
            'tipos_documento': tipos,
            'categorias': categorias,
            'exemplos_busca': perguntas_teste,
            'timestamp': datetime.now().isoformat()
        }
        
        with open('demo_resultados.json', 'w', encoding='utf-8') as f:
            json.dump(resultado_demo, f, ensure_ascii=False, indent=2)
        
        self.log_message(f"\n💾 Resultados da demonstração salvos em 'demo_resultados.json'")
        self.log_message("\n🎉 Demonstração concluída com sucesso!")
        self.log_message("\n📋 PRÓXIMOS PASSOS:")
        self.log_message("   1. Deploy da infraestrutura AWS")
        self.log_message("   2. Implementação do scraper real do DOU")
        self.log_message("   3. Integração com modelos de IA (OpenAI/Llama)")
        self.log_message("   4. Desenvolvimento da API e interface web")

def main():
    """Função principal"""
    demo = DemoFerramentaIA()
    demo.demonstrar_funcionamento()

if __name__ == "__main__":
    main()
