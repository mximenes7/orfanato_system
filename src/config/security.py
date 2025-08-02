"""
Configurações de Segurança e LGPD
Sistema de Gestão de Orfanatos
"""

import os
import secrets
from datetime import timedelta

class SecurityConfig:
    """Configurações de segurança da aplicação"""
    
    # Chaves de criptografia
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    SECURITY_PASSWORD_SALT = os.environ.get('SECURITY_PASSWORD_SALT') or secrets.token_hex(16)
    
    # Configurações de sessão
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_SECURE = True  # HTTPS apenas
    SESSION_COOKIE_HTTPONLY = True  # Não acessível via JavaScript
    SESSION_COOKIE_SAMESITE = 'Lax'  # Proteção CSRF
    
    # Configurações de senha
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_REQUIRE_UPPERCASE = True
    PASSWORD_REQUIRE_LOWERCASE = True
    PASSWORD_REQUIRE_NUMBERS = True
    PASSWORD_REQUIRE_SPECIAL = True
    PASSWORD_SPECIAL_CHARS = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    
    # Configurações de tentativas de login
    MAX_LOGIN_ATTEMPTS = 5
    LOGIN_LOCKOUT_DURATION = timedelta(minutes=30)
    
    # Configurações de upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {
        'images': {'png', 'jpg', 'jpeg', 'gif'},
        'documents': {'pdf', 'doc', 'docx', 'txt'}
    }
    
    # Configurações de auditoria
    AUDIT_LOG_RETENTION_DAYS = 2555  # 7 anos (LGPD)
    AUDIT_SENSITIVE_FIELDS = [
        'cpf', 'rg', 'data_nascimento', 'endereco_logradouro',
        'endereco_numero', 'endereco_complemento', 'endereco_bairro',
        'endereco_cidade', 'endereco_cep', 'telefone_principal',
        'telefone_secundario', 'email'
    ]
    
    # Configurações LGPD
    DATA_RETENTION_YEARS = 7  # Tempo de retenção de dados
    ANONYMIZATION_DELAY_DAYS = 30  # Dias para anonimização após saída
    
    # Headers de segurança
    SECURITY_HEADERS = {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'X-XSS-Protection': '1; mode=block',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
        'Content-Security-Policy': (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "font-src 'self' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https:; "
            "connect-src 'self'"
        )
    }
    
    # Configurações de rate limiting
    RATE_LIMIT_STORAGE_URL = 'memory://'
    RATE_LIMITS = {
        'login': '5 per minute',
        'api': '100 per minute',
        'upload': '10 per minute'
    }

class LGPDConfig:
    """Configurações específicas da LGPD"""
    
    # Bases legais para tratamento de dados
    LEGAL_BASIS = {
        'criancas': 'Proteção da vida ou da incolumidade física do titular ou de terceiro',
        'responsaveis': 'Execução de contrato ou de procedimentos preliminares',
        'funcionarios': 'Cumprimento de obrigação legal ou regulatória',
        'visitantes': 'Legítimo interesse do controlador'
    }
    
    # Categorias de dados pessoais
    DATA_CATEGORIES = {
        'identificacao': ['nome_completo', 'nome_social', 'cpf', 'rg'],
        'contato': ['telefone_principal', 'telefone_secundario', 'email'],
        'endereco': ['endereco_logradouro', 'endereco_numero', 'endereco_complemento', 
                    'endereco_bairro', 'endereco_cidade', 'endereco_estado', 'endereco_cep'],
        'demograficos': ['data_nascimento', 'sexo', 'cor_raca'],
        'saude': ['historico_medico', 'condicoes_chegada_saida'],
        'educacao': ['historico_educacional', 'escolaridade'],
        'juridicos': ['certidao_nascimento', 'numero_processo', 'vara_responsavel']
    }
    
    # Dados sensíveis (art. 5º, II da LGPD)
    SENSITIVE_DATA = [
        'historico_medico', 'cor_raca', 'data_nascimento'
    ]
    
    # Finalidades do tratamento
    PROCESSING_PURPOSES = {
        'cuidado_criancas': 'Prestação de cuidados e proteção às crianças',
        'gestao_institucional': 'Gestão administrativa da instituição',
        'cumprimento_legal': 'Cumprimento de obrigações legais e regulatórias',
        'seguranca': 'Garantia da segurança das crianças e funcionários',
        'relatorios': 'Elaboração de relatórios para órgãos competentes'
    }
    
    # Direitos dos titulares
    TITULAR_RIGHTS = [
        'confirmacao_existencia',
        'acesso_dados',
        'correcao_dados',
        'anonimizacao_bloqueio_eliminacao',
        'portabilidade',
        'eliminacao',
        'informacao_compartilhamento',
        'revogacao_consentimento'
    ]

def validate_password_strength(password):
    """Valida a força da senha conforme políticas de segurança"""
    errors = []
    
    if len(password) < SecurityConfig.PASSWORD_MIN_LENGTH:
        errors.append(f'Senha deve ter pelo menos {SecurityConfig.PASSWORD_MIN_LENGTH} caracteres')
    
    if SecurityConfig.PASSWORD_REQUIRE_UPPERCASE and not any(c.isupper() for c in password):
        errors.append('Senha deve conter pelo menos uma letra maiúscula')
    
    if SecurityConfig.PASSWORD_REQUIRE_LOWERCASE and not any(c.islower() for c in password):
        errors.append('Senha deve conter pelo menos uma letra minúscula')
    
    if SecurityConfig.PASSWORD_REQUIRE_NUMBERS and not any(c.isdigit() for c in password):
        errors.append('Senha deve conter pelo menos um número')
    
    if SecurityConfig.PASSWORD_REQUIRE_SPECIAL and not any(c in SecurityConfig.PASSWORD_SPECIAL_CHARS for c in password):
        errors.append('Senha deve conter pelo menos um caractere especial')
    
    return errors

def get_security_headers():
    """Retorna headers de segurança para as respostas HTTP"""
    return SecurityConfig.SECURITY_HEADERS

def is_sensitive_field(field_name):
    """Verifica se um campo contém dados sensíveis"""
    return field_name in SecurityConfig.AUDIT_SENSITIVE_FIELDS

def get_data_category(field_name):
    """Retorna a categoria de dados pessoais de um campo"""
    for category, fields in LGPDConfig.DATA_CATEGORIES.items():
        if field_name in fields:
            return category
    return 'outros'

def is_sensitive_data(field_name):
    """Verifica se um campo contém dados sensíveis conforme LGPD"""
    return field_name in LGPDConfig.SENSITIVE_DATA

