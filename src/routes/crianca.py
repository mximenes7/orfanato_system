from flask import Blueprint, request, jsonify, current_app, send_file
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from src.models import db
from src.models.crianca import Crianca, StatusCrianca, TipoSanguineo, DocumentoCrianca
from src.utils.auth import role_required, log_audit_action, validate_cpf
from datetime import datetime, date
import os
import uuid
from PIL import Image

crianca_bp = Blueprint('crianca', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx'}
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename, allowed_extensions=ALLOWED_EXTENSIONS):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def save_uploaded_file(file, upload_type='documentos'):
    """Salva arquivo enviado e retorna o caminho"""
    if file and allowed_file(file.filename):
        # Gera nome único para o arquivo
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{uuid.uuid4().hex}{ext}"
        
        # Define diretório de upload
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], upload_type)
        os.makedirs(upload_dir, exist_ok=True)
        
        # Salva arquivo
        file_path = os.path.join(upload_dir, unique_filename)
        file.save(file_path)
        
        # Se for imagem, redimensiona para otimizar
        if upload_type == 'fotos' and allowed_file(filename, ALLOWED_IMAGE_EXTENSIONS):
            try:
                with Image.open(file_path) as img:
                    # Redimensiona mantendo proporção (máximo 800x800)
                    img.thumbnail((800, 800), Image.Resampling.LANCZOS)
                    img.save(file_path, optimize=True, quality=85)
            except Exception as e:
                current_app.logger.warning(f"Erro ao redimensionar imagem: {str(e)}")
        
        return file_path
    return None

