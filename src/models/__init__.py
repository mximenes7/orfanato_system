"""
Módulo de modelos do sistema de gestão de orfanatos
"""

from .user import db, User, UserRole, AuditLog
from .crianca import Crianca, StatusCrianca, TipoSanguineo, DocumentoCrianca
from .movimento import MovimentoCrianca, TipoMovimento, MotivoEntrada, MotivoSaida, DocumentoMovimento
from .responsavel import (
    Responsavel, TipoResponsavel, StatusResponsavel, 
    ResponsavelCrianca, RegistroVisita
)

__all__ = [
    'db',
    'User', 'UserRole', 'AuditLog',
    'Crianca', 'StatusCrianca', 'TipoSanguineo', 'DocumentoCrianca',
    'MovimentoCrianca', 'TipoMovimento', 'MotivoEntrada', 'MotivoSaida', 'DocumentoMovimento',
    'Responsavel', 'TipoResponsavel', 'StatusResponsavel', 'ResponsavelCrianca', 'RegistroVisita'
]

