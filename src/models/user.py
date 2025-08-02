from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from enum import Enum

db = SQLAlchemy()

class UserRole(Enum):
    """Níveis de acesso do sistema"""
    ADMINISTRADOR = "administrador"
    GESTOR = "gestor"
    ASSISTENTE_SOCIAL = "assistente_social"

class User(UserMixin, db.Model):
    """Modelo de usuário com autenticação e autorização"""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Informações pessoais
    nome_completo = db.Column(db.String(200), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=False)
    telefone = db.Column(db.String(20))
    
    # Nível de acesso
    role = db.Column(db.Enum(UserRole), nullable=False, default=UserRole.ASSISTENTE_SOCIAL)
    
    # Status da conta
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    email_verificado = db.Column(db.Boolean, default=False, nullable=False)
    
    # Auditoria
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    ultimo_login = db.Column(db.DateTime)
    criado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relacionamentos
    criado_por = db.relationship('User', remote_side=[id], backref='usuarios_criados')
    
    def __repr__(self):
        return f'<User {self.username} - {self.role.value}>'
    
    def set_password(self, password):
        """Define a senha do usuário com hash"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verifica se a senha está correta"""
        return check_password_hash(self.password_hash, password)
    
    def has_role(self, role):
        """Verifica se o usuário tem um determinado nível de acesso"""
        if isinstance(role, str):
            role = UserRole(role)
        return self.role == role
    
    def is_admin(self):
        """Verifica se o usuário é administrador"""
        return self.role == UserRole.ADMINISTRADOR
    
    def is_gestor(self):
        """Verifica se o usuário é gestor"""
        return self.role == UserRole.GESTOR
    
    def is_assistente_social(self):
        """Verifica se o usuário é assistente social"""
        return self.role == UserRole.ASSISTENTE_SOCIAL
    
    def can_access(self, required_roles):
        """Verifica se o usuário pode acessar uma funcionalidade baseada nos níveis necessários"""
        if not isinstance(required_roles, list):
            required_roles = [required_roles]
        
        return any(self.has_role(role) for role in required_roles)
    
    def update_last_login(self):
        """Atualiza o timestamp do último login"""
        self.ultimo_login = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self, include_sensitive=False):
        """Converte o usuário para dicionário"""
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'nome_completo': self.nome_completo,
            'telefone': self.telefone,
            'role': self.role.value,
            'ativo': self.ativo,
            'email_verificado': self.email_verificado,
            'data_criacao': self.data_criacao.isoformat() if self.data_criacao else None,
            'ultimo_login': self.ultimo_login.isoformat() if self.ultimo_login else None
        }
        
        if include_sensitive:
            data['cpf'] = self.cpf
            
        return data

class AuditLog(db.Model):
    """Modelo para registro de auditoria das ações do sistema"""
    
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    acao = db.Column(db.String(100), nullable=False)
    tabela = db.Column(db.String(50), nullable=False)
    registro_id = db.Column(db.Integer)
    dados_anteriores = db.Column(db.Text)  # JSON dos dados antes da alteração
    dados_novos = db.Column(db.Text)  # JSON dos dados após a alteração
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relacionamentos
    user = db.relationship('User', backref='audit_logs')
    
    def __repr__(self):
        return f'<AuditLog {self.user.username} - {self.acao} - {self.tabela}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'acao': self.acao,
            'tabela': self.tabela,
            'registro_id': self.registro_id,
            'dados_anteriores': self.dados_anteriores,
            'dados_novos': self.dados_novos,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'timestamp': self.timestamp.isoformat()
        }

