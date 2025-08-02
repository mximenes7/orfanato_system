from functools import wraps
from flask import request, jsonify, current_app
from flask_login import current_user
from src.models.user import UserRole, AuditLog, db
import json
from datetime import datetime

def role_required(*roles):
    """
    Decorador para exigir níveis específicos de acesso
    
    Args:
        *roles: Lista de roles necessários (UserRole ou string)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({'error': 'Acesso negado. Login necessário.'}), 401
            
            if not current_user.ativo:
                return jsonify({'error': 'Conta desativada.'}), 403
            
            # Converte strings para UserRole se necessário
            required_roles = []
            for role in roles:
                if isinstance(role, str):
                    try:
                        required_roles.append(UserRole(role))
                    except ValueError:
                        current_app.logger.error(f"Role inválido: {role}")
                        return jsonify({'error': 'Configuração de acesso inválida.'}), 500
                else:
                    required_roles.append(role)
            
            if not current_user.can_access(required_roles):
                log_audit_action(
                    'ACESSO_NEGADO',
                    'auth',
                    None,
                    {'roles_necessarios': [r.value for r in required_roles], 'role_usuario': current_user.role.value}
                )
                return jsonify({'error': 'Acesso negado. Privilégios insuficientes.'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_required(f):
    """Decorador para exigir acesso de administrador"""
    return role_required(UserRole.ADMINISTRADOR)(f)

def gestor_required(f):
    """Decorador para exigir acesso de gestor ou superior"""
    return role_required(UserRole.ADMINISTRADOR, UserRole.GESTOR)(f)

def log_audit_action(acao, tabela, registro_id=None, dados_anteriores=None, dados_novos=None):
    """
    Registra uma ação no log de auditoria
    
    Args:
        acao (str): Tipo de ação realizada
        tabela (str): Nome da tabela afetada
        registro_id (int): ID do registro afetado
        dados_anteriores (dict): Dados antes da alteração
        dados_novos (dict): Dados após a alteração
    """
    try:
        audit_log = AuditLog(
            user_id=current_user.id if current_user.is_authenticated else None,
            acao=acao,
            tabela=tabela,
            registro_id=registro_id,
            dados_anteriores=json.dumps(dados_anteriores, default=str) if dados_anteriores else None,
            dados_novos=json.dumps(dados_novos, default=str) if dados_novos else None,
            ip_address=get_client_ip(),
            user_agent=request.headers.get('User-Agent', '')[:500] if request else None
        )
        
        db.session.add(audit_log)
        db.session.commit()
        
    except Exception as e:
        current_app.logger.error(f"Erro ao registrar auditoria: {str(e)}")
        # Não falha a operação principal se o log de auditoria falhar
        db.session.rollback()

def get_client_ip():
    """Obtém o IP do cliente considerando proxies"""
    if request:
        # Verifica headers de proxy
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr
    return None

def validate_password_strength(password):
    """
    Valida a força da senha
    
    Args:
        password (str): Senha a ser validada
        
    Returns:
        tuple: (is_valid, errors)
    """
    errors = []
    
    if len(password) < 8:
        errors.append("A senha deve ter pelo menos 8 caracteres")
    
    if not any(c.isupper() for c in password):
        errors.append("A senha deve conter pelo menos uma letra maiúscula")
    
    if not any(c.islower() for c in password):
        errors.append("A senha deve conter pelo menos uma letra minúscula")
    
    if not any(c.isdigit() for c in password):
        errors.append("A senha deve conter pelo menos um número")
    
    special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    if not any(c in special_chars for c in password):
        errors.append("A senha deve conter pelo menos um caractere especial")
    
    return len(errors) == 0, errors

def format_cpf(cpf):
    """Formata CPF para exibição"""
    if not cpf:
        return ""
    
    # Remove caracteres não numéricos
    cpf = ''.join(filter(str.isdigit, cpf))
    
    if len(cpf) == 11:
        return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
    
    return cpf

def validate_cpf(cpf):
    """
    Valida CPF
    
    Args:
        cpf (str): CPF a ser validado
        
    Returns:
        bool: True se válido, False caso contrário
    """
    if not cpf:
        return False
    
    # Remove caracteres não numéricos
    cpf = ''.join(filter(str.isdigit, cpf))
    
    # Verifica se tem 11 dígitos
    if len(cpf) != 11:
        return False
    
    # Verifica se todos os dígitos são iguais
    if cpf == cpf[0] * 11:
        return False
    
    # Calcula o primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = soma % 11
    digito1 = 0 if resto < 2 else 11 - resto
    
    # Calcula o segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = soma % 11
    digito2 = 0 if resto < 2 else 11 - resto
    
    # Verifica se os dígitos calculados conferem
    return cpf[9] == str(digito1) and cpf[10] == str(digito2)

