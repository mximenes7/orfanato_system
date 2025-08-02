"""
Sistema de Controle de Acesso e Permissões
Sistema de Gestão de Orfanatos
"""

from functools import wraps
from flask import request, jsonify, current_app
from flask_login import current_user
from datetime import datetime, timedelta
import ipaddress
from src.utils.auth import log_audit_action

class AccessControl:
    """Classe para controle de acesso e permissões"""
    
    # Definição de permissões por role
    ROLE_PERMISSIONS = {
        'administrador': {
            'criancas': ['create', 'read', 'update', 'delete'],
            'movimentos': ['create', 'read', 'update', 'delete', 'confirm'],
            'responsaveis': ['create', 'read', 'update', 'delete', 'approve'],
            'visitas': ['create', 'read', 'update', 'delete'],
            'relatorios': ['create', 'read', 'export'],
            'usuarios': ['create', 'read', 'update', 'delete'],
            'auditoria': ['read'],
            'configuracoes': ['read', 'update']
        },
        'gestor': {
            'criancas': ['create', 'read', 'update'],
            'movimentos': ['create', 'read', 'update', 'confirm'],
            'responsaveis': ['create', 'read', 'update', 'approve'],
            'visitas': ['create', 'read', 'update'],
            'relatorios': ['create', 'read', 'export'],
            'usuarios': ['read'],
            'configuracoes': ['read']
        },
        'assistente_social': {
            'criancas': ['read'],
            'movimentos': ['read'],
            'responsaveis': ['create', 'read'],
            'visitas': ['create', 'read', 'update'],
            'relatorios': ['read']
        }
    }
    
    # Recursos que requerem permissões especiais
    SENSITIVE_RESOURCES = {
        'dados_pessoais': ['administrador', 'gestor'],
        'dados_medicos': ['administrador', 'gestor'],
        'documentos_oficiais': ['administrador', 'gestor'],
        'relatorios_completos': ['administrador', 'gestor'],
        'logs_auditoria': ['administrador']
    }
    
    # IPs permitidos para operações administrativas
    ADMIN_ALLOWED_IPS = [
        '127.0.0.1',
        '::1',
        '10.0.0.0/8',
        '172.16.0.0/12',
        '192.168.0.0/16'
    ]
    
    @staticmethod
    def has_permission(user_role, resource, action):
        """Verifica se um role tem permissão para uma ação em um recurso"""
        if user_role not in AccessControl.ROLE_PERMISSIONS:
            return False
        
        resource_permissions = AccessControl.ROLE_PERMISSIONS[user_role].get(resource, [])
        return action in resource_permissions
    
    @staticmethod
    def has_sensitive_access(user_role, sensitive_resource):
        """Verifica se um role tem acesso a recursos sensíveis"""
        allowed_roles = AccessControl.SENSITIVE_RESOURCES.get(sensitive_resource, [])
        return user_role in allowed_roles
    
    @staticmethod
    def is_ip_allowed(ip_address, admin_only=False):
        """Verifica se um IP está na lista de IPs permitidos"""
        if not admin_only:
            return True
        
        try:
            client_ip = ipaddress.ip_address(ip_address)
            
            for allowed_range in AccessControl.ADMIN_ALLOWED_IPS:
                if '/' in allowed_range:
                    if client_ip in ipaddress.ip_network(allowed_range):
                        return True
                else:
                    if client_ip == ipaddress.ip_address(allowed_range):
                        return True
            
            return False
        except ValueError:
            return False

class RateLimiter:
    """Classe para controle de rate limiting"""
    
    def __init__(self):
        self.attempts = {}
        self.blocked_ips = {}
    
    def is_rate_limited(self, identifier, max_attempts=5, window_minutes=15):
        """Verifica se um identificador está sendo rate limited"""
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=window_minutes)
        
        # Remove tentativas antigas
        if identifier in self.attempts:
            self.attempts[identifier] = [
                attempt for attempt in self.attempts[identifier]
                if attempt > window_start
            ]
        
        # Verifica se excedeu o limite
        attempt_count = len(self.attempts.get(identifier, []))
        return attempt_count >= max_attempts
    
    def record_attempt(self, identifier):
        """Registra uma tentativa"""
        now = datetime.utcnow()
        
        if identifier not in self.attempts:
            self.attempts[identifier] = []
        
        self.attempts[identifier].append(now)
    
    def block_ip(self, ip_address, duration_minutes=30):
        """Bloqueia um IP por um período"""
        block_until = datetime.utcnow() + timedelta(minutes=duration_minutes)
        self.blocked_ips[ip_address] = block_until
    
    def is_ip_blocked(self, ip_address):
        """Verifica se um IP está bloqueado"""
        if ip_address not in self.blocked_ips:
            return False
        
        block_until = self.blocked_ips[ip_address]
        if datetime.utcnow() > block_until:
            del self.blocked_ips[ip_address]
            return False
        
        return True

