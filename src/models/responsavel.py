from src.models.user import db
from datetime import datetime
from enum import Enum

class TipoResponsavel(Enum):
    """Tipos de responsáveis/visitantes"""
    RESPONSAVEL_LEGAL = "responsavel_legal"
    TUTOR = "tutor"
    VISITANTE_AUTORIZADO = "visitante_autorizado"
    FAMILIA_INTERESSADA = "familia_interessada"
    PROFISSIONAL = "profissional"  # Psicólogo, assistente social externo, etc.
    VOLUNTARIO = "voluntario"

class StatusResponsavel(Enum):
    """Status do responsável/visitante"""
    ATIVO = "ativo"
    INATIVO = "inativo"
    SUSPENSO = "suspenso"
    PENDENTE_APROVACAO = "pendente_aprovacao"

class Responsavel(db.Model):
    """Modelo para responsáveis legais, tutores e visitantes autorizados"""
    
    __tablename__ = 'responsaveis'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informações pessoais
    nome_completo = db.Column(db.String(200), nullable=False, index=True)
    cpf = db.Column(db.String(14), unique=True, nullable=False, index=True)
    rg = db.Column(db.String(20))
    data_nascimento = db.Column(db.Date)
    sexo = db.Column(db.String(1))  # M, F
    estado_civil = db.Column(db.String(20))
    profissao = db.Column(db.String(100))
    
    # Contato
    telefone_principal = db.Column(db.String(20))
    telefone_secundario = db.Column(db.String(20))
    email = db.Column(db.String(120))
    
    # Endereço
    endereco_logradouro = db.Column(db.String(200))
    endereco_numero = db.Column(db.String(10))
    endereco_complemento = db.Column(db.String(100))
    endereco_bairro = db.Column(db.String(100))
    endereco_cidade = db.Column(db.String(100))
    endereco_estado = db.Column(db.String(2))
    endereco_cep = db.Column(db.String(10))
    
    # Tipo e status
    tipo = db.Column(db.Enum(TipoResponsavel), nullable=False, index=True)
    status = db.Column(db.Enum(StatusResponsavel), nullable=False, default=StatusResponsavel.PENDENTE_APROVACAO)
    
    # Informações específicas
    parentesco = db.Column(db.String(50))  # Para responsáveis legais
    organizacao = db.Column(db.String(200))  # Para profissionais/voluntários
    cargo = db.Column(db.String(100))  # Para profissionais
    registro_profissional = db.Column(db.String(50))  # CRP, CRESS, etc.
    
    # Documentação e aprovação
    documentos_verificados = db.Column(db.Boolean, default=False)
    background_check = db.Column(db.Boolean, default=False)
    data_aprovacao = db.Column(db.DateTime)
    aprovado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Restrições e observações
    restricoes = db.Column(db.Text)  # Restrições de visita ou contato
    observacoes = db.Column(db.Text)
    data_validade_autorizacao = db.Column(db.Date)  # Para visitantes temporários
    
    # Auditoria
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    criado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    atualizado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relacionamentos
    criado_por = db.relationship('User', foreign_keys=[criado_por_id], backref='responsaveis_criados')
    atualizado_por = db.relationship('User', foreign_keys=[atualizado_por_id])
    aprovado_por = db.relationship('User', foreign_keys=[aprovado_por_id])
    
    def __repr__(self):
        return f'<Responsavel {self.nome_completo} - {self.tipo.value}>'
    
    def calcular_idade(self):
        """Calcula a idade do responsável"""
        if not self.data_nascimento:
            return None
        
        hoje = datetime.now().date()
        idade = hoje.year - self.data_nascimento.year
        
        if hoje.month < self.data_nascimento.month or \
           (hoje.month == self.data_nascimento.month and hoje.day < self.data_nascimento.day):
            idade -= 1
            
        return idade
    
    def get_endereco_completo(self):
        """Retorna endereço formatado"""
        endereco_parts = []
        
        if self.endereco_logradouro:
            endereco_parts.append(self.endereco_logradouro)
            if self.endereco_numero:
                endereco_parts[-1] += f", {self.endereco_numero}"
            if self.endereco_complemento:
                endereco_parts[-1] += f", {self.endereco_complemento}"
        
        if self.endereco_bairro:
            endereco_parts.append(self.endereco_bairro)
        
        if self.endereco_cidade and self.endereco_estado:
            endereco_parts.append(f"{self.endereco_cidade}/{self.endereco_estado}")
        
        if self.endereco_cep:
            endereco_parts.append(f"CEP: {self.endereco_cep}")
        
        return " - ".join(endereco_parts)
    
    def pode_visitar(self):
        """Verifica se o responsável pode realizar visitas"""
        if self.status != StatusResponsavel.ATIVO:
            return False
        
        if self.data_validade_autorizacao:
            return self.data_validade_autorizacao >= datetime.now().date()
        
        return True
    
    def to_dict(self, include_sensitive=False):
        data = {
            'id': self.id,
            'nome_completo': self.nome_completo,
            'tipo': self.tipo.value,
            'status': self.status.value,
            'telefone_principal': self.telefone_principal,
            'email': self.email,
            'parentesco': self.parentesco,
            'organizacao': self.organizacao,
            'cargo': self.cargo,
            'idade': self.calcular_idade(),
            'endereco_completo': self.get_endereco_completo(),
            'pode_visitar': self.pode_visitar(),
            'data_criacao': self.data_criacao.isoformat(),
            'criado_por': self.criado_por.nome_completo if self.criado_por else None
        }
        
        if include_sensitive:
            data.update({
                'cpf': self.cpf,
                'rg': self.rg,
                'data_nascimento': self.data_nascimento.isoformat() if self.data_nascimento else None,
                'sexo': self.sexo,
                'estado_civil': self.estado_civil,
                'profissao': self.profissao,
                'telefone_secundario': self.telefone_secundario,
                'endereco_logradouro': self.endereco_logradouro,
                'endereco_numero': self.endereco_numero,
                'endereco_complemento': self.endereco_complemento,
                'endereco_bairro': self.endereco_bairro,
                'endereco_cidade': self.endereco_cidade,
                'endereco_estado': self.endereco_estado,
                'endereco_cep': self.endereco_cep,
                'registro_profissional': self.registro_profissional,
                'documentos_verificados': self.documentos_verificados,
                'background_check': self.background_check,
                'data_aprovacao': self.data_aprovacao.isoformat() if self.data_aprovacao else None,
                'aprovado_por': self.aprovado_por.nome_completo if self.aprovado_por else None,
                'restricoes': self.restricoes,
                'observacoes': self.observacoes,
                'data_validade_autorizacao': self.data_validade_autorizacao.isoformat() if self.data_validade_autorizacao else None
            })
        
        return data

