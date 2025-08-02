from src.models.user import db
from datetime import datetime
from enum import Enum
import os

class StatusCrianca(Enum):
    """Status possíveis para uma criança no sistema"""
    ATIVA = "ativa"
    AGUARDANDO_ADOCAO = "aguardando_adocao"
    EM_PROCESSO_ADOCAO = "em_processo_adocao"
    REINTEGRADA = "reintegrada"
    TRANSFERIDA = "transferida"
    FALECIDA = "falecida"

class TipoSanguineo(Enum):
    """Tipos sanguíneos possíveis"""
    A_POSITIVO = "A+"
    A_NEGATIVO = "A-"
    B_POSITIVO = "B+"
    B_NEGATIVO = "B-"
    AB_POSITIVO = "AB+"
    AB_NEGATIVO = "AB-"
    O_POSITIVO = "O+"
    O_NEGATIVO = "O-"
    DESCONHECIDO = "Desconhecido"

class Crianca(db.Model):
    """Modelo para registro de crianças no orfanato"""
    
    __tablename__ = 'criancas'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informações pessoais básicas
    nome_completo = db.Column(db.String(200), nullable=False, index=True)
    nome_social = db.Column(db.String(200))  # Para casos de transgêneros
    data_nascimento = db.Column(db.Date, nullable=False, index=True)
    sexo = db.Column(db.String(1), nullable=False)  # M, F
    genero = db.Column(db.String(50))  # Identidade de gênero
    
    # Documentação
    cpf = db.Column(db.String(14), unique=True, index=True)
    rg = db.Column(db.String(20))
    certidao_nascimento = db.Column(db.String(50))
    nis = db.Column(db.String(20))  # Número de Identificação Social
    
    # Informações familiares
    nome_mae = db.Column(db.String(200))
    nome_pai = db.Column(db.String(200))
    nome_responsavel_legal = db.Column(db.String(200))
    
    # Informações médicas
    tipo_sanguineo = db.Column(db.Enum(TipoSanguineo), default=TipoSanguineo.DESCONHECIDO)
    alergias = db.Column(db.Text)
    medicamentos_uso_continuo = db.Column(db.Text)
    condicoes_medicas = db.Column(db.Text)
    deficiencias = db.Column(db.Text)
    
    # Informações educacionais
    escolaridade = db.Column(db.String(100))
    escola_atual = db.Column(db.String(200))
    necessidades_educacionais_especiais = db.Column(db.Text)
    
    # Status e localização
    status = db.Column(db.Enum(StatusCrianca), nullable=False, default=StatusCrianca.ATIVA, index=True)
    quarto = db.Column(db.String(50))
    observacoes = db.Column(db.Text)
    
    # Arquivos
    foto_perfil = db.Column(db.String(255))  # Caminho para foto
    
    # Auditoria
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    criado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    atualizado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relacionamentos
    criado_por = db.relationship('User', foreign_keys=[criado_por_id], backref='criancas_criadas')
    atualizado_por = db.relationship('User', foreign_keys=[atualizado_por_id])
    
    def __repr__(self):
        return f'<Crianca {self.nome_completo} - {self.status.value}>'
    
    def calcular_idade(self):
        """Calcula a idade atual da criança"""
        if not self.data_nascimento:
            return None
        
        hoje = datetime.now().date()
        idade = hoje.year - self.data_nascimento.year
        
        # Ajusta se ainda não fez aniversário este ano
        if hoje.month < self.data_nascimento.month or \
           (hoje.month == self.data_nascimento.month and hoje.day < self.data_nascimento.day):
            idade -= 1
            
        return idade
    
    def get_foto_url(self):
        """Retorna URL da foto ou placeholder"""
        if self.foto_perfil and os.path.exists(self.foto_perfil):
            return f"/uploads/fotos/{os.path.basename(self.foto_perfil)}"
        return "/static/images/placeholder-child.png"
    
    def to_dict(self, include_sensitive=False):
        """Converte criança para dicionário"""
        data = {
            'id': self.id,
            'nome_completo': self.nome_completo,
            'nome_social': self.nome_social,
            'data_nascimento': self.data_nascimento.isoformat() if self.data_nascimento else None,
            'idade': self.calcular_idade(),
            'sexo': self.sexo,
            'genero': self.genero,
            'status': self.status.value,
            'quarto': self.quarto,
            'escolaridade': self.escolaridade,
            'escola_atual': self.escola_atual,
            'foto_url': self.get_foto_url(),
            'data_criacao': self.data_criacao.isoformat() if self.data_criacao else None,
            'criado_por': self.criado_por.nome_completo if self.criado_por else None
        }
        
        if include_sensitive:
            data.update({
                'cpf': self.cpf,
                'rg': self.rg,
                'certidao_nascimento': self.certidao_nascimento,
                'nis': self.nis,
                'nome_mae': self.nome_mae,
                'nome_pai': self.nome_pai,
                'nome_responsavel_legal': self.nome_responsavel_legal,
                'tipo_sanguineo': self.tipo_sanguineo.value if self.tipo_sanguineo else None,
                'alergias': self.alergias,
                'medicamentos_uso_continuo': self.medicamentos_uso_continuo,
                'condicoes_medicas': self.condicoes_medicas,
                'deficiencias': self.deficiencias,
                'necessidades_educacionais_especiais': self.necessidades_educacionais_especiais,
                'observacoes': self.observacoes
            })
        
        return data

class DocumentoCrianca(db.Model):
    """Modelo para documentos anexados às crianças"""
    
    __tablename__ = 'documentos_crianca'
    
    id = db.Column(db.Integer, primary_key=True)
    crianca_id = db.Column(db.Integer, db.ForeignKey('criancas.id'), nullable=False)
    
    # Informações do documento
    nome = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)  # RG, CPF, Certidão, Laudo Médico, etc.
    descricao = db.Column(db.Text)
    arquivo_path = db.Column(db.String(500), nullable=False)
    arquivo_nome_original = db.Column(db.String(200), nullable=False)
    arquivo_tamanho = db.Column(db.Integer)  # Tamanho em bytes
    arquivo_tipo = db.Column(db.String(50))  # MIME type
    
    # Auditoria
    data_upload = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    uploaded_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Relacionamentos
    crianca = db.relationship('Crianca', backref='documentos')
    uploaded_por = db.relationship('User', backref='documentos_uploaded')
    
    def __repr__(self):
        return f'<DocumentoCrianca {self.nome} - {self.crianca.nome_completo}>'
    
    def get_download_url(self):
        """Retorna URL para download do documento"""
        return f"/api/criancas/{self.crianca_id}/documentos/{self.id}/download"
    
    def to_dict(self):
        return {
            'id': self.id,
            'crianca_id': self.crianca_id,
            'nome': self.nome,
            'tipo': self.tipo,
            'descricao': self.descricao,
            'arquivo_nome_original': self.arquivo_nome_original,
            'arquivo_tamanho': self.arquivo_tamanho,
            'arquivo_tipo': self.arquivo_tipo,
            'data_upload': self.data_upload.isoformat(),
            'uploaded_por': self.uploaded_por.nome_completo if self.uploaded_por else None,
            'download_url': self.get_download_url()
        }