# Instância global do rate limiter
rate_limiter = RateLimiter()

def require_permission(resource, action, sensitive_resource=None):
    """Decorator para verificar permissões"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Verifica se usuário está autenticado
            if not current_user.is_authenticated:
                log_audit_action('ACESSO_NEGADO', 'auth', None, {'motivo': 'Usuario nao autenticado'})
                return jsonify({'error': 'Acesso negado'}), 401
            
            # Verifica permissão básica
            if not AccessControl.has_permission(current_user.role.value, resource, action):
                log_audit_action('ACESSO_NEGADO', resource, None, {
                    'motivo': 'Permissao insuficiente',
                    'role': current_user.role.value,
                    'action': action
                })
                return jsonify({'error': 'Permissão insuficiente'}), 403
            
            # Verifica acesso a recursos sensíveis
            if sensitive_resource and not AccessControl.has_sensitive_access(current_user.role.value, sensitive_resource):
                log_audit_action('ACESSO_NEGADO', resource, None, {
                    'motivo': 'Acesso negado a recurso sensivel',
                    'sensitive_resource': sensitive_resource
                })
                return jsonify({'error': 'Acesso negado a recurso sensível'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def require_admin_ip():
    """Decorator para verificar se o IP está na lista de IPs administrativos"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
            
            if not AccessControl.is_ip_allowed(client_ip, admin_only=True):
                log_audit_action('ACESSO_NEGADO', 'admin', None, {
                    'motivo': 'IP nao autorizado para operacoes administrativas',
                    'ip': client_ip
                })
                return jsonify({'error': 'IP não autorizado para operações administrativas'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def rate_limit(max_attempts=5, window_minutes=15, per='ip'):
    """Decorator para rate limiting"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Define identificador baseado no tipo
            if per == 'ip':
                identifier = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
            elif per == 'user' and current_user.is_authenticated:
                identifier = f"user_{current_user.id}"
            else:
                identifier = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
            
            # Verifica se IP está bloqueado
            if rate_limiter.is_ip_blocked(identifier):
                log_audit_action('RATE_LIMIT_BLOCKED', 'security', None, {
                    'identifier': identifier,
                    'endpoint': request.endpoint
                })
                return jsonify({'error': 'IP temporariamente bloqueado'}), 429
            
            # Verifica rate limit
            if rate_limiter.is_rate_limited(identifier, max_attempts, window_minutes):
                # Bloqueia IP se exceder muito o limite
                rate_limiter.block_ip(identifier)
                
                log_audit_action('RATE_LIMIT_EXCEEDED', 'security', None, {
                    'identifier': identifier,
                    'endpoint': request.endpoint,
                    'max_attempts': max_attempts,
                    'window_minutes': window_minutes
                })
                return jsonify({'error': 'Muitas tentativas. Tente novamente mais tarde.'}), 429
            
            # Registra tentativa
            rate_limiter.record_attempt(identifier)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def log_security_event(event_type, details=None):
    """Registra eventos de segurança"""
    security_details = {
        'event_type': event_type,
        'ip_address': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
        'user_agent': request.headers.get('User-Agent'),
        'endpoint': request.endpoint,
        'method': request.method,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if details:
        security_details.update(details)
    
    log_audit_action('SECURITY_EVENT', 'security', None, security_details)

def validate_request_integrity():
    """Valida a integridade da requisição"""
    # Verifica headers de segurança
    required_headers = ['User-Agent']
    for header in required_headers:
        if not request.headers.get(header):
            return False, f'Header obrigatório ausente: {header}'
    
    # Verifica tamanho da requisição
    if request.content_length and request.content_length > current_app.config.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024):
        return False, 'Requisição muito grande'
    
    # Verifica método HTTP
    if request.method not in ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']:
        return False, 'Método HTTP não permitido'
    
    return True, 'OK'

def sanitize_input(data):
    """Sanitiza dados de entrada"""
    if isinstance(data, str):
        # Remove caracteres perigosos
        dangerous_chars = ['<', '>', '"', "'", '&', '\x00']
        for char in dangerous_chars:
            data = data.replace(char, '')
        
        # Limita tamanho
        if len(data) > 10000:
            data = data[:10000]
    
    elif isinstance(data, dict):
        sanitized = {}
        for key, value in data.items():
            sanitized[sanitize_input(key)] = sanitize_input(value)
        return sanitized
    
    elif isinstance(data, list):
        return [sanitize_input(item) for item in data]
    
    return data

# Middleware de segurança
def security_middleware():
    """Middleware para aplicar verificações de segurança"""
    # Valida integridade da requisição
    is_valid, message = validate_request_integrity()
    if not is_valid:
        log_security_event('INVALID_REQUEST', {'reason': message})
        return jsonify({'error': 'Requisição inválida'}), 400
    
    # Verifica se IP está bloqueado
    client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
    if rate_limiter.is_ip_blocked(client_ip):
        return jsonify({'error': 'IP bloqueado'}), 429

