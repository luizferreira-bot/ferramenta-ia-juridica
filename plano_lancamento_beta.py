#!/usr/bin/env python3
"""
Plano de Lançamento Beta Fechado - TaxAI
Data: 29/09/2025

Funcionalidades:
- Gestão de usuários beta
- Sistema de convites
- Coleta de feedback
- Métricas de engajamento
- Dashboard de acompanhamento
- Automação de comunicação
"""

import json
import sqlite3
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import logging

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class BetaUser:
    """Usuário do programa beta"""
    id: str
    email: str
    nome: str
    empresa: str
    cargo: str
    area_atuacao: str
    experiencia_ia: str
    data_convite: datetime
    data_aceite: Optional[datetime] = None
    status: str = "convidado"  # convidado, ativo, inativo, concluido
    codigo_acesso: str = ""
    feedback_count: int = 0
    last_activity: Optional[datetime] = None

@dataclass
class Feedback:
    """Feedback de usuário beta"""
    id: str
    user_id: str
    tipo: str  # bug, sugestao, elogio, critica
    categoria: str  # interface, performance, precisao, funcionalidade
    titulo: str
    descricao: str
    prioridade: str  # baixa, media, alta, critica
    status: str  # novo, analisando, implementado, rejeitado
    data_criacao: datetime
    data_resolucao: Optional[datetime] = None

