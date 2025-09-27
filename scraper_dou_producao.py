#!/usr/bin/env python3
"""
Scraper DOU de Produção - Implementação Real
Scraper robusto e escalável para coleta do Diário Oficial da União
"""

import asyncio
import aiohttp
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from bs4 import BeautifulSoup
import random
import time
import json
import logging
import hashlib
import sqlite3
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any
import re
import os
from urllib.parse import urljoin, urlparse
import requests
from fake_useragent import UserAgent

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_dou.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class DocumentoDOU:
    titulo: str
    tipo: str
    orgao: str
    data_publicacao: str
    secao: str
    edicao: str
    url_original: str
    conteudo_completo: str
    numero_documento: str
    hash_conteudo: str
    data_coleta: str
    metadados: Dict[str, Any]

class ScraperDOUProducao:
    def __init__(self, config_file: str = "config_scraper.json"):
        self.config = self.carregar_configuracao(config_file)
        self.proxies = self.carregar_proxies()
        self.user_agent = UserAgent()
        self.session = requests.Session()
        self.driver = None
        self.documentos_coletados = []
        self.estatisticas = {
            "total_processados": 0,
            "sucessos": 0,
            "erros": 0,
            "duplicatas": 0,
            "tempo_inicio": None,
            "tempo_fim": None
        }
        
        # Configurar banco de dados
        self.setup_database()
        
    def carregar_configuracao(self, config_file: str) -> Dict[str, Any]:
        """Carrega configuração do scraper"""
        config_default = {
            "dou": {
                "base_url": "https://www.in.gov.br",
                "consulta_url": "https://www.in.gov.br/consulta",
                "timeout": 30,
                "delay_min": 2,
                "delay_max": 5,
                "max_retries": 3,
                "secoes": ["1", "2", "3"],  # Seções do DOU
                "tipos_documento": [
                    "Lei", "Decreto", "Medida Provisória", "Portaria",
                    "Instrução Normativa", "Resolução", "Circular"
                ]
            },
            "selenium": {
                "headless": True,
                "window_size": "1920,1080",
                "page_load_timeout": 30,
                "implicit_wait": 10
            },
            "anti_detection": {
                "rotate_user_agent": True,
                "rotate_proxy": True,
                "random_delays": True,
                "stealth_mode": True
            }
        }
        
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                config_loaded = json.load(f)
                # Merge com configuração default
                config_default.update(config_loaded)
        
        return config_default
    
    def carregar_proxies(self) -> List[str]:
        """Carrega lista de proxies (implementar integração com serviço de proxy)"""
        # Em produção, integrar com Bright Data, Oxylabs, etc.
        proxies = []
        
        # Exemplo de proxies (substituir por serviço real)
        proxy_file = "proxies.txt"
        if os.path.exists(proxy_file):
            with open(proxy_file, 'r') as f:
                proxies = [line.strip() for line in f if line.strip()]
        
        return proxies
    
    def setup_database(self):
        """Configura banco de dados SQLite para armazenamento"""
        self.db_path = "dou_documentos.db"
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documentos_dou (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                tipo TEXT,
                orgao TEXT,
                data_publicacao DATE,
                secao TEXT,
                edicao TEXT,
                url_original TEXT,
                conteudo_completo TEXT,
                numero_documento TEXT,
                hash_conteudo TEXT UNIQUE,
                data_coleta TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadados TEXT,
                status_processamento TEXT DEFAULT 'coletado'
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_hash_conteudo ON documentos_dou(hash_conteudo)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_data_publicacao ON documentos_dou(data_publicacao)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_tipo ON documentos_dou(tipo)
        """)
        
        conn.commit()
        conn.close()
        
        logger.info("✅ Banco de dados configurado")
    
    def setup_selenium(self) -> webdriver.Chrome:
        """Configura Selenium com anti-detecção"""
        options = Options()
        
        # Configurações básicas
        if self.config["selenium"]["headless"]:
            options.add_argument('--headless')
        
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-plugins')
        options.add_argument('--disable-images')  # Economizar banda
        options.add_argument(f'--window-size={self.config["selenium"]["window_size"]}')
        
        # Anti-detecção
        if self.config["anti_detection"]["stealth_mode"]:
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
        
        # User Agent
        if self.config["anti_detection"]["rotate_user_agent"]:
            user_agent = self.user_agent.random
            options.add_argument(f'--user-agent={user_agent}')
            logger.info(f"🔄 User Agent: {user_agent[:50]}...")
        
        # Proxy
        if self.config["anti_detection"]["rotate_proxy"] and self.proxies:
            proxy = random.choice(self.proxies)
            options.add_argument(f'--proxy-server={proxy}')
            logger.info(f"🔄 Proxy: {proxy}")
        
        try:
            driver = webdriver.Chrome(options=options)
            
            # Configurações adicionais anti-detecção
            if self.config["anti_detection"]["stealth_mode"]:
                driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                    "userAgent": driver.execute_script("return navigator.userAgent").replace("Headless", "")
                })
            
            # Timeouts
            driver.set_page_load_timeout(self.config["selenium"]["page_load_timeout"])
            driver.implicitly_wait(self.config["selenium"]["implicit_wait"])
            
            return driver
            
        except Exception as e:
            logger.error(f"❌ Erro ao configurar Selenium: {e}")
            raise
    
    def delay_aleatorio(self):
        """Aplica delay aleatório entre requests"""
        if self.config["anti_detection"]["random_delays"]:
            delay = random.uniform(
                self.config["dou"]["delay_min"],
                self.config["dou"]["delay_max"]
            )
            time.sleep(delay)
    
    def gerar_hash_conteudo(self, conteudo: str) -> str:
        """Gera hash MD5 do conteúdo para deduplicação"""
        return hashlib.md5(conteudo.encode('utf-8')).hexdigest()
    
    def documento_ja_existe(self, hash_conteudo: str) -> bool:
        """Verifica se documento já existe no banco"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM documentos_dou WHERE hash_conteudo = ?", (hash_conteudo,))
        existe = cursor.fetchone() is not None
        
        conn.close()
        return existe
    
    def salvar_documento(self, documento: DocumentoDOU) -> bool:
        """Salva documento no banco de dados"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR IGNORE INTO documentos_dou 
                (titulo, tipo, orgao, data_publicacao, secao, edicao, url_original,
                 conteudo_completo, numero_documento, hash_conteudo, metadados)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                documento.titulo,
                documento.tipo,
                documento.orgao,
                documento.data_publicacao,
                documento.secao,
                documento.edicao,
                documento.url_original,
                documento.conteudo_completo,
                documento.numero_documento,
                documento.hash_conteudo,
                json.dumps(documento.metadados)
            ))
            
            sucesso = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if sucesso:
                logger.info(f"✅ Documento salvo: {documento.titulo[:50]}...")
            else:
                logger.warning(f"⚠️ Documento duplicado: {documento.titulo[:50]}...")
                self.estatisticas["duplicatas"] += 1
            
            return sucesso
            
        except Exception as e:
            logger.error(f"❌ Erro ao salvar documento: {e}")
            return False
    
    def extrair_metadados_dou(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extrai metadados específicos do DOU"""
        metadados = {
            "url_fonte": url,
            "data_extracao": datetime.now().isoformat(),
            "secao_dou": None,
            "edicao_dou": None,
            "pagina": None,
            "assinatura": None,
            "cargo_assinante": None
        }
        
        try:
            # Extrair seção
            secao_elem = soup.find('span', class_='secao') or soup.find(text=re.compile(r'Seção \d'))
            if secao_elem:
                secao_match = re.search(r'Seção (\d)', str(secao_elem))
                if secao_match:
                    metadados["secao_dou"] = secao_match.group(1)
            
            # Extrair edição
            edicao_elem = soup.find('span', class_='edicao') or soup.find(text=re.compile(r'Edição \d+'))
            if edicao_elem:
                edicao_match = re.search(r'Edição (\d+)', str(edicao_elem))
                if edicao_match:
                    metadados["edicao_dou"] = edicao_match.group(1)
            
            # Extrair página
            pagina_elem = soup.find('span', class_='pagina') or soup.find(text=re.compile(r'Página \d+'))
            if pagina_elem:
                pagina_match = re.search(r'Página (\d+)', str(pagina_elem))
                if pagina_match:
                    metadados["pagina"] = pagina_match.group(1)
            
            # Extrair assinatura (último parágrafo geralmente)
            paragrafos = soup.find_all('p')
            if paragrafos:
                ultimo_paragrafo = paragrafos[-1].get_text().strip()
                if len(ultimo_paragrafo) < 200 and any(palavra in ultimo_paragrafo.lower() for palavra in ['ministro', 'secretário', 'diretor', 'presidente']):
                    metadados["assinatura"] = ultimo_paragrafo
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao extrair metadados: {e}")
        
        return metadados
    
    def processar_documento_dou(self, elemento_doc, base_url: str) -> Optional[DocumentoDOU]:
        """Processa um elemento de documento do DOU"""
        try:
            # Extrair informações básicas
            titulo_elem = elemento_doc.find('h3') or elemento_doc.find('h2') or elemento_doc.find('.titulo')
            if not titulo_elem:
                return None
            
            titulo = titulo_elem.get_text().strip()
            
            # Extrair URL do documento
            link_elem = elemento_doc.find('a', href=True)
            if not link_elem:
                return None
            
            url_documento = urljoin(base_url, link_elem['href'])
            
            # Extrair tipo de documento
            tipo = "Documento"
            for tipo_conhecido in self.config["dou"]["tipos_documento"]:
                if tipo_conhecido.lower() in titulo.lower():
                    tipo = tipo_conhecido
                    break
            
            # Extrair órgão
            orgao_elem = elemento_doc.find('.orgao') or elemento_doc.find('.ministerio')
            orgao = orgao_elem.get_text().strip() if orgao_elem else "Não identificado"
            
            # Extrair data de publicação
            data_elem = elemento_doc.find('.data') or elemento_doc.find('[data-date]')
            data_publicacao = datetime.now().strftime('%Y-%m-%d')
            if data_elem:
                data_text = data_elem.get_text().strip()
                # Tentar extrair data no formato brasileiro
                data_match = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', data_text)
                if data_match:
                    dia, mes, ano = data_match.groups()
                    data_publicacao = f"{ano}-{mes.zfill(2)}-{dia.zfill(2)}"
            
            # Coletar conteúdo completo
            conteudo_completo = self.coletar_conteudo_completo(url_documento)
            if not conteudo_completo:
                return None
            
            # Gerar hash para deduplicação
            hash_conteudo = self.gerar_hash_conteudo(conteudo_completo)
            
            # Verificar se já existe
            if self.documento_ja_existe(hash_conteudo):
                return None
            
            # Extrair metadados adicionais
            soup_doc = BeautifulSoup(conteudo_completo, 'html.parser')
            metadados = self.extrair_metadados_dou(soup_doc, url_documento)
            
            # Extrair número do documento
            numero_match = re.search(r'n[ºo°]\s*(\d+)', titulo, re.IGNORECASE)
            numero_documento = numero_match.group(1) if numero_match else ""
            
            documento = DocumentoDOU(
                titulo=titulo,
                tipo=tipo,
                orgao=orgao,
                data_publicacao=data_publicacao,
                secao=metadados.get("secao_dou", "1"),
                edicao=metadados.get("edicao_dou", ""),
                url_original=url_documento,
                conteudo_completo=conteudo_completo,
                numero_documento=numero_documento,
                hash_conteudo=hash_conteudo,
                data_coleta=datetime.now().isoformat(),
                metadados=metadados
            )
            
            return documento
            
        except Exception as e:
            logger.error(f"❌ Erro ao processar documento: {e}")
            return None
    
    def coletar_conteudo_completo(self, url: str) -> Optional[str]:
        """Coleta conteúdo completo de um documento"""
        try:
            # Tentar primeiro com requests (mais rápido)
            headers = {
                'User-Agent': self.user_agent.random,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            response = self.session.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            # Verificar se precisa de JavaScript
            if 'javascript' in response.text.lower() and len(response.text) < 1000:
                # Usar Selenium para páginas que precisam de JS
                return self.coletar_com_selenium(url)
            
            return response.text
            
        except Exception as e:
            logger.warning(f"⚠️ Erro com requests, tentando Selenium: {e}")
            return self.coletar_com_selenium(url)
    
    def coletar_com_selenium(self, url: str) -> Optional[str]:
        """Coleta conteúdo usando Selenium"""
        driver_temp = None
        try:
            driver_temp = self.setup_selenium()
            driver_temp.get(url)
            
            # Aguardar carregamento
            WebDriverWait(driver_temp, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            return driver_temp.page_source
            
        except Exception as e:
            logger.error(f"❌ Erro ao coletar com Selenium: {e}")
            return None
        finally:
            if driver_temp:
                driver_temp.quit()
    
    def coletar_dou_data(self, data: str, secao: str = "1") -> List[DocumentoDOU]:
        """Coleta documentos do DOU para uma data específica"""
        documentos = []
        
        try:
            self.driver = self.setup_selenium()
            
            # Navegar para página de consulta
            consulta_url = self.config["dou"]["consulta_url"]
            logger.info(f"🌐 Navegando para: {consulta_url}")
            
            self.driver.get(consulta_url)
            self.delay_aleatorio()
            
            # Aguardar carregamento da página
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Implementar busca específica por data e seção
            # (Implementação específica dependeria da estrutura atual do site)
            
            # Por enquanto, coletar documentos da página atual
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Encontrar elementos de documentos
            elementos_docs = soup.find_all(['article', 'div'], class_=re.compile(r'documento|materia|item'))
            
            logger.info(f"📄 Encontrados {len(elementos_docs)} elementos de documento")
            
            for i, elemento in enumerate(elementos_docs):
                try:
                    documento = self.processar_documento_dou(elemento, self.config["dou"]["base_url"])
                    if documento:
                        documentos.append(documento)
                        logger.info(f"✅ Documento {i+1}/{len(elementos_docs)}: {documento.titulo[:50]}...")
                    
                    self.delay_aleatorio()
                    
                except Exception as e:
                    logger.error(f"❌ Erro ao processar documento {i+1}: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"❌ Erro na coleta DOU: {e}")
        finally:
            if self.driver:
                self.driver.quit()
        
        return documentos
    
    def coletar_periodo(self, data_inicio: str, data_fim: str) -> List[DocumentoDOU]:
        """Coleta documentos em um período"""
        todos_documentos = []
        
        inicio = datetime.strptime(data_inicio, '%Y-%m-%d')
        fim = datetime.strptime(data_fim, '%Y-%m-%d')
        
        data_atual = inicio
        while data_atual <= fim:
            data_str = data_atual.strftime('%Y-%m-%d')
            logger.info(f"📅 Coletando data: {data_str}")
            
            for secao in self.config["dou"]["secoes"]:
                logger.info(f"📋 Coletando seção: {secao}")
                
                documentos_dia = self.coletar_dou_data(data_str, secao)
                todos_documentos.extend(documentos_dia)
                
                # Salvar documentos
                for documento in documentos_dia:
                    if self.salvar_documento(documento):
                        self.estatisticas["sucessos"] += 1
                    self.estatisticas["total_processados"] += 1
                
                self.delay_aleatorio()
            
            data_atual += timedelta(days=1)
        
        return todos_documentos
    
    def executar_coleta_diaria(self) -> Dict[str, Any]:
        """Executa coleta diária (hoje)"""
        logger.info("🚀 Iniciando coleta diária do DOU")
        
        self.estatisticas["tempo_inicio"] = datetime.now().isoformat()
        
        hoje = datetime.now().strftime('%Y-%m-%d')
        documentos = self.coletar_periodo(hoje, hoje)
        
        self.estatisticas["tempo_fim"] = datetime.now().isoformat()
        
        # Relatório final
        relatorio = {
            "data_coleta": hoje,
            "documentos_coletados": len(documentos),
            "estatisticas": self.estatisticas,
            "documentos": [asdict(doc) for doc in documentos[:5]]  # Primeiros 5 para exemplo
        }
        
        logger.info(f"✅ Coleta concluída: {len(documentos)} documentos")
        
        return relatorio
    
    def executar_coleta_historica(self, meses: int = 6) -> Dict[str, Any]:
        """Executa coleta histórica"""
        logger.info(f"🚀 Iniciando coleta histórica: {meses} meses")
        
        self.estatisticas["tempo_inicio"] = datetime.now().isoformat()
        
        # Calcular período
        fim = datetime.now()
        inicio = fim - timedelta(days=meses * 30)
        
        data_inicio = inicio.strftime('%Y-%m-%d')
        data_fim = fim.strftime('%Y-%m-%d')
        
        documentos = self.coletar_periodo(data_inicio, data_fim)
        
        self.estatisticas["tempo_fim"] = datetime.now().isoformat()
        
        # Relatório final
        relatorio = {
            "periodo": f"{data_inicio} a {data_fim}",
            "documentos_coletados": len(documentos),
            "estatisticas": self.estatisticas
        }
        
        logger.info(f"✅ Coleta histórica concluída: {len(documentos)} documentos")
        
        return relatorio

def main():
    """Função principal para teste"""
    scraper = ScraperDOUProducao()
    
    # Executar coleta diária
    relatorio = scraper.executar_coleta_diaria()
    
    # Salvar relatório
    with open('relatorio_coleta_dou.json', 'w', encoding='utf-8') as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Coleta concluída: {relatorio['documentos_coletados']} documentos")
    print(f"📊 Sucessos: {relatorio['estatisticas']['sucessos']}")
    print(f"❌ Erros: {relatorio['estatisticas']['erros']}")
    print(f"🔄 Duplicatas: {relatorio['estatisticas']['duplicatas']}")

if __name__ == "__main__":
    main()
