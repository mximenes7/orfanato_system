from flask import Blueprint, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from src.models.user import User, UserRole, db
from src.utils.auth import (
    role_required, admin_required, log_audit_action, 
    validate_password_strength, validate_cpf, format_cpf
)
from datetime import datetime
import re

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    """Endpoint para login de usuários"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'error': 'Username e senha são obrigatórios'}), 400
        
        # Busca usuário por username ou email
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if not user or not user.check_password(password):
            log_audit_action('LOGIN_FALHOU', 'users', None, {'username': username})
            return jsonify({'error': 'Credenciais inválidas'}), 401
        
        if not user.ativo:
            log_audit_action('LOGIN_CONTA_DESATIVADA', 'users', user.id)
            return jsonify({'error': 'Conta desativada'}), 403
        
        # Realiza o login
        login_user(user, remember=True)
        user.update_last_login()
        
        log_audit_action('LOGIN_SUCESSO', 'users', user.id)
        
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro no login: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Endpoint para logout de usuários"""
    try:
        user_id = current_user.id
        log_audit_action('LOGOUT', 'users', user_id)
        logout_user()
        
        return jsonify({'message': 'Logout realizado com sucesso'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro no logout: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    """Retorna informações do usuário atual"""
    return jsonify({
        'user': current_user.to_dict(),
        'permissions': {
            'is_admin': current_user.is_admin(),
            'is_gestor': current_user.is_gestor(),
            'is_assistente_social': current_user.is_assistente_social()
        }
    }), 200

@auth_bp.route('/register', methods=['POST'])
@admin_required
def register():
    """Endpoint para registro de novos usuários (apenas admins)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validação dos campos obrigatórios
        required_fields = ['username', 'email', 'password', 'nome_completo', 'cpf', 'role']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Campo {field} é obrigatório'}), 400
        
        username = data['username'].strip().lower()
        email = data['email'].strip().lower()
        password = data['password']
        nome_completo = data['nome_completo'].strip()
        cpf = data['cpf'].strip()
        role = data['role']
        telefone = data.get('telefone', '').strip()
        
        # Validações
        if len(username) < 3:
            return jsonify({'error': 'Username deve ter pelo menos 3 caracteres'}), 400
        
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return jsonify({'error': 'Username deve conter apenas letras, números e underscore'}), 400
        
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            return jsonify({'error': 'Email inválido'}), 400
        
        if not validate_cpf(cpf):
            return jsonify({'error': 'CPF inválido'}), 400
        
        # Valida força da senha
        is_valid, password_errors = validate_password_strength(password)
        if not is_valid:
            return jsonify({'error': 'Senha fraca', 'details': password_errors}), 400
        
        # Valida role
        try:
            user_role = UserRole(role)
        except ValueError:
            return jsonify({'error': 'Nível de acesso inválido'}), 400
        
        # Verifica se username já existe
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username já existe'}), 409
        
        # Verifica se email já existe
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email já existe'}), 409
        
        # Verifica se CPF já existe
        cpf_limpo = ''.join(filter(str.isdigit, cpf))
        if User.query.filter_by(cpf=cpf_limpo).first():
            return jsonify({'error': 'CPF já existe'}), 409
        
        # Cria novo usuário
        new_user = User(
            username=username,
            email=email,
            nome_completo=nome_completo,
            cpf=cpf_limpo,
            telefone=telefone,
            role=user_role,
            ativo=True,
            email_verificado=False,
            criado_por_id=current_user.id
        )
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        log_audit_action('USUARIO_CRIADO', 'users', new_user.id, None, new_user.to_dict())
        
        return jsonify({
            'message': 'Usuário criado com sucesso',
            'user': new_user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro no registro: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@auth_bp.route('/users', methods=['GET'])
@role_required(UserRole.ADMINISTRADOR, UserRole.GESTOR)
def list_users():
    """Lista todos os usuários (admins e gestores)"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '').strip()
        role_filter = request.args.get('role', '').strip()
        
        query = User.query
        
        # Filtro de busca
        if search:
            query = query.filter(
                (User.nome_completo.ilike(f'%{search}%')) |
                (User.username.ilike(f'%{search}%')) |
                (User.email.ilike(f'%{search}%'))
            )
        
        # Filtro por role
        if role_filter:
            try:
                role_enum = UserRole(role_filter)
                query = query.filter(User.role == role_enum)
            except ValueError:
                pass
        
        # Paginação
        users = query.order_by(User.nome_completo).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'users': [user.to_dict() for user in users.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': users.total,
                'pages': users.pages,
                'has_next': users.has_next,
                'has_prev': users.has_prev
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar usuários: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@auth_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    """Atualiza informações de um usuário (apenas admins)"""
    try:
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Dados anteriores para auditoria
        dados_anteriores = user.to_dict(include_sensitive=True)
        
        # Campos que podem ser atualizados
        if 'nome_completo' in data:
            user.nome_completo = data['nome_completo'].strip()
        
        if 'email' in data:
            email = data['email'].strip().lower()
            if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
                return jsonify({'error': 'Email inválido'}), 400
            
            # Verifica se email já existe em outro usuário
            existing_user = User.query.filter(User.email == email, User.id != user_id).first()
            if existing_user:
                return jsonify({'error': 'Email já existe'}), 409
            
            user.email = email
        
        if 'telefone' in data:
            user.telefone = data['telefone'].strip()
        
        if 'role' in data:
            try:
                user.role = UserRole(data['role'])
            except ValueError:
                return jsonify({'error': 'Nível de acesso inválido'}), 400
        
        if 'ativo' in data:
            user.ativo = bool(data['ativo'])
        
        # Atualiza senha se fornecida
        if 'password' in data and data['password']:
            is_valid, password_errors = validate_password_strength(data['password'])
            if not is_valid:
                return jsonify({'error': 'Senha fraca', 'details': password_errors}), 400
            user.set_password(data['password'])
        
        user.data_atualizacao = datetime.utcnow()
        db.session.commit()
        
        log_audit_action('USUARIO_ATUALIZADO', 'users', user.id, dados_anteriores, user.to_dict(include_sensitive=True))
        
        return jsonify({
            'message': 'Usuário atualizado com sucesso',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao atualizar usuário: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@auth_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """Desativa um usuário (soft delete)"""
    try:
        user = User.query.get_or_404(user_id)
        
        # Não permite deletar o próprio usuário
        if user.id == current_user.id:
            return jsonify({'error': 'Não é possível desativar sua própria conta'}), 400
        
        # Não permite deletar se for o último admin
        if user.is_admin():
            admin_count = User.query.filter_by(role=UserRole.ADMINISTRADOR, ativo=True).count()
            if admin_count <= 1:
                return jsonify({'error': 'Não é possível desativar o último administrador'}), 400
        
        dados_anteriores = user.to_dict(include_sensitive=True)
        user.ativo = False
        user.data_atualizacao = datetime.utcnow()
        
        db.session.commit()
        
        log_audit_action('USUARIO_DESATIVADO', 'users', user.id, dados_anteriores, user.to_dict(include_sensitive=True))
        
        return jsonify({'message': 'Usuário desativado com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao desativar usuário: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Permite ao usuário alterar sua própria senha"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')
        
        if not current_password or not new_password:
            return jsonify({'error': 'Senha atual e nova senha são obrigatórias'}), 400
        
        # Verifica senha atual
        if not current_user.check_password(current_password):
            log_audit_action('TROCA_SENHA_FALHOU', 'users', current_user.id, {'motivo': 'senha_atual_incorreta'})
            return jsonify({'error': 'Senha atual incorreta'}), 400
        
        # Valida nova senha
        is_valid, password_errors = validate_password_strength(new_password)
        if not is_valid:
            return jsonify({'error': 'Nova senha fraca', 'details': password_errors}), 400
        
        # Atualiza senha
        current_user.set_password(new_password)
        current_user.data_atualizacao = datetime.utcnow()
        db.session.commit()
        
        log_audit_action('SENHA_ALTERADA', 'users', current_user.id)
        
        return jsonify({'message': 'Senha alterada com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao alterar senha: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

