from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from src.models import db
from src.models.responsavel import (
    Responsavel, TipoResponsavel, StatusResponsavel, 
    ResponsavelCrianca, RegistroVisita
)
from src.models.crianca import Crianca
from src.utils.auth import role_required, log_audit_action, validate_cpf, format_cpf
from datetime import datetime, date
import json

responsavel_bp = Blueprint('responsavel', __name__)

@responsavel_bp.route('/responsaveis', methods=['GET'])
@login_required
def list_responsaveis():
    """Lista todos os responsáveis com filtros e paginação"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '').strip()
        tipo_filter = request.args.get('tipo', '').strip()
        status_filter = request.args.get('status', '').strip()
        
        query = Responsavel.query
        
        # Filtro de busca por nome
        if search:
            query = query.filter(Responsavel.nome_completo.ilike(f'%{search}%'))
        
        # Filtro por tipo
        if tipo_filter:
            try:
                tipo_enum = TipoResponsavel(tipo_filter)
                query = query.filter(Responsavel.tipo == tipo_enum)
            except ValueError:
                pass
        
        # Filtro por status
        if status_filter:
            try:
                status_enum = StatusResponsavel(status_filter)
                query = query.filter(Responsavel.status == status_enum)
            except ValueError:
                pass
        
        # Ordenação e paginação
        responsaveis = query.order_by(Responsavel.nome_completo).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'responsaveis': [responsavel.to_dict() for responsavel in responsaveis.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': responsaveis.total,
                'pages': responsaveis.pages,
                'has_next': responsaveis.has_next,
                'has_prev': responsaveis.has_prev
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar responsáveis: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/responsaveis/<int:responsavel_id>', methods=['GET'])
@login_required
def get_responsavel(responsavel_id):
    """Obtém detalhes de um responsável específico"""
    try:
        responsavel = Responsavel.query.get_or_404(responsavel_id)
        
        # Verifica permissões (assistentes sociais só veem dados básicos)
        include_sensitive = current_user.is_admin() or current_user.is_gestor()
        
        return jsonify({
            'responsavel': responsavel.to_dict(include_sensitive=include_sensitive)
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao obter responsável: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/responsaveis', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def create_responsavel():
    """Cria um novo responsável"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validação dos campos obrigatórios
        required_fields = ['nome_completo', 'cpf', 'tipo']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Campo {field} é obrigatório'}), 400
        
        # Valida CPF
        cpf_limpo = ''.join(filter(str.isdigit, data['cpf']))
        if not validate_cpf(cpf_limpo):
            return jsonify({'error': 'CPF inválido'}), 400
        
        # Verifica se CPF já existe
        if Responsavel.query.filter_by(cpf=cpf_limpo).first():
            return jsonify({'error': 'CPF já cadastrado'}), 409
        
        # Valida tipo
        try:
            tipo = TipoResponsavel(data['tipo'])
        except ValueError:
            return jsonify({'error': 'Tipo de responsável inválido'}), 400
        
        # Valida data de nascimento se fornecida
        data_nascimento = None
        if data.get('data_nascimento'):
            try:
                data_nascimento = datetime.strptime(data['data_nascimento'], '%Y-%m-%d').date()
                if data_nascimento > date.today():
                    return jsonify({'error': 'Data de nascimento não pode ser futura'}), 400
            except ValueError:
                return jsonify({'error': 'Data de nascimento inválida (formato: YYYY-MM-DD)'}), 400
        
        # Valida sexo se fornecido
        if data.get('sexo') and data['sexo'] not in ['M', 'F']:
            return jsonify({'error': 'Sexo deve ser M ou F'}), 400
        
        # Cria novo responsável
        novo_responsavel = Responsavel(
            nome_completo=data['nome_completo'].strip(),
            cpf=cpf_limpo,
            rg=data.get('rg', '').strip() or None,
            data_nascimento=data_nascimento,
            sexo=data.get('sexo', '').strip() or None,
            estado_civil=data.get('estado_civil', '').strip() or None,
            profissao=data.get('profissao', '').strip() or None,
            telefone_principal=data.get('telefone_principal', '').strip() or None,
            telefone_secundario=data.get('telefone_secundario', '').strip() or None,
            email=data.get('email', '').strip() or None,
            endereco_logradouro=data.get('endereco_logradouro', '').strip() or None,
            endereco_numero=data.get('endereco_numero', '').strip() or None,
            endereco_complemento=data.get('endereco_complemento', '').strip() or None,
            endereco_bairro=data.get('endereco_bairro', '').strip() or None,
            endereco_cidade=data.get('endereco_cidade', '').strip() or None,
            endereco_estado=data.get('endereco_estado', '').strip() or None,
            endereco_cep=data.get('endereco_cep', '').strip() or None,
            tipo=tipo,
            status=StatusResponsavel.PENDENTE_APROVACAO,
            parentesco=data.get('parentesco', '').strip() or None,
            organizacao=data.get('organizacao', '').strip() or None,
            cargo=data.get('cargo', '').strip() or None,
            registro_profissional=data.get('registro_profissional', '').strip() or None,
            restricoes=data.get('restricoes', '').strip() or None,
            observacoes=data.get('observacoes', '').strip() or None,
            criado_por_id=current_user.id
        )
        
        # Valida data de validade se fornecida
        if data.get('data_validade_autorizacao'):
            try:
                data_validade = datetime.strptime(data['data_validade_autorizacao'], '%Y-%m-%d').date()
                if data_validade < date.today():
                    return jsonify({'error': 'Data de validade não pode ser passada'}), 400
                novo_responsavel.data_validade_autorizacao = data_validade
            except ValueError:
                return jsonify({'error': 'Data de validade inválida (formato: YYYY-MM-DD)'}), 400
        
        db.session.add(novo_responsavel)
        db.session.commit()
        
        log_audit_action('RESPONSAVEL_CRIADO', 'responsaveis', novo_responsavel.id, None, novo_responsavel.to_dict(include_sensitive=True))
        
        return jsonify({
            'message': 'Responsável cadastrado com sucesso',
            'responsavel': novo_responsavel.to_dict(include_sensitive=True)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao criar responsável: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/responsaveis/<int:responsavel_id>', methods=['PUT'])
@role_required('administrador', 'gestor')
def update_responsavel(responsavel_id):
    """Atualiza informações de um responsável"""
    try:
        responsavel = Responsavel.query.get_or_404(responsavel_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        dados_anteriores = responsavel.to_dict(include_sensitive=True)
        
        # Atualiza campos permitidos
        if 'nome_completo' in data:
            responsavel.nome_completo = data['nome_completo'].strip()
        
        if 'cpf' in data:
            cpf_limpo = ''.join(filter(str.isdigit, data['cpf']))
            if not validate_cpf(cpf_limpo):
                return jsonify({'error': 'CPF inválido'}), 400
            
            # Verifica se CPF já existe em outro responsável
            existing_responsavel = Responsavel.query.filter(Responsavel.cpf == cpf_limpo, Responsavel.id != responsavel_id).first()
            if existing_responsavel:
                return jsonify({'error': 'CPF já cadastrado para outro responsável'}), 409
            
            responsavel.cpf = cpf_limpo
        
        if 'data_nascimento' in data and data['data_nascimento']:
            try:
                data_nascimento = datetime.strptime(data['data_nascimento'], '%Y-%m-%d').date()
                if data_nascimento > date.today():
                    return jsonify({'error': 'Data de nascimento não pode ser futura'}), 400
                responsavel.data_nascimento = data_nascimento
            except ValueError:
                return jsonify({'error': 'Data de nascimento inválida'}), 400
        
        if 'sexo' in data:
            if data['sexo'] and data['sexo'] not in ['M', 'F']:
                return jsonify({'error': 'Sexo deve ser M ou F'}), 400
            responsavel.sexo = data['sexo'].strip() or None
        
        if 'tipo' in data:
            try:
                responsavel.tipo = TipoResponsavel(data['tipo'])
            except ValueError:
                return jsonify({'error': 'Tipo de responsável inválido'}), 400
        
        if 'status' in data:
            try:
                responsavel.status = StatusResponsavel(data['status'])
            except ValueError:
                return jsonify({'error': 'Status inválido'}), 400
        
        # Atualiza outros campos
        campos_texto = [
            'rg', 'estado_civil', 'profissao', 'telefone_principal', 'telefone_secundario', 'email',
            'endereco_logradouro', 'endereco_numero', 'endereco_complemento', 'endereco_bairro',
            'endereco_cidade', 'endereco_estado', 'endereco_cep', 'parentesco', 'organizacao',
            'cargo', 'registro_profissional', 'restricoes', 'observacoes'
        ]
        
        for campo in campos_texto:
            if campo in data:
                setattr(responsavel, campo, data[campo].strip() or None)
        
        # Atualiza data de validade
        if 'data_validade_autorizacao' in data:
            if data['data_validade_autorizacao']:
                try:
                    data_validade = datetime.strptime(data['data_validade_autorizacao'], '%Y-%m-%d').date()
                    if data_validade < date.today():
                        return jsonify({'error': 'Data de validade não pode ser passada'}), 400
                    responsavel.data_validade_autorizacao = data_validade
                except ValueError:
                    return jsonify({'error': 'Data de validade inválida'}), 400
            else:
                responsavel.data_validade_autorizacao = None
        
        # Atualiza campos de verificação
        if 'documentos_verificados' in data:
            responsavel.documentos_verificados = bool(data['documentos_verificados'])
        
        if 'background_check' in data:
            responsavel.background_check = bool(data['background_check'])
        
        responsavel.data_atualizacao = datetime.utcnow()
        responsavel.atualizado_por_id = current_user.id
        
        db.session.commit()
        
        log_audit_action('RESPONSAVEL_ATUALIZADO', 'responsaveis', responsavel.id, dados_anteriores, responsavel.to_dict(include_sensitive=True))
        
        return jsonify({
            'message': 'Responsável atualizado com sucesso',
            'responsavel': responsavel.to_dict(include_sensitive=True)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao atualizar responsável: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/responsaveis/<int:responsavel_id>/aprovar', methods=['POST'])
@role_required('administrador', 'gestor')
def aprovar_responsavel(responsavel_id):
    """Aprova um responsável"""
    try:
        responsavel = Responsavel.query.get_or_404(responsavel_id)
        
        if responsavel.status != StatusResponsavel.PENDENTE_APROVACAO:
            return jsonify({'error': 'Responsável não está pendente de aprovação'}), 400
        
        dados_anteriores = responsavel.to_dict(include_sensitive=True)
        
        responsavel.status = StatusResponsavel.ATIVO
        responsavel.data_aprovacao = datetime.utcnow()
        responsavel.aprovado_por_id = current_user.id
        responsavel.data_atualizacao = datetime.utcnow()
        responsavel.atualizado_por_id = current_user.id
        
        db.session.commit()
        
        log_audit_action('RESPONSAVEL_APROVADO', 'responsaveis', responsavel.id, dados_anteriores, responsavel.to_dict(include_sensitive=True))
        
        return jsonify({
            'message': 'Responsável aprovado com sucesso',
            'responsavel': responsavel.to_dict(include_sensitive=True)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao aprovar responsável: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/responsaveis/<int:responsavel_id>/criancas', methods=['POST'])
@role_required('administrador', 'gestor')
def vincular_crianca_responsavel(responsavel_id):
    """Vincula uma criança a um responsável"""
    try:
        responsavel = Responsavel.query.get_or_404(responsavel_id)
        data = request.get_json()
        
        if not data or not data.get('crianca_id'):
            return jsonify({'error': 'ID da criança é obrigatório'}), 400
        
        crianca = Crianca.query.get(data['crianca_id'])
        if not crianca:
            return jsonify({'error': 'Criança não encontrada'}), 404
        
        # Verifica se já existe vínculo ativo
        vinculo_existente = ResponsavelCrianca.query.filter_by(
            responsavel_id=responsavel_id,
            crianca_id=data['crianca_id'],
            ativo=True
        ).first()
        
        if vinculo_existente:
            return jsonify({'error': 'Vínculo já existe entre responsável e criança'}), 409
        
        # Cria novo vínculo
        novo_vinculo = ResponsavelCrianca(
            responsavel_id=responsavel_id,
            crianca_id=data['crianca_id'],
            tipo_relacionamento=data.get('tipo_relacionamento', '').strip() or None,
            pode_visitar=data.get('pode_visitar', True),
            pode_levar_passeio=data.get('pode_levar_passeio', False),
            pode_pernoitar=data.get('pode_pernoitar', False),
            pode_decidir_medico=data.get('pode_decidir_medico', False),
            criado_por_id=current_user.id
        )
        
        db.session.add(novo_vinculo)
        db.session.commit()
        
        log_audit_action('VINCULO_RESPONSAVEL_CRIANCA_CRIADO', 'responsavel_crianca', novo_vinculo.id, None, novo_vinculo.to_dict())
        
        return jsonify({
            'message': 'Vínculo criado com sucesso',
            'vinculo': novo_vinculo.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao vincular criança: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/responsaveis/<int:responsavel_id>/criancas', methods=['GET'])
@login_required
def list_criancas_responsavel(responsavel_id):
    """Lista crianças vinculadas a um responsável"""
    try:
        responsavel = Responsavel.query.get_or_404(responsavel_id)
        vinculos = ResponsavelCrianca.query.filter_by(responsavel_id=responsavel_id, ativo=True).all()
        
        return jsonify({
            'responsavel': responsavel.to_dict(),
            'vinculos': [vinculo.to_dict() for vinculo in vinculos]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar crianças do responsável: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/visitas', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def registrar_visita():
    """Registra uma nova visita"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validação dos campos obrigatórios
        required_fields = ['responsavel_id', 'crianca_id']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Campo {field} é obrigatório'}), 400
        
        # Verifica se responsável e criança existem
        responsavel = Responsavel.query.get(data['responsavel_id'])
        if not responsavel:
            return jsonify({'error': 'Responsável não encontrado'}), 404
        
        crianca = Crianca.query.get(data['crianca_id'])
        if not crianca:
            return jsonify({'error': 'Criança não encontrada'}), 404
        
        # Verifica se responsável pode visitar
        if not responsavel.pode_visitar():
            return jsonify({'error': 'Responsável não autorizado a realizar visitas'}), 403
        
        # Verifica se existe vínculo ativo
        vinculo = ResponsavelCrianca.query.filter_by(
            responsavel_id=data['responsavel_id'],
            crianca_id=data['crianca_id'],
            ativo=True,
            pode_visitar=True
        ).first()
        
        if not vinculo:
            return jsonify({'error': 'Não existe vínculo ativo que permita visitas entre responsável e criança'}), 403
        
        # Verifica se já existe visita em andamento
        visita_em_andamento = RegistroVisita.query.filter_by(
            responsavel_id=data['responsavel_id'],
            crianca_id=data['crianca_id'],
            visita_finalizada=False
        ).first()
        
        if visita_em_andamento:
            return jsonify({'error': 'Já existe uma visita em andamento para este responsável e criança'}), 409
        
        # Cria novo registro de visita
        nova_visita = RegistroVisita(
            responsavel_id=data['responsavel_id'],
            crianca_id=data['crianca_id'],
            data_entrada=datetime.utcnow(),
            motivo_visita=data.get('motivo_visita', '').strip() or None,
            local_visita=data.get('local_visita', '').strip() or None,
            acompanhantes=json.dumps(data.get('acompanhantes', [])) if data.get('acompanhantes') else None,
            observacoes_entrada=data.get('observacoes_entrada', '').strip() or None,
            registrado_por_id=current_user.id
        )
        
        db.session.add(nova_visita)
        db.session.commit()
        
        log_audit_action('VISITA_INICIADA', 'registros_visita', nova_visita.id, None, nova_visita.to_dict())
        
        return jsonify({
            'message': 'Visita registrada com sucesso',
            'visita': nova_visita.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao registrar visita: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/visitas/<int:visita_id>/finalizar', methods=['POST'])
@role_required('administrador', 'gestor', 'assistente_social')
def finalizar_visita(visita_id):
    """Finaliza uma visita"""
    try:
        visita = RegistroVisita.query.get_or_404(visita_id)
        
        if visita.visita_finalizada:
            return jsonify({'error': 'Visita já finalizada'}), 400
        
        data = request.get_json() or {}
        dados_anteriores = visita.to_dict()
        
        # Finaliza a visita
        visita.finalizar_visita(
            current_user.id,
            data.get('observacoes_saida', '').strip() or None
        )
        
        # Atualiza comportamento da criança se fornecido
        if data.get('comportamento_crianca'):
            visita.comportamento_crianca = data['comportamento_crianca'].strip()
        
        db.session.commit()
        
        log_audit_action('VISITA_FINALIZADA', 'registros_visita', visita.id, dados_anteriores, visita.to_dict())
        
        return jsonify({
            'message': 'Visita finalizada com sucesso',
            'visita': visita.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erro ao finalizar visita: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/visitas', methods=['GET'])
@login_required
def list_visitas():
    """Lista visitas com filtros e paginação"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        responsavel_id = request.args.get('responsavel_id', type=int)
        crianca_id = request.args.get('crianca_id', type=int)
        em_andamento = request.args.get('em_andamento', '').strip()
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        
        query = RegistroVisita.query
        
        # Filtros
        if responsavel_id:
            query = query.filter(RegistroVisita.responsavel_id == responsavel_id)
        
        if crianca_id:
            query = query.filter(RegistroVisita.crianca_id == crianca_id)
        
        if em_andamento.lower() == 'true':
            query = query.filter(RegistroVisita.visita_finalizada == False)
        elif em_andamento.lower() == 'false':
            query = query.filter(RegistroVisita.visita_finalizada == True)
        
        # Filtros de data
        if data_inicio:
            try:
                data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
                query = query.filter(RegistroVisita.data_entrada >= data_inicio_dt)
            except ValueError:
                pass
        
        if data_fim:
            try:
                data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d')
                data_fim_dt = data_fim_dt.replace(hour=23, minute=59, second=59)
                query = query.filter(RegistroVisita.data_entrada <= data_fim_dt)
            except ValueError:
                pass
        
        # Ordenação e paginação
        visitas = query.order_by(RegistroVisita.data_entrada.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'visitas': [visita.to_dict() for visita in visitas.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': visitas.total,
                'pages': visitas.pages,
                'has_next': visitas.has_next,
                'has_prev': visitas.has_prev
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar visitas: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@responsavel_bp.route('/criancas/<int:crianca_id>/responsaveis', methods=['GET'])
@login_required
def list_responsaveis_crianca(crianca_id):
    """Lista responsáveis vinculados a uma criança"""
    try:
        crianca = Crianca.query.get_or_404(crianca_id)
        vinculos = ResponsavelCrianca.query.filter_by(crianca_id=crianca_id, ativo=True).all()
        
        return jsonify({
            'crianca': crianca.to_dict(),
            'vinculos': [vinculo.to_dict() for vinculo in vinculos]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao listar responsáveis da criança: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