class ResponsavelCrianca(db.Model):
    """Relacionamento entre responsáveis e crianças"""
    
    __tablename__ = 'responsavel_crianca'
    
    id = db.Column(db.Integer, primary_key=True)
    responsavel_id = db.Column(db.Integer, db.ForeignKey('responsaveis.id'), nullable=False)
    crianca_id = db.Column(db.Integer, db.ForeignKey('criancas.id'), nullable=False)
    
    # Tipo de relacionamento específico
    tipo_relacionamento = db.Column(db.String(100))  # Pai, mãe, tio, padrinho, etc.
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    
    # Permissões específicas
    pode_visitar = db.Column(db.Boolean, default=True)
    pode_levar_passeio = db.Column(db.Boolean, default=False)
    pode_pernoitar = db.Column(db.Boolean, default=False)
    pode_decidir_medico = db.Column(db.Boolean, default=False)
    
    # Auditoria
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    criado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Relacionamentos
    responsavel = db.relationship('Responsavel', backref='criancas_relacionadas')
    crianca = db.relationship('Crianca', backref='responsaveis_relacionados')
    criado_por = db.relationship('User', backref='relacionamentos_criados')
    
    def __repr__(self):
        return f'<ResponsavelCrianca {self.responsavel.nome_completo} - {self.crianca.nome_completo}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'responsavel_id': self.responsavel_id,
            'crianca_id': self.crianca_id,
            'responsavel_nome': self.responsavel.nome_completo,
            'crianca_nome': self.crianca.nome_completo,
            'tipo_relacionamento': self.tipo_relacionamento,
            'ativo': self.ativo,
            'pode_visitar': self.pode_visitar,
            'pode_levar_passeio': self.pode_levar_passeio,
            'pode_pernoitar': self.pode_pernoitar,
            'pode_decidir_medico': self.pode_decidir_medico,
            'data_criacao': self.data_criacao.isoformat(),
            'criado_por': self.criado_por.nome_completo if self.criado_por else None
        }

