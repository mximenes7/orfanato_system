from flask import Blueprint, request, jsonify, current_app, send_file
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from src.models import db
from src.models.movimento import (
    MovimentoCrianca, TipoMovimento, MotivoEntrada, MotivoSaida, 
    DocumentoMovimento
)
from src.models.crianca import Crianca, StatusCrianca
from src.utils.auth import role_required, log_audit_action
from datetime import datetime
import os
import uuid

movimento_bp = Blueprint('movimento', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_file(file, upload_type='documentos'):
    """Salva arquivo enviado e retorna o caminho"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{uuid.uuid4().hex}{ext}"
        
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], upload_type)
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join(upload_dir, unique_filename)
        file.save(file_path)
        
        return file_path
    return None

@movimento_bp.route('/movimentos', methods=['GET'])
@login_required
def list_movimentos():
    """Lista todos os movimentos com filtros e paginação"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        tipo_filter = request.args.get('tipo', '').strip()
        crianca_id = request.args.get('crianca_id', type=int)
        confirmado_filter = request.args.get('confirmado', '').strip()
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        
        query = MovimentoCrianca.query
        
        # Filtro por tipo
        if tipo_filter:
            try:
                tipo_enum = TipoMovimento(tipo_filter)
                query = query.filter(MovimentoCrianca.tipo == tipo_enum)
            except ValueError:
                pass
        
        # Filtro por criança
        if crianca_id:
            query = query.filter(MovimentoCrianca.crianca_id == crianca_id)
        
        # Filtro por confirmação
        if confirmado_filter.lower() in ['true', 'false']:
            confirmado = confirmado_filter.lower() == 'true'
            query = query.filter(MovimentoCrianca.confirmado == confirmado)
        
        # Filtros de data
        if data_inicio:
            try:
                data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
                query = query.filter(MovimentoCrianca.data_movimento >= data_inicio_dt)
            except ValueError:
                pass
        
        if data_fim:
            try:
                data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d')
                # Adiciona 23:59:59 para incluir todo o dia
                data_fim_dt = data_fim_dt.replace(hour=23, minute=59, second=59)
                query = query.filter(MovimentoCrianca.data_movimento <= data_fim_dt)
            except ValueError:
                pass
        
        # Ordenação e paginação
        movimentos = query.order_by(MovimentoCrianca.data_movimento.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'movimentos': [movimento.to_dict() for movimento in movimentos.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': movimentos.total,
                'pages': movimentos.pages,
                'has_next': movimentos.has_next,
                'has_prev': movimentos.has_prev
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar movimentos: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>', methods=['GET'])
@login_required
def get_movimento(movimento_id):
    """Obtém detalhes de um movimento específico"""
    try:
        movimento = MovimentoCrianca.query.get_or_404(movimento_id)
        return jsonify({'movimento': movimento.to_dict()}), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao obter movimento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def create_movimento():
    """Cria um novo movimento (entrada ou saída)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validação dos campos obrigatórios
        required_fields = ['crianca_id', 'tipo', 'data_movimento']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Campo {field} é obrigatório'}), 400
        
        # Verifica se a criança existe
        crianca = Crianca.query.get(data['crianca_id'])
        if not crianca:
            return jsonify({'error': 'Criança não encontrada'}), 404
        
        # Valida tipo de movimento
        try:
            tipo = TipoMovimento(data['tipo'])
        except ValueError:
            return jsonify({'error': 'Tipo de movimento inválido'}), 400
        
        # Valida data do movimento
        try:
            data_movimento = datetime.strptime(data['data_movimento'], '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                # Tenta formato apenas com data
                data_movimento = datetime.strptime(data['data_movimento'], '%Y-%m-%d')
            except ValueError:
                return jsonify({'error': 'Data de movimento inválida (formato: YYYY-MM-DD HH:MM:SS)'}), 400
        
        # Valida motivos baseado no tipo
        motivo_entrada = None
        motivo_saida = None
        
        if tipo == TipoMovimento.ENTRADA:
            if not data.get('motivo_entrada'):
                return jsonify({'error': 'Motivo de entrada é obrigatório'}), 400
            try:
                motivo_entrada = MotivoEntrada(data['motivo_entrada'])
            except ValueError:
                return jsonify({'error': 'Motivo de entrada inválido'}), 400
        
        elif tipo == TipoMovimento.SAIDA:
            if not data.get('motivo_saida'):
                return jsonify({'error': 'Motivo de saída é obrigatório'}), 400
            try:
                motivo_saida = MotivoSaida(data['motivo_saida'])
            except ValueError:
                return jsonify({'error': 'Motivo de saída inválido'}), 400
        
        # Verifica se já existe movimento não confirmado para a criança
        movimento_pendente = MovimentoCrianca.query.filter_by(
            crianca_id=data['crianca_id'],
            confirmado=False
        ).first()
        
        if movimento_pendente:
            return jsonify({'error': 'Já existe um movimento pendente para esta criança'}), 409
        
        # Cria novo movimento
        novo_movimento = MovimentoCrianca(
            crianca_id=data['crianca_id'],
            tipo=tipo,
            data_movimento=data_movimento,
            motivo_entrada=motivo_entrada,
            motivo_saida=motivo_saida,
            origem_destino=data.get('origem_destino', '').strip() or None,
            endereco_origem_destino=data.get('endereco_origem_destino', '').strip() or None,
            contato_origem_destino=data.get('contato_origem_destino', '').strip() or None,
            responsavel_encaminhamento=data.get('responsavel_encaminhamento', '').strip() or None,
            cargo_responsavel=data.get('cargo_responsavel', '').strip() or None,
            documento_responsavel=data.get('documento_responsavel', '').strip() or None,
            numero_processo=data.get('numero_processo', '').strip() or None,
            vara_responsavel=data.get('vara_responsavel', '').strip() or None,
            numero_oficio=data.get('numero_oficio', '').strip() or None,
            observacoes=data.get('observacoes', '').strip() or None,
            condicoes_chegada_saida=data.get('condicoes_chegada_saida', '').strip() or None,
            pertences=data.get('pertences', '').strip() or None,
            criado_por_id=current_user.id
        )
        
        db.session.add(novo_movimento)
        db.session.commit()
        
        log_audit_action('MOVIMENTO_CRIADO', 'movimentos_crianca', novo_movimento.id, None, novo_movimento.to_dict())
        
        return jsonify({
            'message': 'Movimento registrado com sucesso',
            'movimento': novo_movimento.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao criar movimento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>', methods=['PUT'])
@role_required('administrador', 'gestor')
def update_movimento(movimento_id):
    """Atualiza informações de um movimento"""
    try:
        movimento = MovimentoCrianca.query.get_or_404(movimento_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Não permite editar movimento já confirmado
        if movimento.confirmado:
            return jsonify({'error': 'Não é possível editar movimento já confirmado'}), 400
        
        dados_anteriores = movimento.to_dict()
        
        # Atualiza campos permitidos
        if 'data_movimento' in data:
            try:
                data_movimento = datetime.strptime(data['data_movimento'], '%Y-%m-%d %H:%M:%S')
                movimento.data_movimento = data_movimento
            except ValueError:
                try:
                    data_movimento = datetime.strptime(data['data_movimento'], '%Y-%m-%d')
                    movimento.data_movimento = data_movimento
                except ValueError:
                    return jsonify({'error': 'Data de movimento inválida'}), 400
        
        # Atualiza motivos
        if movimento.tipo == TipoMovimento.ENTRADA and 'motivo_entrada' in data:
            try:
                movimento.motivo_entrada = MotivoEntrada(data['motivo_entrada'])
            except ValueError:
                return jsonify({'error': 'Motivo de entrada inválido'}), 400
        
        if movimento.tipo == TipoMovimento.SAIDA and 'motivo_saida' in data:
            try:
                movimento.motivo_saida = MotivoSaida(data['motivo_saida'])
            except ValueError:
                return jsonify({'error': 'Motivo de saída inválido'}), 400
        
        # Atualiza outros campos
        campos_texto = [
            'origem_destino', 'endereco_origem_destino', 'contato_origem_destino',
            'responsavel_encaminhamento', 'cargo_responsavel', 'documento_responsavel',
            'numero_processo', 'vara_responsavel', 'numero_oficio',
            'observacoes', 'condicoes_chegada_saida', 'pertences'
        ]
        
        for campo in campos_texto:
            if campo in data:
                setattr(movimento, campo, data[campo].strip() or None)
        
        movimento.data_atualizacao = datetime.utcnow()
        movimento.atualizado_por_id = current_user.id
        
        db.session.commit()
        
        log_audit_action('MOVIMENTO_ATUALIZADO', 'movimentos_crianca', movimento.id, dados_anteriores, movimento.to_dict())
        
        return jsonify({
            'message': 'Movimento atualizado com sucesso',
            'movimento': movimento.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao atualizar movimento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>/confirmar', methods=['POST'])
@role_required('administrador', 'gestor')
def confirmar_movimento(movimento_id):
    """Confirma um movimento"""
    try:
        movimento = MovimentoCrianca.query.get_or_404(movimento_id)
        
        if movimento.confirmado:
            return jsonify({'error': 'Movimento já confirmado'}), 400
        
        dados_anteriores = movimento.to_dict()
        
        # Confirma o movimento
        movimento.confirmar_movimento(current_user.id)
        
        db.session.commit()
        
        log_audit_action('MOVIMENTO_CONFIRMADO', 'movimentos_crianca', movimento.id, dados_anteriores, movimento.to_dict())
        
        return jsonify({
            'message': 'Movimento confirmado com sucesso',
            'movimento': movimento.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao confirmar movimento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>/documentos', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def upload_documento_movimento(movimento_id):
    """Upload de documento do movimento"""
    try:
        movimento = MovimentoCrianca.query.get_or_404(movimento_id)
        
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
        documento = DocumentoMovimento(
            movimento_id=movimento_id,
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
        
        log_audit_action('DOCUMENTO_MOVIMENTO_ADICIONADO', 'documentos_movimento', documento.id, None, documento.to_dict())
        
        return jsonify({
            'message': 'Documento adicionado com sucesso',
            'documento': documento.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao fazer upload do documento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>/documentos', methods=['GET'])
@login_required
def list_documentos_movimento(movimento_id):
    """Lista documentos de um movimento"""
    try:
        movimento = MovimentoCrianca.query.get_or_404(movimento_id)
        documentos = DocumentoMovimento.query.filter_by(movimento_id=movimento_id).order_by(DocumentoMovimento.data_upload.desc()).all()
        
        return jsonify({
            'documentos': [doc.to_dict() for doc in documentos]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar documentos: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>/documentos/<int:documento_id>/download', methods=['GET'])
@login_required
def download_documento_movimento(movimento_id, documento_id):
    """Download de documento do movimento"""
    try:
        documento = DocumentoMovimento.query.filter_by(
            id=documento_id, 
            movimento_id=movimento_id
        ).first_or_404()
        
        if not os.path.exists(documento.arquivo_path):
            return jsonify({'error': 'Arquivo não encontrado'}), 404
        
        log_audit_action('DOCUMENTO_MOVIMENTO_BAIXADO', 'documentos_movimento', documento.id)
        
        return send_file(
            documento.arquivo_path,
            as_attachment=True,
            download_name=documento.arquivo_nome_original
        )
        
    except Exception as e:
        current_app.logger.error(f"Erro ao baixar documento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/movimentos/<int:movimento_id>/documentos/<int:documento_id>', methods=['DELETE'])
@role_required('administrador', 'gestor')
def delete_documento_movimento(movimento_id, documento_id):
    """Remove documento do movimento"""
    try:
        documento = DocumentoMovimento.query.filter_by(
            id=documento_id, 
            movimento_id=movimento_id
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
        
        log_audit_action('DOCUMENTO_MOVIMENTO_REMOVIDO', 'documentos_movimento', documento_id, dados_anteriores)
        
        return jsonify({'message': 'Documento removido com sucesso'}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao remover documento: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@movimento_bp.route('/criancas/<int:crianca_id>/movimentos', methods=['GET'])
@login_required
def list_movimentos_crianca(crianca_id):
    """Lista movimentos de uma criança específica"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        movimentos = MovimentoCrianca.query.filter_by(crianca_id=crianca_id).order_by(MovimentoCrianca.data_movimento.desc()).all()
        
        return jsonify({
            'crianca': crianca.to_dict(),
            'movimentos': [movimento.to_dict() for movimento in movimentos]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar movimentos da criança: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

