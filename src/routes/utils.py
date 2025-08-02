from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required
from src.models import db
from src.models.crianca import StatusCrianca, TipoSanguineo, Crianca
from src.models.movimento import TipoMovimento, MotivoEntrada, MotivoSaida, MovimentoCrianca
from src.models.responsavel import TipoResponsavel, StatusResponsavel, Responsavel
from src.models.user import UserRole
from datetime import datetime, timedelta
from sqlalchemy import func

utils_bp = Blueprint('utils', __name__)

@utils_bp.route('/enums', methods=['GET'])
@login_required
def get_enums():
    """Retorna todos os enums do sistema para uso nos formulários"""
    try:
        return jsonify({
            'status_crianca': [{'value': status.value, 'label': status.value.replace('_', ' ').title()} for status in StatusCrianca],
            'tipo_sanguineo': [{'value': tipo.value, 'label': tipo.value} for tipo in TipoSanguineo],
            'tipo_movimento': [{'value': tipo.value, 'label': tipo.value.title()} for tipo in TipoMovimento],
            'motivo_entrada': [{'value': motivo.value, 'label': motivo.value.replace('_', ' ').title()} for motivo in MotivoEntrada],
            'motivo_saida': [{'value': motivo.value, 'label': motivo.value.replace('_', ' ').title()} for motivo in MotivoSaida],
            'tipo_responsavel': [{'value': tipo.value, 'label': tipo.value.replace('_', ' ').title()} for tipo in TipoResponsavel],
            'status_responsavel': [{'value': status.value, 'label': status.value.replace('_', ' ').title()} for status in StatusResponsavel],
            'user_role': [{'value': role.value, 'label': role.value.replace('_', ' ').title()} for role in UserRole],
            'sexo': [
                {'value': 'M', 'label': 'Masculino'},
                {'value': 'F', 'label': 'Feminino'}
            ]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao obter enums: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@utils_bp.route('/dashboard/stats', methods=['GET'])
@login_required
def get_dashboard_stats():
    """Retorna estatísticas para o dashboard"""
    try:
        # Estatísticas básicas de crianças
        total_criancas = Crianca.query.count()
        criancas_ativas = Crianca.query.filter_by(status=StatusCrianca.ATIVA).count()
        criancas_aguardando_adocao = Crianca.query.filter_by(status=StatusCrianca.AGUARDANDO_ADOCAO).count()
        criancas_em_processo_adocao = Crianca.query.filter_by(status=StatusCrianca.EM_PROCESSO_ADOCAO).count()
        
        # Estatísticas por sexo
        criancas_masculino = Crianca.query.filter_by(sexo='M').count()
        criancas_feminino = Crianca.query.filter_by(sexo='F').count()
        
        # Estatísticas por faixa etária
        hoje = datetime.now().date()
        faixas_etarias = {
            '0-2': 0,
            '3-5': 0,
            '6-11': 0,
            '12-17': 0,
            '18+': 0
        }
        
        for crianca in Crianca.query.all():
            idade = crianca.calcular_idade()
            if idade is not None:
                if idade <= 2:
                    faixas_etarias['0-2'] += 1
                elif idade <= 5:
                    faixas_etarias['3-5'] += 1
                elif idade <= 11:
                    faixas_etarias['6-11'] += 1
                elif idade <= 17:
                    faixas_etarias['12-17'] += 1
                else:
                    faixas_etarias['18+'] += 1
        
        # Movimentos recentes (últimos 30 dias)
        data_limite = datetime.now() - timedelta(days=30)
        entradas_recentes = MovimentoCrianca.query.filter(
            MovimentoCrianca.tipo == TipoMovimento.ENTRADA,
            MovimentoCrianca.data_movimento >= data_limite
        ).count()
        
        saidas_recentes = MovimentoCrianca.query.filter(
            MovimentoCrianca.tipo == TipoMovimento.SAIDA,
            MovimentoCrianca.data_movimento >= data_limite
        ).count()
        
        # Responsáveis ativos
        responsaveis_ativos = Responsavel.query.filter_by(status=StatusResponsavel.ATIVO).count()
        
        return jsonify({
            'criancas': {
                'total': total_criancas,
                'ativas': criancas_ativas,
                'aguardando_adocao': criancas_aguardando_adocao,
                'em_processo_adocao': criancas_em_processo_adocao,
                'por_sexo': {
                    'masculino': criancas_masculino,
                    'feminino': criancas_feminino
                },
                'por_faixa_etaria': faixas_etarias
            },
            'movimentos_30_dias': {
                'entradas': entradas_recentes,
                'saidas': saidas_recentes
            },
            'responsaveis_ativos': responsaveis_ativos
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao obter estatísticas: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@utils_bp.route('/dashboard/alertas', methods=['GET'])
@login_required
def get_alertas():
    """Retorna alertas importantes para o dashboard"""
    try:
        alertas = []
        
        # Crianças com permanência longa (mais de 2 anos)
        data_limite_permanencia = datetime.now() - timedelta(days=730)  # 2 anos
        criancas_permanencia_longa = Crianca.query.filter(
            Crianca.status == StatusCrianca.ATIVA,
            Crianca.data_criacao <= data_limite_permanencia
        ).count()
        
        if criancas_permanencia_longa > 0:
            alertas.append({
                'tipo': 'warning',
                'titulo': 'Permanência Longa',
                'mensagem': f'{criancas_permanencia_longa} criança(s) com mais de 2 anos no orfanato',
                'count': criancas_permanencia_longa
            })
        
        # Crianças próximas da maioridade (17 anos)
        criancas_proximas_maioridade = []
        for crianca in Crianca.query.filter_by(status=StatusCrianca.ATIVA).all():
            idade = crianca.calcular_idade()
            if idade and idade >= 17:
                criancas_proximas_maioridade.append(crianca)
        
        if criancas_proximas_maioridade:
            alertas.append({
                'tipo': 'info',
                'titulo': 'Próximos da Maioridade',
                'mensagem': f'{len(criancas_proximas_maioridade)} criança(s) com 17+ anos',
                'count': len(criancas_proximas_maioridade)
            })
        
        # Movimentos pendentes de confirmação
        movimentos_pendentes = MovimentoCrianca.query.filter_by(confirmado=False).count()
        if movimentos_pendentes > 0:
            alertas.append({
                'tipo': 'warning',
                'titulo': 'Movimentos Pendentes',
                'mensagem': f'{movimentos_pendentes} movimento(s) aguardando confirmação',
                'count': movimentos_pendentes
            })
        
        # Responsáveis pendentes de aprovação
        responsaveis_pendentes = Responsavel.query.filter_by(status=StatusResponsavel.PENDENTE_APROVACAO).count()
        if responsaveis_pendentes > 0:
            alertas.append({
                'tipo': 'info',
                'titulo': 'Aprovações Pendentes',
                'mensagem': f'{responsaveis_pendentes} responsável(is) aguardando aprovação',
                'count': responsaveis_pendentes
            })
        
        return jsonify({
            'alertas': alertas
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao obter alertas: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@utils_bp.route('/search', methods=['GET'])
@login_required
def search_global():
    """Busca global no sistema"""
    try:
        query = request.args.get('q', '').strip()
        if not query or len(query) < 2:
            return jsonify({'error': 'Query deve ter pelo menos 2 caracteres'}), 400
        
        resultados = {
            'criancas': [],
            'responsaveis': [],
            'movimentos': []
        }
        
        # Busca crianças
        criancas = Crianca.query.filter(
            (Crianca.nome_completo.ilike(f'%{query}%')) |
            (Crianca.nome_social.ilike(f'%{query}%'))
        ).limit(10).all()
        
        resultados['criancas'] = [
            {
                'id': c.id,
                'nome': c.nome_completo,
                'idade': c.calcular_idade(),
                'status': c.status.value,
                'tipo': 'crianca'
            } for c in criancas
        ]
        
        # Busca responsáveis
        responsaveis = Responsavel.query.filter(
            Responsavel.nome_completo.ilike(f'%{query}%')
        ).limit(10).all()
        
        resultados['responsaveis'] = [
            {
                'id': r.id,
                'nome': r.nome_completo,
                'tipo': r.tipo.value,
                'status': r.status.value,
                'tipo': 'responsavel'
            } for r in responsaveis
        ]
        
        return jsonify(resultados), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro na busca global: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