class RegistroVisita(db.Model):
    """Modelo para registro de visitas"""
    
    __tablename__ = 'registros_visita'
    
    id = db.Column(db.Integer, primary_key=True)
    responsavel_id = db.Column(db.Integer, db.ForeignKey('responsaveis.id'), nullable=False)
    crianca_id = db.Column(db.Integer, db.ForeignKey('criancas.id'), nullable=False)
    
    # Informações da visita
    data_entrada = db.Column(db.DateTime, nullable=False, index=True)
    data_saida = db.Column(db.DateTime, index=True)
    motivo_visita = db.Column(db.String(200))
    local_visita = db.Column(db.String(100))  # Sala de visitas, pátio, etc.
    
    # Acompanhantes
    acompanhantes = db.Column(db.Text)  # JSON com lista de acompanhantes
    
    # Observações
    observacoes_entrada = db.Column(db.Text)
    observacoes_saida = db.Column(db.Text)
    comportamento_crianca = db.Column(db.Text)
    
    # Status
    visita_finalizada = db.Column(db.Boolean, default=False)
    
    # Auditoria
    registrado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    finalizado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relacionamentos
    responsavel = db.relationship('Responsavel', backref='visitas')
    crianca = db.relationship('Crianca', backref='visitas_recebidas')
    registrado_por = db.relationship('User', foreign_keys=[registrado_por_id], backref='visitas_registradas')
    finalizado_por = db.relationship('User', foreign_keys=[finalizado_por_id])
    
    def __repr__(self):
        return f'<RegistroVisita {self.responsavel.nome_completo} -> {self.crianca.nome_completo} - {self.data_entrada}>'
    
    def calcular_duracao(self):
        """Calcula duração da visita em minutos"""
        if not self.data_saida:
            return None
        
        duracao = self.data_saida - self.data_entrada
        return int(duracao.total_seconds() / 60)
    
    def finalizar_visita(self, user_id, observacoes_saida=None):
        """Finaliza a visita"""
        self.data_saida = datetime.utcnow()
        self.visita_finalizada = True
        self.finalizado_por_id = user_id
        if observacoes_saida:
            self.observacoes_saida = observacoes_saida
    
    def to_dict(self):
        return {
            'id': self.id,
            'responsavel_id': self.responsavel_id,
            'crianca_id': self.crianca_id,
            'responsavel_nome': self.responsavel.nome_completo,
            'crianca_nome': self.crianca.nome_completo,
            'data_entrada': self.data_entrada.isoformat(),
            'data_saida': self.data_saida.isoformat() if self.data_saida else None,
            'duracao_minutos': self.calcular_duracao(),
            'motivo_visita': self.motivo_visita,
            'local_visita': self.local_visita,
            'acompanhantes': self.acompanhantes,
            'observacoes_entrada': self.observacoes_entrada,
            'observacoes_saida': self.observacoes_saida,
            'comportamento_crianca': self.comportamento_crianca,
            'visita_finalizada': self.visita_finalizada,
            'registrado_por': self.registrado_por.nome_completo if self.registrado_por else None,
            'finalizado_por': self.finalizado_por.nome_completo if self.finalizado_por else None
        }