@crianca_bp.route('/criancas', methods=['GET'])
@login_required
def list_criancas():
    """Lista todas as crianças com filtros e paginação"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '').strip()
        status_filter = request.args.get('status', '').strip()
        idade_min = request.args.get('idade_min', type=int)
        idade_max = request.args.get('idade_max', type=int)
        sexo_filter = request.args.get('sexo', '').strip()
        
        query = Crianca.query
        
        # Filtro de busca por nome
        if search:
            query = query.filter(
                (Crianca.nome_completo.ilike(f'%{search}%')) |
                (Crianca.nome_social.ilike(f'%{search}%'))
            )
        
        # Filtro por status
        if status_filter:
            try:
                status_enum = StatusCrianca(status_filter)
                query = query.filter(Crianca.status == status_enum)
            except ValueError:
                pass
        
        # Filtro por sexo
        if sexo_filter and sexo_filter in ['M', 'F']:
            query = query.filter(Crianca.sexo == sexo_filter)
        
        # Filtros de idade (calculados no Python por simplicidade)
        criancas_filtradas = []
        for crianca in query.all():
            idade = crianca.calcular_idade()
            if idade is not None:
                if idade_min is not None and idade < idade_min:
                    continue
                if idade_max is not None and idade > idade_max:
                    continue
            criancas_filtradas.append(crianca)
        
        # Paginação manual
        total = len(criancas_filtradas)
        start = (page - 1) * per_page
        end = start + per_page
        criancas_pagina = criancas_filtradas[start:end]
        
        return jsonify({
            'criancas': [crianca.to_dict() for crianca in criancas_pagina],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page,
                'has_next': end < total,
                'has_prev': page > 1
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar crianças: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>', methods=['GET'])
@login_required
def get_crianca(crianca_id):
    """Obtém detalhes de uma criança específica"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        
        # Verifica permissões (assistentes sociais só veem dados básicos)
        include_sensitive = current_user.is_admin() or current_user.is_gestor()
        
        return jsonify({
            'crianca': crianca.to_dict(include_sensitive=include_sensitive)
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao obter criança: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas', methods=['POST'])
@role_required('administrador', 'gestor')
def create_crianca():
    """Cria uma nova criança"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validação dos campos obrigatórios
        required_fields = ['nome_completo', 'data_nascimento', 'sexo']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Campo {field} é obrigatório'}), 400
        
        # Validações específicas
        if data['sexo'] not in ['M', 'F']:
            return jsonify({'error': 'Sexo deve ser M ou F'}), 400
        
        # Valida data de nascimento
        try:
            data_nascimento = datetime.strptime(data['data_nascimento'], '%Y-%m-%d').date()
            if data_nascimento > date.today():
                return jsonify({'error': 'Data de nascimento não pode ser futura'}), 400
        except ValueError:
            return jsonify({'error': 'Data de nascimento inválida (formato: YYYY-MM-DD)'}), 400
        
        # Valida CPF se fornecido
        if data.get('cpf'):
            cpf_limpo = ''.join(filter(str.isdigit, data['cpf']))
            if not validate_cpf(cpf_limpo):
                return jsonify({'error': 'CPF inválido'}), 400
            
            # Verifica se CPF já existe
            if Crianca.query.filter_by(cpf=cpf_limpo).first():
                return jsonify({'error': 'CPF já cadastrado'}), 409
            data['cpf'] = cpf_limpo
        
        # Valida tipo sanguíneo
        if data.get('tipo_sanguineo'):
            try:
                tipo_sanguineo = TipoSanguineo(data['tipo_sanguineo'])
            except ValueError:
                return jsonify({'error': 'Tipo sanguíneo inválido'}), 400
        else:
            tipo_sanguineo = TipoSanguineo.DESCONHECIDO
        
        # Valida status
        if data.get('status'):
            try:
                status = StatusCrianca(data['status'])
            except ValueError:
                return jsonify({'error': 'Status inválido'}), 400
        else:
            status = StatusCrianca.ATIVA
        
        # Cria nova criança
        nova_crianca = Crianca(
            nome_completo=data['nome_completo'].strip(),
            nome_social=data.get('nome_social', '').strip() or None,
            data_nascimento=data_nascimento,
            sexo=data['sexo'],
            genero=data.get('genero', '').strip() or None,
            cpf=data.get('cpf'),
            rg=data.get('rg', '').strip() or None,
            certidao_nascimento=data.get('certidao_nascimento', '').strip() or None,
            nis=data.get('nis', '').strip() or None,
            nome_mae=data.get('nome_mae', '').strip() or None,
            nome_pai=data.get('nome_pai', '').strip() or None,
            nome_responsavel_legal=data.get('nome_responsavel_legal', '').strip() or None,
            tipo_sanguineo=tipo_sanguineo,
            alergias=data.get('alergias', '').strip() or None,
            medicamentos_uso_continuo=data.get('medicamentos_uso_continuo', '').strip() or None,
            condicoes_medicas=data.get('condicoes_medicas', '').strip() or None,
            deficiencias=data.get('deficiencias', '').strip() or None,
            escolaridade=data.get('escolaridade', '').strip() or None,
            escola_atual=data.get('escola_atual', '').strip() or None,
            necessidades_educacionais_especiais=data.get('necessidades_educacionais_especiais', '').strip() or None,
            status=status,
            quarto=data.get('quarto', '').strip() or None,
            observacoes=data.get('observacoes', '').strip() or None,
            criado_por_id=current_user.id
        )
        
        db.session.add(nova_crianca)
        db.session.commit()
        
        log_audit_action('CRIANCA_CRIADA', 'criancas', nova_crianca.id, None, nova_crianca.to_dict(include_sensitive=True))
        
        return jsonify({
            'message': 'Criança cadastrada com sucesso',
            'crianca': nova_crianca.to_dict(include_sensitive=True)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao criar criança: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>', methods=['PUT'])
@role_required('administrador', 'gestor')
def update_crianca(crianca_id):
    """Atualiza informações de uma criança"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Dados anteriores para auditoria
        dados_anteriores = crianca.to_dict(include_sensitive=True)
        
        # Atualiza campos permitidos
        if 'nome_completo' in data:
            crianca.nome_completo = data['nome_completo'].strip()
        
        if 'nome_social' in data:
            crianca.nome_social = data['nome_social'].strip() or None
        
        if 'data_nascimento' in data:
            try:
                data_nascimento = datetime.strptime(data['data_nascimento'], '%Y-%m-%d').date()
                if data_nascimento > date.today():
                    return jsonify({'error': 'Data de nascimento não pode ser futura'}), 400
                crianca.data_nascimento = data_nascimento
            except ValueError:
                return jsonify({'error': 'Data de nascimento inválida'}), 400
        
        if 'sexo' in data:
            if data['sexo'] not in ['M', 'F']:
                return jsonify({'error': 'Sexo deve ser M ou F'}), 400
            crianca.sexo = data['sexo']
        
        if 'genero' in data:
            crianca.genero = data['genero'].strip() or None
        
        if 'cpf' in data and data['cpf']:
            cpf_limpo = ''.join(filter(str.isdigit, data['cpf']))
            if not validate_cpf(cpf_limpo):
                return jsonify({'error': 'CPF inválido'}), 400
            
            # Verifica se CPF já existe em outra criança
            existing_crianca = Crianca.query.filter(Crianca.cpf == cpf_limpo, Crianca.id != crianca_id).first()
            if existing_crianca:
                return jsonify({'error': 'CPF já cadastrado para outra criança'}), 409
            
            crianca.cpf = cpf_limpo
        
        # Atualiza outros campos
        campos_texto = [
            'rg', 'certidao_nascimento', 'nis', 'nome_mae', 'nome_pai', 'nome_responsavel_legal',
            'alergias', 'medicamentos_uso_continuo', 'condicoes_medicas', 'deficiencias',
            'escolaridade', 'escola_atual', 'necessidades_educacionais_especiais',
            'quarto', 'observacoes'
        ]
        
        for campo in campos_texto:
            if campo in data:
                setattr(crianca, campo, data[campo].strip() or None)
        
        # Atualiza tipo sanguíneo
        if 'tipo_sanguineo' in data:
            try:
                crianca.tipo_sanguineo = TipoSanguineo(data['tipo_sanguineo'])
            except ValueError:
                return jsonify({'error': 'Tipo sanguíneo inválido'}), 400
        
        # Atualiza status
        if 'status' in data:
            try:
                crianca.status = StatusCrianca(data['status'])
            except ValueError:
                return jsonify({'error': 'Status inválido'}), 400
        
        crianca.data_atualizacao = datetime.utcnow()
        crianca.atualizado_por_id = current_user.id
        
        db.session.commit()
        
        log_audit_action('CRIANCA_ATUALIZADA', 'criancas', crianca.id, dados_anteriores, crianca.to_dict(include_sensitive=True))
        
        return jsonify({
            'message': 'Criança atualizada com sucesso',
            'crianca': crianca.to_dict(include_sensitive=True)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao atualizar criança: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>/foto', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def upload_foto_crianca(crianca_id):
    """Upload de foto da criança"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        
        if 'foto' not in request.files:
            return jsonify({'error': 'Nenhuma foto enviada'}), 400
        
        file = request.files['foto']
        if file.filename == '':
            return jsonify({'error': 'Nenhuma foto selecionada'}), 400
        
        if not allowed_file(file.filename, ALLOWED_IMAGE_EXTENSIONS):
            return jsonify({'error': 'Tipo de arquivo não permitido. Use PNG, JPG, JPEG ou GIF'}), 400
        
        # Remove foto anterior se existir
        if crianca.foto_perfil and os.path.exists(crianca.foto_perfil):
            try:
                os.remove(crianca.foto_perfil)
            except OSError:
                pass
        
        # Salva nova foto
        file_path = save_uploaded_file(file, 'fotos')
        if not file_path:
            return jsonify({'error': 'Erro ao salvar foto'}), 500
        
        dados_anteriores = {'foto_perfil': crianca.foto_perfil}
        crianca.foto_perfil = file_path
        crianca.data_atualizacao = datetime.utcnow()
        crianca.atualizado_por_id = current_user.id
        
        db.session.commit()
        
        log_audit_action('FOTO_CRIANCA_ATUALIZADA', 'criancas', crianca.id, dados_anteriores, {'foto_perfil': file_path})
        
        return jsonify({
            'message': 'Foto atualizada com sucesso',
            'foto_url': crianca.get_foto_url()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao fazer upload da foto: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>/documentos', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def upload_documento_crianca(crianca_id):
    """Upload de documento da criança"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        
        if 'documento' not in request.files:
            return jsonify({'error': 'Nenhum documento enviado'}), 400
        
        file = request.files['documento']
        if file.filename == '':
            return jsonify({'error': 'Nenhum documento selecionado'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Tipo de arquivo não permitido'}), 400
        
        # Dados do documento
        nome = request.form.get('nome', '').strip()
        tipo = request.form.get('tipo', '').strip()
        descricao = request.form.get('descricao', '').strip()
        
        if not nome or not tipo:
            return jsonify({'error': 'Nome e tipo do documento são obrigatórios'}), 400
        
        # Salva arquivo
        file_path = save_uploaded_file(file, 'documentos')
        if not file_path:
            return jsonify({'error': 'Erro ao salvar documento'}), 500
        
        # Cria registro do documento
        documento = DocumentoCrianca(
            crianca_id=crianca_id,
            nome=nome,
            tipo=tipo,
            descricao=descricao or None,
            arquivo_path=file_path,
            arquivo_nome_original=file.filename,
            arquivo_tamanho=os.path.getsize(file_path),
            arquivo_tipo=file.content_type,
            uploaded_por_id=current_user.id
        )
        
        db.session.add(documento)
        db.session.commit()
        
        log_audit_action('DOCUMENTO_CRIANCA_ADICIONADO', 'documentos_crianca', documento.id, None, documento.to_dict())
        
        return jsonify({
            'message': 'Documento adicionado com sucesso',
            'documento': documento.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao fazer upload do documento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>/documentos', methods=['GET'])
@login_required
def list_documentos_crianca(crianca_id):
    """Lista documentos de uma criança"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        documentos = DocumentoCrianca.query.filter_by(crianca_id=crianca_id).order_by(DocumentoCrianca.data_upload.desc()).all()
        
        return jsonify({
            'documentos': [doc.to_dict() for doc in documentos]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar documentos: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>/documentos/<int:documento_id>/download', methods=['GET'])
@login_required
def download_documento_crianca(crianca_id, documento_id):
    """Download de documento da criança"""
    try:
        documento = DocumentoCrianca.query.filter_by(
            id=documento_id, 
            crianca_id=crianca_id
        ).first_or_404()
        
        if not os.path.exists(documento.arquivo_path):
            return jsonify({'error': 'Arquivo não encontrado'}), 404
        
        log_audit_action('DOCUMENTO_CRIANCA_BAIXADO', 'documentos_crianca', documento.id)
        
        return send_file(
            documento.arquivo_path,
            as_attachment=True,
            download_name=documento.arquivo_nome_original
        )
        
    except Exception as e:
        current_app.logger.error(f"Erro ao baixar documento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@crianca_bp.route('/criancas/<int:crianca_id>/documentos/<int:documento_id>', methods=['DELETE'])
@role_required('administrador', 'gestor')
def delete_documento_crianca(crianca_id, documento_id):
    """Remove documento da criança"""
    try:
        documento = DocumentoCrianca.query.filter_by(
            id=documento_id, 
            crianca_id=crianca_id
        ).first_or_404()
        
        dados_anteriores = documento.to_dict()
        
        # Remove arquivo físico
        if os.path.exists(documento.arquivo_path):
            try:
                os.remove(documento.arquivo_path)
            except OSError:
                pass
        
        db.session.delete(documento)
        db.session.commit()
        
        log_audit_action('DOCUMENTO_CRIANCA_REMOVIDO', 'documentos_crianca', documento_id, dados_anteriores)
        
        return jsonify({'message': 'Documento removido com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao remover documento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

