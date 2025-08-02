from src.models.user import db
from datetime import datetime
from enum import Enum

class TipoMovimento(Enum):
    """Tipos de movimento no orfanato"""
    ENTRADA = "entrada"
    SAIDA = "saida"

class MotivoEntrada(Enum):
    """Motivos possíveis para entrada no orfanato"""
    ABANDONO = "abandono"
    CONSELHO_TUTELAR = "conselho_tutelar"
    HOSPITAL = "hospital"
    DELEGACIA = "delegacia"
    TRANSFERENCIA = "transferencia"
    VIOLENCIA_DOMESTICA = "violencia_domestica"
    NEGLIGENCIA = "negligencia"
    ORFANDADE = "orfandade"
    SITUACAO_RUA = "situacao_rua"
    OUTROS = "outros"

class MotivoSaida(Enum):
    """Motivos possíveis para saída do orfanato"""
    ADOCAO = "adocao"
    REINTEGRACAO_FAMILIAR = "reintegracao_familiar"
    TRANSFERENCIA = "transferencia"
    MAIORIDADE = "maioridade"
    FUGA = "fuga"
    FALECIMENTO = "falecimento"
    OUTROS = "outros"

class MovimentoCrianca(db.Model):
    """Modelo para registro de entradas e saídas de crianças"""
    
    __tablename__ = 'movimentos_crianca'
    
    id = db.Column(db.Integer, primary_key=True)
    crianca_id = db.Column(db.Integer, db.ForeignKey('criancas.id'), nullable=False)
    
    # Tipo de movimento
    tipo = db.Column(db.Enum(TipoMovimento), nullable=False, index=True)
    
    # Informações do movimento
    data_movimento = db.Column(db.DateTime, nullable=False, index=True)
    
    # Motivos (dependendo do tipo)
    motivo_entrada = db.Column(db.Enum(MotivoEntrada))
    motivo_saida = db.Column(db.Enum(MotivoSaida))
    
    # Origem/Destino
    origem_destino = db.Column(db.String(200))  # Nome da instituição, família, etc.
    endereco_origem_destino = db.Column(db.Text)
    contato_origem_destino = db.Column(db.String(200))  # Telefone, email
    
    # Responsável pelo encaminhamento
    responsavel_encaminhamento = db.Column(db.String(200))
    cargo_responsavel = db.Column(db.String(100))
    documento_responsavel = db.Column(db.String(50))
    
    # Documentação do movimento
    numero_processo = db.Column(db.String(100))  # Número do processo judicial
    vara_responsavel = db.Column(db.String(200))  # Vara da infância e juventude
    numero_oficio = db.Column(db.String(100))
    
    # Observações e detalhes
    observacoes = db.Column(db.Text)
    condicoes_chegada_saida = db.Column(db.Text)  # Estado físico/emocional
    pertences = db.Column(db.Text)  # Lista de pertences que chegaram/saíram
    
    # Status do movimento
    confirmado = db.Column(db.Boolean, default=False, nullable=False)
    data_confirmacao = db.Column(db.DateTime)
    confirmado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Auditoria
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    criado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    atualizado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relacionamentos
    crianca = db.relationship('Crianca', backref='movimentos')
    criado_por = db.relationship('User', foreign_keys=[criado_por_id], backref='movimentos_criados')
    atualizado_por = db.relationship('User', foreign_keys=[atualizado_por_id])
    confirmado_por = db.relationship('User', foreign_keys=[confirmado_por_id])
    
    def __repr__(self):
        return f'<MovimentoCrianca {self.crianca.nome_completo} - {self.tipo.value} - {self.data_movimento}>'
    
    def confirmar_movimento(self, user_id):
        """Confirma o movimento"""
        self.confirmado = True
        self.data_confirmacao = datetime.utcnow()
        self.confirmado_por_id = user_id
        
        # Atualiza status da criança baseado no movimento
        if self.tipo == TipoMovimento.ENTRADA:
            from src.models.crianca import StatusCrianca
            self.crianca.status = StatusCrianca.ATIVA
        elif self.tipo == TipoMovimento.SAIDA:
            from src.models.crianca import StatusCrianca
            if self.motivo_saida == MotivoSaida.ADOCAO:
                self.crianca.status = StatusCrianca.EM_PROCESSO_ADOCAO
            elif self.motivo_saida == MotivoSaida.REINTEGRACAO_FAMILIAR:
                self.crianca.status = StatusCrianca.REINTEGRADA
            elif self.motivo_saida == MotivoSaida.TRANSFERENCIA:
                self.crianca.status = StatusCrianca.TRANSFERIDA
            elif self.motivo_saida == MotivoSaida.FALECIMENTO:
                self.crianca.status = StatusCrianca.FALECIDA
    
    def to_dict(self):
        return {
            'id': self.id,
            'crianca_id': self.crianca_id,
            'crianca_nome': self.crianca.nome_completo if self.crianca else None,
            'tipo': self.tipo.value,
            'data_movimento': self.data_movimento.isoformat(),
            'motivo_entrada': self.motivo_entrada.value if self.motivo_entrada else None,
            'motivo_saida': self.motivo_saida.value if self.motivo_saida else None,
            'origem_destino': self.origem_destino,
            'endereco_origem_destino': self.endereco_origem_destino,
            'contato_origem_destino': self.contato_origem_destino,
            'responsavel_encaminhamento': self.responsavel_encaminhamento,
            'cargo_responsavel': self.cargo_responsavel,
            'documento_responsavel': self.documento_responsavel,
            'numero_processo': self.numero_processo,
            'vara_responsavel': self.vara_responsavel,
            'numero_oficio': self.numero_oficio,
            'observacoes': self.observacoes,
            'condicoes_chegada_saida': self.condicoes_chegada_saida,
            'pertences': self.pertences,
            'confirmado': self.confirmado,
            'data_confirmacao': self.data_confirmacao.isoformat() if self.data_confirmacao else None,
            'confirmado_por': self.confirmado_por.nome_completo if self.confirmado_por else None,
            'data_criacao': self.data_criacao.isoformat(),
            'criado_por': self.criado_por.nome_completo if self.criado_por else None
        }

class DocumentoMovimento(db.Model):
    """Modelo para documentos anexados aos movimentos"""
    
    __tablename__ = 'documentos_movimento'
    
    id = db.Column(db.Integer, primary_key=True)
    movimento_id = db.Column(db.Integer, db.ForeignKey('movimentos_crianca.id'), nullable=False)
    
    # Informações do documento
    nome = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)  # Ofício, Termo, Relatório, etc.
    descricao = db.Column(db.Text)
    arquivo_path = db.Column(db.String(500), nullable=False)
    arquivo_nome_original = db.Column(db.String(200), nullable=False)
    arquivo_tamanho = db.Column(db.Integer)
    arquivo_tipo = db.Column(db.String(50))
    
    # Auditoria
    data_upload = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    uploaded_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Relacionamentos
    movimento = db.relationship('MovimentoCrianca', backref='documentos')
    uploaded_por = db.relationship('User', backref='documentos_movimento_uploaded')
    
    def __repr__(self):
        return f'<DocumentoMovimento {self.nome} - {self.movimento.crianca.nome_completo}>'
    
    def get_download_url(self):
        """Retorna URL para download do documento"""
        return f"/api/movimentos/{self.movimento_id}/documentos/{self.id}/download"
    
    def to_dict(self):
        return {
            'id': self.id,
            'movimento_id': self.movimento_id,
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