class BetaDatabase:
    """Gerenciador de banco de dados do programa beta"""
    
    def __init__(self, db_path: str = "beta_program.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa o banco de dados"""
        with sqlite3.connect(self.db_path) as conn:
            # Tabela de usuários beta
            conn.execute("""
                CREATE TABLE IF NOT EXISTS beta_users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    nome TEXT NOT NULL,
                    empresa TEXT,
                    cargo TEXT,
                    area_atuacao TEXT,
                    experiencia_ia TEXT,
                    data_convite TEXT NOT NULL,
                    data_aceite TEXT,
                    status TEXT DEFAULT 'convidado',
                    codigo_acesso TEXT UNIQUE,
                    feedback_count INTEGER DEFAULT 0,
                    last_activity TEXT
                )
            """)
            
            # Tabela de feedback
            conn.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    categoria TEXT NOT NULL,
                    titulo TEXT NOT NULL,
                    descricao TEXT NOT NULL,
                    prioridade TEXT DEFAULT 'media',
                    status TEXT DEFAULT 'novo',
                    data_criacao TEXT NOT NULL,
                    data_resolucao TEXT,
                    FOREIGN KEY (user_id) REFERENCES beta_users (id)
                )
            """)
            
            # Tabela de métricas de uso
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES beta_users (id)
                )
            """)
    
    def add_beta_user(self, user: BetaUser):
        """Adiciona usuário beta"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO beta_users 
                (id, email, nome, empresa, cargo, area_atuacao, experiencia_ia,
                 data_convite, data_aceite, status, codigo_acesso, feedback_count, last_activity)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user.id, user.email, user.nome, user.empresa, user.cargo,
                user.area_atuacao, user.experiencia_ia,
                user.data_convite.isoformat(),
                user.data_aceite.isoformat() if user.data_aceite else None,
                user.status, user.codigo_acesso, user.feedback_count,
                user.last_activity.isoformat() if user.last_activity else None
            ))
    
    def get_beta_users(self, status: Optional[str] = None) -> List[BetaUser]:
        """Obtém usuários beta"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            if status:
                cursor = conn.execute("SELECT * FROM beta_users WHERE status = ?", (status,))
            else:
                cursor = conn.execute("SELECT * FROM beta_users")
            
            users = []
            for row in cursor.fetchall():
                user = BetaUser(
                    id=row['id'],
                    email=row['email'],
                    nome=row['nome'],
                    empresa=row['empresa'],
                    cargo=row['cargo'],
                    area_atuacao=row['area_atuacao'],
                    experiencia_ia=row['experiencia_ia'],
                    data_convite=datetime.fromisoformat(row['data_convite']),
                    data_aceite=datetime.fromisoformat(row['data_aceite']) if row['data_aceite'] else None,
                    status=row['status'],
                    codigo_acesso=row['codigo_acesso'],
                    feedback_count=row['feedback_count'],
                    last_activity=datetime.fromisoformat(row['last_activity']) if row['last_activity'] else None
                )
                users.append(user)
            
            return users
    
    def add_feedback(self, feedback: Feedback):
        """Adiciona feedback"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO feedback 
                (id, user_id, tipo, categoria, titulo, descricao, prioridade, status,
                 data_criacao, data_resolucao)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                feedback.id, feedback.user_id, feedback.tipo, feedback.categoria,
                feedback.titulo, feedback.descricao, feedback.prioridade, feedback.status,
                feedback.data_criacao.isoformat(),
                feedback.data_resolucao.isoformat() if feedback.data_resolucao else None
            ))
            
            # Atualizar contador de feedback do usuário
            conn.execute("""
                UPDATE beta_users 
                SET feedback_count = feedback_count + 1 
                WHERE id = ?
            """, (feedback.user_id,))

class BetaInviteManager:
    """Gerenciador de convites beta"""
    
    def __init__(self, db: BetaDatabase):
        self.db = db
        self.email_config = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'email_user': 'taxai@exemplo.com',  # Configurar com email real
            'email_password': 'senha_app'       # Configurar com senha de app
        }
    
    def generate_invite_code(self) -> str:
        """Gera código de convite único"""
        return f"TAXAI-BETA-{secrets.token_urlsafe(8).upper()}"
    
    def create_beta_user(self, email: str, nome: str, empresa: str = "", 
                        cargo: str = "", area_atuacao: str = "", 
                        experiencia_ia: str = "") -> BetaUser:
        """Cria novo usuário beta"""
        user_id = f"beta_{secrets.token_urlsafe(8)}"
        codigo_acesso = self.generate_invite_code()
        
        user = BetaUser(
            id=user_id,
            email=email,
            nome=nome,
            empresa=empresa,
            cargo=cargo,
            area_atuacao=area_atuacao,
            experiencia_ia=experiencia_ia,
            data_convite=datetime.now(),
            codigo_acesso=codigo_acesso
        )
        
        self.db.add_beta_user(user)
        return user
    
    def send_invite_email(self, user: BetaUser) -> bool:
        """Envia email de convite"""
        try:
            # Template do email (simulado - em produção usar serviço real)
            email_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                        <h1 style="margin: 0; font-size: 28px;">🤖 TaxAI Beta Program</h1>
                        <p style="margin: 10px 0 0 0; font-size: 16px;">A Primeira IA Tributária do Brasil</p>
                    </div>
                    
                    <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px;">
                        <h2 style="color: #2c3e50;">Olá, {user.nome}!</h2>
                        
                        <p>Você foi selecionado(a) para participar do <strong>programa beta exclusivo</strong> do TaxAI, a primeira e única inteligência artificial tributária do Brasil.</p>
                        
                        <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #667eea;">
                            <h3 style="margin-top: 0; color: #667eea;">🎯 O que você terá acesso:</h3>
                            <ul style="margin: 0; padding-left: 20px;">
                                <li>Acesso antecipado à plataforma TaxAI</li>
                                <li>Base de dados com 375.000+ documentos tributários</li>
                                <li>Busca por IA com linguagem natural</li>
                                <li>Monitoramento da Reforma Tributária 2026</li>
                                <li>Suporte direto da equipe de desenvolvimento</li>
                            </ul>
                        </div>
                        
                        <div style="background: #e8f5e8; padding: 20px; border-radius: 8px; margin: 20px 0;">
                            <h3 style="margin-top: 0; color: #27ae60;">🔑 Seu Código de Acesso:</h3>
                            <div style="background: white; padding: 15px; border-radius: 5px; text-align: center; font-family: monospace; font-size: 18px; font-weight: bold; color: #2c3e50; border: 2px dashed #27ae60;">
                                {user.codigo_acesso}
                            </div>
                        </div>
                        
                        <div style="text-align: center; margin: 30px 0;">
                            <a href="https://taxai.ia.br/beta?code={user.codigo_acesso}" 
                               style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px 30px; text-decoration: none; border-radius: 25px; font-weight: bold; display: inline-block; font-size: 16px;">
                                🚀 Acessar TaxAI Beta
                            </a>
                        </div>
                        
                        <div style="background: #fff3cd; padding: 15px; border-radius: 8px; margin: 20px 0;">
                            <p style="margin: 0; color: #856404;"><strong>⏰ Importante:</strong> Este convite é válido por 7 dias. Sua participação é fundamental para aperfeiçoarmos a primeira IA tributária do Brasil!</p>
                        </div>
                        
                        <hr style="border: none; border-top: 1px solid #dee2e6; margin: 30px 0;">
                        
                        <p style="font-size: 14px; color: #6c757d; text-align: center;">
                            TaxAI - Inteligência Artificial Tributária<br>
                            <a href="https://taxai.ia.br" style="color: #667eea;">taxai.ia.br</a> | 
                            <a href="mailto:beta@taxai.ia.br" style="color: #667eea;">beta@taxai.ia.br</a>
                        </p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            # Salvar template do email (em produção, usar serviço de email real)
            with open(f'email_convite_{user.id}.html', 'w', encoding='utf-8') as f:
                f.write(email_content)
            
            logger.info(f"Email de convite preparado para {user.email} (arquivo: email_convite_{user.id}.html)")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao preparar email para {user.email}: {e}")
            return False

class BetaAnalytics:
    """Analytics do programa beta"""
    
    def __init__(self, db: BetaDatabase):
        self.db = db
    
    def get_beta_stats(self) -> Dict:
        """Obtém estatísticas do programa beta"""
        users = self.db.get_beta_users()
        
        stats = {
            'total_users': len(users),
            'invited_users': len([u for u in users if u.status == 'convidado']),
            'active_users': len([u for u in users if u.status == 'ativo']),
            'completed_users': len([u for u in users if u.status == 'concluido']),
            'total_feedback': sum(u.feedback_count for u in users),
            'avg_feedback_per_user': sum(u.feedback_count for u in users) / len(users) if users else 0,
            'conversion_rate': len([u for u in users if u.data_aceite]) / len(users) * 100 if users else 0
        }
        
        return stats
    
    def generate_beta_report(self) -> Dict:
        """Gera relatório completo do programa beta"""
        stats = self.get_beta_stats()
        users = self.db.get_beta_users()
        
        # Análise por área de atuação
        areas = {}
        for user in users:
            area = user.area_atuacao or 'Não informado'
            areas[area] = areas.get(area, 0) + 1
        
        # Análise por experiência com IA
        experiencia = {}
        for user in users:
            exp = user.experiencia_ia or 'Não informado'
            experiencia[exp] = experiencia.get(exp, 0) + 1
        
        # Usuários mais ativos (por feedback)
        top_users = sorted(users, key=lambda u: u.feedback_count, reverse=True)[:5]
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'statistics': stats,
            'demographics': {
                'areas_atuacao': areas,
                'experiencia_ia': experiencia
            },
            'top_contributors': [
                {
                    'nome': u.nome,
                    'empresa': u.empresa,
                    'feedback_count': u.feedback_count,
                    'status': u.status
                } for u in top_users
            ],
            'recommendations': self._generate_recommendations(stats, users)
        }
        
        return report
    
    def _generate_recommendations(self, stats: Dict, users: List[BetaUser]) -> List[str]:
        """Gera recomendações baseadas nos dados"""
        recommendations = []
        
        if stats['conversion_rate'] < 50:
            recommendations.append("📧 Baixa taxa de conversão - revisar processo de onboarding")
        
        if stats['avg_feedback_per_user'] < 2:
            recommendations.append("💬 Pouco feedback por usuário - incentivar participação")
        
        if stats['active_users'] < stats['total_users'] * 0.7:
            recommendations.append("⚡ Muitos usuários inativos - implementar estratégias de reengajamento")
        
        # Verificar usuários sem atividade recente
        inactive_users = [u for u in users if u.last_activity and 
                         (datetime.now() - u.last_activity).days > 7]
        
        if len(inactive_users) > stats['total_users'] * 0.3:
            recommendations.append("📱 Muitos usuários sem atividade recente - enviar lembretes")
        
        if not recommendations:
            recommendations.append("✅ Programa beta funcionando bem - manter estratégias atuais")
        
        return recommendations

class BetaProgramManager:
    """Gerenciador principal do programa beta"""
    
    def __init__(self):
        self.db = BetaDatabase()
        self.invite_manager = BetaInviteManager(self.db)
        self.analytics = BetaAnalytics(self.db)
    
    def launch_beta_program(self, target_users: List[Dict]) -> Dict:
        """Lança o programa beta com lista de usuários alvo"""
        logger.info(f"🚀 Lançando programa beta com {len(target_users)} usuários")
        
        results = {
            'launched_at': datetime.now().isoformat(),
            'target_users': len(target_users),
            'successful_invites': 0,
            'failed_invites': 0,
            'users_created': []
        }
        
        for user_data in target_users:
            try:
                # Criar usuário beta
                user = self.invite_manager.create_beta_user(
                    email=user_data['email'],
                    nome=user_data['nome'],
                    empresa=user_data.get('empresa', ''),
                    cargo=user_data.get('cargo', ''),
                    area_atuacao=user_data.get('area_atuacao', ''),
                    experiencia_ia=user_data.get('experiencia_ia', '')
                )
                
                # Enviar convite
                if self.invite_manager.send_invite_email(user):
                    results['successful_invites'] += 1
                else:
                    results['failed_invites'] += 1
                
                results['users_created'].append({
                    'email': user.email,
                    'nome': user.nome,
                    'codigo_acesso': user.codigo_acesso
                })
                
            except Exception as e:
                logger.error(f"Erro ao processar usuário {user_data.get('email', 'unknown')}: {e}")
                results['failed_invites'] += 1
        
        logger.info(f"✅ Programa beta lançado: {results['successful_invites']} convites enviados")
        return results
    
    def get_beta_dashboard_data(self) -> Dict:
        """Obtém dados para dashboard do programa beta"""
        stats = self.analytics.get_beta_stats()
        users = self.db.get_beta_users()
        
        # Atividade recente
        recent_activity = []
        for user in users[-10:]:  # Últimos 10 usuários
            recent_activity.append({
                'user': user.nome,
                'action': f"Convidado em {user.data_convite.strftime('%d/%m/%Y')}",
                'status': user.status
            })
        
        dashboard = {
            'stats': stats,
            'recent_activity': recent_activity,
            'user_status_distribution': {
                'convidado': len([u for u in users if u.status == 'convidado']),
                'ativo': len([u for u in users if u.status == 'ativo']),
                'inativo': len([u for u in users if u.status == 'inativo']),
                'concluido': len([u for u in users if u.status == 'concluido'])
            }
        }
        
        return dashboard

def create_sample_beta_users() -> List[Dict]:
    """Cria lista de usuários beta de exemplo"""
    return [
        {
            'email': 'joao.contador@exemplo.com',
            'nome': 'João Silva',
            'empresa': 'Contabilidade Silva & Associados',
            'cargo': 'Contador',
            'area_atuacao': 'Contabilidade Tributária',
            'experiencia_ia': 'Iniciante'
        },
        {
            'email': 'maria.advogada@exemplo.com',
            'nome': 'Maria Santos',
            'empresa': 'Escritório Santos Advocacia',
            'cargo': 'Advogada Tributarista',
            'area_atuacao': 'Direito Tributário',
            'experiencia_ia': 'Intermediário'
        },
        {
            'email': 'carlos.consultor@exemplo.com',
            'nome': 'Carlos Oliveira',
            'empresa': 'Consultoria Fiscal Oliveira',
            'cargo': 'Consultor Fiscal',
            'area_atuacao': 'Consultoria Tributária',
            'experiencia_ia': 'Avançado'
        },
        {
            'email': 'ana.auditora@exemplo.com',
            'nome': 'Ana Costa',
            'empresa': 'Auditoria & Compliance Ltda',
            'cargo': 'Auditora Fiscal',
            'area_atuacao': 'Auditoria Tributária',
            'experiencia_ia': 'Iniciante'
        },
        {
            'email': 'pedro.gestor@exemplo.com',
            'nome': 'Pedro Ferreira',
            'empresa': 'Indústria Ferreira S.A.',
            'cargo': 'Gerente Fiscal',
            'area_atuacao': 'Gestão Tributária Empresarial',
            'experiencia_ia': 'Intermediário'
        }
    ]

def main():
    """Função principal - demonstração do programa beta"""
    print("🤖 TaxAI - Programa Beta Fechado")
    print("=" * 50)
    
    # Inicializar gerenciador
    beta_manager = BetaProgramManager()
    
    # Criar usuários de exemplo
    sample_users = create_sample_beta_users()
    
    # Lançar programa beta
    print("🚀 Lançando programa beta...")
    launch_results = beta_manager.launch_beta_program(sample_users)
    
    print(f"✅ Programa lançado:")
    print(f"   - Usuários alvo: {launch_results['target_users']}")
    print(f"   - Convites enviados: {launch_results['successful_invites']}")
    print(f"   - Falhas: {launch_results['failed_invites']}")
    
    # Mostrar dashboard
    print("\n📊 Dashboard do Programa Beta:")
    dashboard = beta_manager.get_beta_dashboard_data()
    
    print(f"   - Total de usuários: {dashboard['stats']['total_users']}")
    print(f"   - Taxa de conversão: {dashboard['stats']['conversion_rate']:.1f}%")
    print(f"   - Feedback total: {dashboard['stats']['total_feedback']}")
    
    # Gerar relatório
    print("\n📋 Gerando relatório completo...")
    report = beta_manager.analytics.generate_beta_report()
    
    # Salvar relatório
    with open('beta_program_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    
    print("💾 Relatório salvo em: beta_program_report.json")
    
    # Mostrar códigos de acesso gerados
    print("\n🔑 Códigos de Acesso Gerados:")
    for user in launch_results['users_created']:
        print(f"   {user['nome']} ({user['email']}): {user['codigo_acesso']}")

if __name__ == "__main__":
    main()
