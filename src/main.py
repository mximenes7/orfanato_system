import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory, request, jsonify
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_cors import CORS
from src.models import db, User, UserRole
from src.models.crianca import Crianca
from src.models.movimento import MovimentoCrianca
from src.models.responsavel import Responsavel
from src.routes.user import user_bp
from src.config.config import config
from src.config.security import SecurityConfig, get_security_headers
from src.utils.access_control import security_middleware
from datetime import datetime

def create_app(config_name=None):
    """Factory function para criar a aplicação Flask"""
    
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
    
    # Carrega configurações
    app.config.from_object(config[config_name])
    
    # Configurações de segurança
    app.config['SECRET_KEY'] = SecurityConfig.SECRET_KEY
    app.config['PERMANENT_SESSION_LIFETIME'] = SecurityConfig.PERMANENT_SESSION_LIFETIME
    app.config['SESSION_COOKIE_SECURE'] = False  # Para desenvolvimento
    app.config['SESSION_COOKIE_HTTPONLY'] = SecurityConfig.SESSION_COOKIE_HTTPONLY
    app.config['SESSION_COOKIE_SAMESITE'] = SecurityConfig.SESSION_COOKIE_SAMESITE
    app.config['MAX_CONTENT_LENGTH'] = SecurityConfig.MAX_CONTENT_LENGTH
    
    # Inicializa extensões
    db.init_app(app)
    
    # CORS
    CORS(app, origins=['http://localhost:3000', 'http://127.0.0.1:3000'])
    
    # Configuração do Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, faça login para acessar esta página.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Configuração do Flask-Migrate
    migrate = Migrate(app, db)
    
    # Middleware de segurança
    @app.before_request
    def before_request():
        # Aplica middleware de segurança apenas para rotas da API
        if request.path.startswith('/api/'):
            response = security_middleware()
            if response:
                return response
    
    # Headers de segurança
    @app.after_request
    def after_request(response):
        # Adiciona headers de segurança
        security_headers = get_security_headers()
        for header, value in security_headers.items():
            response.headers[header] = value
        
        # Log de requisições para auditoria
        if request.path.startswith('/api/'):
            from src.utils.auth import log_audit_action
            try:
                log_audit_action('HTTP_REQUEST', 'system', None, {
                    'method': request.method,
                    'path': request.path,
                    'status_code': response.status_code,
                    'ip_address': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
                    'user_agent': request.headers.get('User-Agent', '')
                })
            except Exception:
                pass  # Não falha se não conseguir logar
        
        return response
    
    # Registra blueprints
    app.register_blueprint(user_bp, url_prefix='/api')
    
    # Importa e registra blueprint de autenticação
    from src.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    
    # Importa e registra blueprint de crianças
    from src.routes.crianca import crianca_bp
    app.register_blueprint(crianca_bp, url_prefix='/api')
    
    # Importa e registra blueprint de utilidades
    from src.routes.utils import utils_bp
    app.register_blueprint(utils_bp, url_prefix='/api')
    
    # Importa e registra blueprint de movimentos
    from src.routes.movimento import movimento_bp
    app.register_blueprint(movimento_bp, url_prefix='/api')
    
    # Importa e registra blueprint de responsáveis
    from src.routes.responsavel import responsavel_bp
    app.register_blueprint(responsavel_bp, url_prefix='/api')
    
    # Importa e registra blueprint de relatórios
    from src.routes.relatorios import relatorios_bp
    app.register_blueprint(relatorios_bp, url_prefix='/api')
    
    # Cria tabelas do banco de dados
    with app.app_context():
        db.create_all()
        
        # Cria usuário administrador padrão se não existir
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                email='admin@orfanato.com',
                nome_completo='Administrador do Sistema',
                cpf='00000000000',
                role=UserRole.ADMINISTRADOR,
                ativo=True,
                email_verificado=True
            )
            admin_user.set_password('Admin@123')  # Senha mais segura
            db.session.add(admin_user)
            db.session.commit()
            print("Usuário administrador criado: admin / Admin@123")
    
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve(path):
        static_folder_path = app.static_folder
        if static_folder_path is None:
            return "Static folder not configured", 404

        if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
            return send_from_directory(static_folder_path, path)
        else:
            index_path = os.path.join(static_folder_path, 'index.html')
            if os.path.exists(index_path):
                return send_from_directory(static_folder_path, 'index.html')
            else:
                return "index.html not found", 404
    
    return app

# Cria a aplicação
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)

