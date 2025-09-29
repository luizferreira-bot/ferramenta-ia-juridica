#!/usr/bin/env python3
"""
Plano de Expansão Massiva da Base de Dados Jurídica
Cobertura completa: Federal, Estadual (27), Municipal (5570), Previdenciária e Reforma Tributária
"""

import json
import os
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List, Dict, Any
import sqlite3

@dataclass
class FonteJuridica:
    nome: str
    tipo: str  # federal, estadual, municipal, previdenciario
    url_base: str
    estimativa_docs: int
    prioridade: int
    periodo_historico_anos: int
    frequencia_atualizacao: str  # diaria, semanal, mensal
    complexidade: str  # baixa, media, alta
    recursos_necessarios: str

class PlanoExpansaoMassiva:
    def __init__(self):
        self.fontes_tributarias = self.definir_fontes_completas()
        self.reforma_tributaria = self.definir_reforma_tributaria()
        self.cronograma_execucao = []
        
    def log_message(self, message):
        """Log com timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def definir_fontes_completas(self) -> List[FonteJuridica]:
        """Define todas as fontes jurídicas do Brasil"""
        fontes = []
        
        # === FONTES FEDERAIS ===
        fontes_federais = [
            FonteJuridica(
                nome="Diário Oficial da União (DOU)",
                tipo="federal",
                url_base="https://www.in.gov.br/consulta",
                estimativa_docs=50000,  # Últimos 5 anos
                prioridade=1,
                periodo_historico_anos=5,
                frequencia_atualizacao="diaria",
                complexidade="media",
                recursos_necessarios="Scraping avançado, processamento de PDF"
            ),
            FonteJuridica(
                nome="Receita Federal do Brasil",
                tipo="federal",
                url_base="https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/legislacao",
                estimativa_docs=15000,
                prioridade=1,
                periodo_historico_anos=10,
                frequencia_atualizacao="semanal",
                complexidade="alta",
                recursos_necessarios="API específica, múltiplos formatos"
            ),
            FonteJuridica(
                nome="Supremo Tribunal Federal (STF)",
                tipo="federal",
                url_base="https://portal.stf.jus.br",
                estimativa_docs=25000,
                prioridade=2,
                periodo_historico_anos=10,
                frequencia_atualizacao="diaria",
                complexidade="alta",
                recursos_necessarios="API jurisprudência, processamento complexo"
            ),
            FonteJuridica(
                nome="Superior Tribunal de Justiça (STJ)",
                tipo="federal",
                url_base="https://www.stj.jus.br",
                estimativa_docs=30000,
                prioridade=2,
                periodo_historico_anos=10,
                frequencia_atualizacao="diaria",
                complexidade="alta",
                recursos_necessarios="Sistema próprio de busca"
            ),
            FonteJuridica(
                nome="Tribunal Superior do Trabalho (TST)",
                tipo="federal",
                url_base="https://www.tst.jus.br",
                estimativa_docs=20000,
                prioridade=3,
                periodo_historico_anos=5,
                frequencia_atualizacao="diaria",
                complexidade="media",
                recursos_necessarios="Jurisprudência trabalhista"
            ),
            FonteJuridica(
                nome="Conselho Nacional de Justiça (CNJ)",
                tipo="federal",
                url_base="https://www.cnj.jus.br",
                estimativa_docs=8000,
                prioridade=3,
                periodo_historico_anos=5,
                frequencia_atualizacao="semanal",
                complexidade="media",
                recursos_necessarios="Resoluções e normativas"
            ),
            FonteJuridica(
                nome="Banco Central do Brasil",
                tipo="federal",
                url_base="https://www.bcb.gov.br/estabilidadefinanceira/buscanormas",
                estimativa_docs=12000,
                prioridade=2,
                periodo_historico_anos=10,
                frequencia_atualizacao="semanal",
                complexidade="media",
                recursos_necessarios="Normas financeiras"
            ),
            FonteJuridica(
                nome="Comissão de Valores Mobiliários (CVM)",
                tipo="federal",
                url_base="https://www.gov.br/cvm/pt-br",
                estimativa_docs=5000,
                prioridade=3,
                periodo_historico_anos=5,
                frequencia_atualizacao="semanal",
                complexidade="media",
                recursos_necessarios="Instruções CVM"
            )
        ]
        
        # === FONTES PREVIDENCIÁRIAS ===
        fontes_previdenciarias = [
            FonteJuridica(
                nome="Instituto Nacional do Seguro Social (INSS)",
                tipo="previdenciario",
                url_base="https://www.gov.br/inss/pt-br",
                estimativa_docs=8000,
                prioridade=1,
                periodo_historico_anos=5,
                frequencia_atualizacao="semanal",
                complexidade="alta",
                recursos_necessarios="Instruções normativas, manuais"
            ),
            FonteJuridica(
                nome="Ministério da Previdência Social",
                tipo="previdenciario",
                url_base="https://www.gov.br/previdencia/pt-br",
                estimativa_docs=3000,
                prioridade=2,
                periodo_historico_anos=5,
                frequencia_atualizacao="mensal",
                complexidade="media",
                recursos_necessarios="Portarias e decretos"
            ),
            FonteJuridica(
                nome="Conselho Nacional de Previdência Social",
                tipo="previdenciario",
                url_base="https://www.gov.br/previdencia/pt-br/acesso-a-informacao/institucional/cnps",
                estimativa_docs=1500,
                prioridade=3,
                periodo_historico_anos=3,
                frequencia_atualizacao="mensal",
                complexidade="baixa",
                recursos_necessarios="Resoluções CNPS"
            )
        ]
        
        # === FONTES ESTADUAIS (27 ESTADOS) ===
        estados = [
            "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", 
            "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", 
            "RS", "RO", "RR", "SC", "SP", "SE", "TO"
        ]
        
        fontes_estaduais = []
        for estado in estados:
            # Diário Oficial Estadual
            fontes_estaduais.append(FonteJuridica(
                nome=f"Diário Oficial do Estado de {estado}",
                tipo="estadual",
                url_base=f"https://doe.{estado.lower()}.gov.br",  # URL genérica
                estimativa_docs=2000,  # Por estado
                prioridade=4,
                periodo_historico_anos=3,
                frequencia_atualizacao="diaria",
                complexidade="media",
                recursos_necessarios="Scraping específico por estado"
            ))
            
            # Tribunal de Justiça Estadual
            fontes_estaduais.append(FonteJuridica(
                nome=f"Tribunal de Justiça de {estado}",
                tipo="estadual",
                url_base=f"https://www.tj{estado.lower()}.jus.br",
                estimativa_docs=5000,  # Por estado
                prioridade=5,
                periodo_historico_anos=2,
                frequencia_atualizacao="diaria",
                complexidade="alta",
                recursos_necessarios="Jurisprudência estadual"
            ))
            
            # Secretaria da Fazenda Estadual
            fontes_estaduais.append(FonteJuridica(
                nome=f"Secretaria da Fazenda de {estado}",
                tipo="estadual",
                url_base=f"https://fazenda.{estado.lower()}.gov.br",
                estimativa_docs=1000,  # Por estado
                prioridade=3,
                periodo_historico_anos=3,
                frequencia_atualizacao="semanal",
                complexidade="media",
                recursos_necessarios="Legislação tributária estadual"
            ))
        
        # === FONTES MUNICIPAIS (PRINCIPAIS) ===
        # Focar nas 100 maiores cidades primeiro
        principais_municipios = [
            {"nome": "São Paulo", "uf": "SP", "pop": 12000000},
            {"nome": "Rio de Janeiro", "uf": "RJ", "pop": 6700000},
            {"nome": "Brasília", "uf": "DF", "pop": 3000000},
            {"nome": "Salvador", "uf": "BA", "pop": 2900000},
            {"nome": "Fortaleza", "uf": "CE", "pop": 2700000},
            {"nome": "Belo Horizonte", "uf": "MG", "pop": 2500000},
            {"nome": "Manaus", "uf": "AM", "pop": 2200000},
            {"nome": "Curitiba", "uf": "PR", "pop": 1900000},
            {"nome": "Recife", "uf": "PE", "pop": 1650000},
            {"nome": "Goiânia", "uf": "GO", "pop": 1500000}
            # ... expandir para top 100
        ]
        
        fontes_municipais = []
        for municipio in principais_municipios:
            fontes_municipais.append(FonteJuridica(
                nome=f"Diário Oficial de {municipio['nome']}/{municipio['uf']}",
                tipo="municipal",
                url_base=f"https://dom.{municipio['nome'].lower().replace(' ', '')}.{municipio['uf'].lower()}.gov.br",
                estimativa_docs=500,  # Por município
                prioridade=6,
                periodo_historico_anos=2,
                frequencia_atualizacao="diaria",
                complexidade="alta",
                recursos_necessarios="Scraping municipal específico"
            ))
        
        # Consolidar todas as fontes
        fontes.extend(fontes_federais)
        fontes.extend(fontes_previdenciarias)
        fontes.extend(fontes_estaduais)
        fontes.extend(fontes_municipais)
        
        return fontes
    
    def definir_reforma_tributaria(self) -> Dict[str, Any]:
        """Define estratégia específica para Reforma Tributária"""
        return {
            "nome": "Reforma Tributária - Emenda Constitucional 132/2023",
            "importancia": "CRÍTICA",
            "impacto": "Maior mudança tributária em 30 anos",
            "fontes_especificas": [
                {
                    "nome": "Emenda Constitucional 132/2023",
                    "url": "https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc132.htm",
                    "status": "Promulgada",
                    "prioridade": "MÁXIMA"
                },
                {
                    "nome": "Projeto de Lei Complementar da Reforma",
                    "url": "https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2381200",
                    "status": "Em tramitação",
                    "prioridade": "MÁXIMA"
                },
                {
                    "nome": "Comitê Gestor do IBS",
                    "url": "https://www.gov.br/fazenda/pt-br/assuntos/reforma-tributaria",
                    "status": "Em formação",
                    "prioridade": "ALTA"
                }
            ],
            "documentos_chave": [
                "Emenda Constitucional 132/2023",
                "PLP 68/2024 (Regulamentação)",
                "Estudos técnicos do Ministério da Fazenda",
                "Pareceres do Comitê Gestor",
                "Instruções normativas de transição",
                "Cronograma de implementação",
                "Tabelas de conversão ICMS/ISS para IBS",
                "Regras de transição por setor"
            ],
            "cronograma_implementacao": {
                "2024": "Aprovação da regulamentação",
                "2025": "Início da transição",
                "2026": "Implementação gradual",
                "2027": "Plena vigência do IBS",
                "2033": "Conclusão da transição"
            },
            "estimativa_documentos": 5000,
            "frequencia_monitoramento": "DIÁRIA",
            "alertas_automaticos": True
        }
    
    def calcular_estimativas_totais(self) -> Dict[str, Any]:
        """Calcula estimativas totais da expansão"""
        total_docs = sum(fonte.estimativa_docs for fonte in self.fontes_tributarias)
        total_docs += self.reforma_tributaria["estimativa_documentos"]
        
        # Estimativas por tipo
        por_tipo = {}
        for fonte in self.fontes_tributarias:
            if fonte.tipo not in por_tipo:
                por_tipo[fonte.tipo] = {"fontes": 0, "documentos": 0}
            por_tipo[fonte.tipo]["fontes"] += 1
            por_tipo[fonte.tipo]["documentos"] += fonte.estimativa_docs
        
        # Estimativas por prioridade
        por_prioridade = {}
        for fonte in self.fontes_tributarias:
            if fonte.prioridade not in por_prioridade:
                por_prioridade[fonte.prioridade] = {"fontes": 0, "documentos": 0}
            por_prioridade[fonte.prioridade]["fontes"] += 1
            por_prioridade[fonte.prioridade]["documentos"] += fonte.estimativa_docs
        
        # Estimativas de tempo e recursos
        tempo_estimado_meses = {
            1: 2,   # Prioridade 1: 2 meses
            2: 4,   # Prioridade 2: 4 meses
            3: 6,   # Prioridade 3: 6 meses
            4: 12,  # Prioridade 4: 12 meses (estaduais)
            5: 18,  # Prioridade 5: 18 meses (TJs estaduais)
            6: 24   # Prioridade 6: 24 meses (municipais)
        }
        
        return {
            "total_fontes": len(self.fontes_tributarias),
            "total_documentos_estimados": total_docs,
            "documentos_por_tipo": por_tipo,
            "documentos_por_prioridade": por_prioridade,
            "tempo_total_estimado_meses": max(tempo_estimado_meses.values()),
            "reforma_tributaria": self.reforma_tributaria["estimativa_documentos"]
        }
    
    def criar_cronograma_execucao(self) -> List[Dict[str, Any]]:
        """Cria cronograma detalhado de execução"""
        cronograma = []
        
        # Fase 1: Federal + Previdenciário + Reforma Tributária (0-3 meses)
        fontes_fase1 = [f for f in self.fontes_tributarias if f.tipo in ["federal", "previdenciario"] and f.prioridade <= 2]
        fase1 = {
            "fase": 1,
            "nome": "Base Federal e Previdenciária + Reforma Tributária",
            "duracao_meses": 3,
            "prioridade": "CRÍTICA",
            "total_fontes": len(fontes_fase1),
            "fontes_principais": [f.nome for f in fontes_fase1[:5]],
            "documentos_estimados": sum(f.estimativa_docs for f in self.fontes_tributarias if f.tipo in ["federal", "previdenciario"] and f.prioridade <= 2) + 5000,
            "recursos_necessarios": [
                "4 desenvolvedores sênior",
                "2 especialistas tributários",
                "Infraestrutura AWS escalável",
                "Monitoramento 24/7"
            ],
            "entregaveis": [
                "100% da legislação federal prioritária",
                "100% da legislação previdenciária",
                "100% dos documentos da Reforma Tributária",
                "Sistema de alertas automáticos",
                "API completa funcionando"
            ]
        }
        
        # Fase 2: Complemento Federal + Tribunais Superiores (3-6 meses)
        fontes_fase2 = [f for f in self.fontes_tributarias if f.tipo == "federal" and f.prioridade == 3]
        fase2 = {
            "fase": 2,
            "nome": "Tribunais Superiores e Órgãos Reguladores",
            "duracao_meses": 3,
            "prioridade": "ALTA",
            "total_fontes": len(fontes_fase2),
            "fontes_principais": [f.nome for f in fontes_fase2],
            "documentos_estimados": sum(f.estimativa_docs for f in self.fontes_tributarias if f.tipo == "federal" and f.prioridade == 3),
            "recursos_necessarios": [
                "6 desenvolvedores",
                "3 especialistas tributários",
                "Processamento de jurisprudência",
                "Machine Learning para categorização"
            ],
            "entregaveis": [
                "Jurisprudência completa STF/STJ/TST",
                "Normas de órgãos reguladores",
                "Sistema de busca jurisprudencial",
                "Categorização automática avançada"
            ]
        }
        
        # Fase 3: Legislação Estadual (6-12 meses)
        fontes_fase3 = [f for f in self.fontes_tributarias if f.tipo == "estadual"]
        fase3 = {
            "fase": 3,
            "nome": "Legislação Estadual (27 Estados)",
            "duracao_meses": 6,
            "prioridade": "MÉDIA",
            "total_fontes": len(fontes_fase3),
            "fontes_principais": ["Diários Oficiais Estaduais", "Tribunais de Justiça", "Secretarias da Fazenda"],
            "documentos_estimados": sum(f.estimativa_docs for f in self.fontes_tributarias if f.tipo == "estadual"),
            "recursos_necessarios": [
                "8 desenvolvedores",
                "4 especialistas tributários regionais",
                "Scrapers especializados por estado",
                "Processamento paralelo massivo"
            ],
            "entregaveis": [
                "Diários Oficiais de todos os 27 estados",
                "Legislação tributária estadual completa",
                "Jurisprudência dos TJs principais",
                "Mapa interativo da legislação"
            ]
        }
        
        # Fase 4: Legislação Municipal (12-24 meses)
        fontes_fase4 = [f for f in self.fontes_tributarias if f.tipo == "municipal"]
        fase4 = {
            "fase": 4,
            "nome": "Legislação Municipal (Top 100 cidades)",
            "duracao_meses": 12,
            "prioridade": "BAIXA",
            "total_fontes": len(fontes_fase4),
            "fontes_principais": ["Diários Oficiais Municipais", "Códigos Tributários", "Leis Orgânicas"],
            "documentos_estimados": sum(f.estimativa_docs for f in self.fontes_tributarias if f.tipo == "municipal"),
            "recursos_necessarios": [
                "10 desenvolvedores",
                "5 especialistas municipais",
                "Infraestrutura distribuída",
                "Parcerias com prefeituras"
            ],
            "entregaveis": [
                "Legislação das 100 maiores cidades",
                "Sistema de busca municipal",
                "Comparativo entre municípios",
                "API para integração municipal"
            ]
        }
        
        cronograma = [fase1, fase2, fase3, fase4]
        
        # Adicionar marcos da Reforma Tributária
        marcos_reforma = {
            "nome": "Marcos da Reforma Tributária",
            "tipo": "monitoramento_continuo",
            "alertas": [
                {"data": "2024-12-31", "evento": "Prazo final regulamentação"},
                {"data": "2025-01-01", "evento": "Início período de transição"},
                {"data": "2026-01-01", "evento": "Implementação gradual IBS"},
                {"data": "2027-01-01", "evento": "Plena vigência IBS"}
            ],
            "monitoramento": "DIÁRIO",
            "prioridade": "MÁXIMA"
        }
        
        return cronograma, marcos_reforma
    
    def calcular_investimento_necessario(self) -> Dict[str, Any]:
        """Calcula investimento necessário para expansão"""
        
        # Custos por fase
        custos_desenvolvimento = {
            "fase_1": {
                "equipe_mensal": 50000,  # 6 pessoas x 3 meses
                "infraestrutura_mensal": 5000,
                "ferramentas_licencas": 10000,
                "total_3_meses": 195000
            },
            "fase_2": {
                "equipe_mensal": 70000,  # 9 pessoas x 3 meses
                "infraestrutura_mensal": 8000,
                "ferramentas_licencas": 15000,
                "total_3_meses": 279000
            },
            "fase_3": {
                "equipe_mensal": 90000,  # 12 pessoas x 6 meses
                "infraestrutura_mensal": 12000,
                "ferramentas_licencas": 20000,
                "total_6_meses": 732000
            },
            "fase_4": {
                "equipe_mensal": 120000,  # 15 pessoas x 12 meses
                "infraestrutura_mensal": 20000,
                "ferramentas_licencas": 30000,
                "total_12_meses": 2040000
            }
        }
        
        # Custos operacionais anuais
        custos_operacionais = {
            "infraestrutura_aws": 120000,  # $10k/mês
            "equipe_manutencao": 600000,   # 5 pessoas
            "licencas_software": 60000,
            "monitoramento_alertas": 24000,
            "backup_seguranca": 36000,
            "total_anual": 840000
        }
        
        # ROI estimado
        roi_estimado = {
            "usuarios_ano_1": 1000,
            "ticket_medio_mensal": 297,
            "receita_anual_ano_1": 3564000,
            "usuarios_ano_2": 5000,
            "receita_anual_ano_2": 17820000,
            "usuarios_ano_3": 15000,
            "receita_anual_ano_3": 53460000
        }
        
        total_investimento = sum(fase["total_3_meses"] if "total_3_meses" in fase else 
                               fase["total_6_meses"] if "total_6_meses" in fase else 
                               fase["total_12_meses"] for fase in custos_desenvolvimento.values())
        
        return {
            "investimento_total_desenvolvimento": total_investimento,
            "custos_por_fase": custos_desenvolvimento,
            "custos_operacionais_anuais": custos_operacionais,
            "roi_projetado": roi_estimado,
            "payback_estimado_meses": 8,
            "valor_presente_liquido_3_anos": 45000000
        }
    
    def gerar_relatorio_expansao(self):
        """Gera relatório completo da expansão"""
        self.log_message("📊 Gerando relatório de expansão massiva...")
        
        estimativas = self.calcular_estimativas_totais()
        cronograma, marcos_reforma = self.criar_cronograma_execucao()
        investimento = self.calcular_investimento_necessario()
        
        relatorio = {
            "titulo": "Plano de Expansão Massiva - Base Jurídica Completa do Brasil",
            "data_criacao": datetime.now().isoformat(),
            "resumo_executivo": {
                "objetivo": "Criar a maior e mais completa base de dados tributários do Brasil",
                "escopo": "Federal + 27 Estados + 100 Municípios + Previdenciário + Reforma Tributária",
                "total_fontes": estimativas["total_fontes"],
                "total_documentos": estimativas["total_documentos_estimados"],
                "tempo_execucao_meses": 24,
                "investimento_total": investimento["investimento_total_desenvolvimento"]
            },
            "detalhamento_por_tipo": estimativas["documentos_por_tipo"],
            "cronograma_execucao": cronograma,
            "marcos_reforma_tributaria": marcos_reforma,
            "investimento_detalhado": investimento,
            "diferenciais_competitivos": [
                "Única base com cobertura 100% do território nacional",
                "Monitoramento em tempo real da Reforma Tributária",
                "Jurisprudência completa de todos os tribunais",
                "Legislação municipal das principais cidades",
                "Sistema de alertas automáticos para mudanças",
                "API completa para integração",
                "Busca por IA em linguagem natural",
                "Categorização automática por área jurídica"
            ],
            "riscos_e_mitigacoes": [
                {
                    "risco": "Mudanças frequentes na legislação",
                    "mitigacao": "Sistema de monitoramento automático 24/7"
                },
                {
                    "risco": "Complexidade técnica dos scrapers",
                    "mitigacao": "Equipe especializada + ferramentas robustas"
                },
                {
                    "risco": "Variação de formatos por estado/município",
                    "mitigacao": "Processamento adaptativo + ML"
                },
                {
                    "risco": "Volume de dados muito grande",
                    "mitigacao": "Infraestrutura cloud escalável"
                }
            ],
            "metricas_sucesso": [
                "95% de cobertura da legislação federal",
                "90% de cobertura da legislação estadual",
                "80% de cobertura da legislação municipal",
                "100% de cobertura da Reforma Tributária",
                "Tempo de resposta < 2 segundos",
                "Disponibilidade > 99.9%",
                "Satisfação do usuário > 4.5/5"
            ]
        }
        
        # Salvar relatório
        with open('relatorio_expansao_massiva.json', 'w', encoding='utf-8') as f:
            json.dump(relatorio, f, ensure_ascii=False, indent=2)
        
        return relatorio
    
    def mostrar_resumo_executivo(self, relatorio):
        """Mostra resumo executivo do plano"""
        self.log_message("\n" + "=" * 80)
        self.log_message("🚀 PLANO DE EXPANSÃO MASSIVA - BASE JURÍDICA COMPLETA DO BRASIL")
        self.log_message("=" * 80)
        
        resumo = relatorio["resumo_executivo"]
        
        self.log_message(f"🎯 OBJETIVO: {resumo['objetivo']}")
        self.log_message(f"📊 ESCOPO: {resumo['escopo']}")
        self.log_message(f"📈 NÚMEROS:")
        self.log_message(f"   - {resumo['total_fontes']} fontes jurídicas")
        self.log_message(f"   - {resumo['total_documentos']:,} documentos estimados")
        self.log_message(f"   - {resumo['tempo_execucao_meses']} meses de execução")
        self.log_message(f"   - R$ {resumo['investimento_total']:,} de investimento")
        
        self.log_message(f"\n📋 CRONOGRAMA POR FASE:")
        for fase in relatorio["cronograma_execucao"]:
            self.log_message(f"   Fase {fase['fase']}: {fase['nome']}")
            self.log_message(f"   ⏱️  {fase['duracao_meses']} meses | 📄 {fase['documentos_estimados']:,} docs | 🔥 {fase['prioridade']}")
        
        self.log_message(f"\n🏛️ REFORMA TRIBUTÁRIA - MONITORAMENTO ESPECIAL:")
        reforma = relatorio["marcos_reforma_tributaria"]
        self.log_message(f"   📅 Monitoramento: {reforma['monitoramento']}")
        self.log_message(f"   🚨 Alertas automáticos para marcos importantes")
        self.log_message(f"   📊 5.000+ documentos específicos da reforma")
        
        self.log_message(f"\n💰 RETORNO DO INVESTIMENTO:")
        roi = relatorio["investimento_detalhado"]["roi_projetado"]
        self.log_message(f"   Ano 1: {roi['usuarios_ano_1']:,} usuários → R$ {roi['receita_anual_ano_1']:,}")
        self.log_message(f"   Ano 2: {roi['usuarios_ano_2']:,} usuários → R$ {roi['receita_anual_ano_2']:,}")
        self.log_message(f"   Ano 3: {roi['usuarios_ano_3']:,} usuários → R$ {roi['receita_anual_ano_3']:,}")
        
        self.log_message(f"\n🏆 DIFERENCIAIS COMPETITIVOS:")
        for diferencial in relatorio["diferenciais_competitivos"][:5]:
            self.log_message(f"   ✓ {diferencial}")
        
        self.log_message(f"\n📊 MÉTRICAS DE SUCESSO:")
        for metrica in relatorio["metricas_sucesso"][:4]:
            self.log_message(f"   🎯 {metrica}")
        
        self.log_message(f"\n💾 Relatório completo salvo em: relatorio_expansao_massiva.json")
        self.log_message("=" * 80)

def main():
    """Função principal"""
    plano = PlanoExpansaoMassiva()
    
    print("🚀 Iniciando planejamento de expansão massiva...")
    
    # Gerar relatório completo
    relatorio = plano.gerar_relatorio_expansao()
    
    # Mostrar resumo executivo
    plano.mostrar_resumo_executivo(relatorio)
    
    print("\n🎉 Plano de expansão massiva concluído!")
    print("📋 Próximo passo: Aprovação para início da Fase 1")

if __name__ == "__main__":
    main()
