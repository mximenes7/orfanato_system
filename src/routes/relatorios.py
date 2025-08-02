from flask import Blueprint, request, jsonify, current_app, make_response
from flask_login import login_required, current_user
from src.models import db
from src.models.crianca import Crianca, StatusCrianca
from src.models.movimento import MovimentoCrianca, TipoMovimento, MotivoEntrada, MotivoSaida
from src.models.responsavel import Responsavel, StatusResponsavel, RegistroVisita
from src.models.user import AuditLog
from src.utils.auth import role_required, log_audit_action
from datetime import datetime, timedelta, date
from sqlalchemy import func, and_, or_
import json
import csv
import io

relatorios_bp = Blueprint('relatorios', __name__)

@relatorios_bp.route('/relatorios/criancas-periodo', methods=['GET'])
@role_required('administrador', 'gestor')
def relatorio_criancas_periodo():
    """Relatório de crianças por período"""
    try:
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        formato = request.args.get('formato', 'json').lower()
        
        if not data_inicio or not data_fim:
            return jsonify({'error': 'Data de início e fim são obrigatórias'}), 400
        
        try:
            data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
            data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError:
            return jsonify({'error': 'Formato de data inválido (YYYY-MM-DD)'}), 400
        
        # Entradas no período
        entradas = MovimentoCrianca.query.filter(
            MovimentoCrianca.tipo == TipoMovimento.ENTRADA,
            MovimentoCrianca.data_movimento >= data_inicio_dt,
            MovimentoCrianca.data_movimento <= data_fim_dt
        ).all()
        
        # Saídas no período
        saidas = MovimentoCrianca.query.filter(
            MovimentoCrianca.tipo == TipoMovimento.SAIDA,
            MovimentoCrianca.data_movimento >= data_inicio_dt,
            MovimentoCrianca.data_movimento <= data_fim_dt
        ).all()
        
        # Estatísticas de entradas por motivo
        entradas_por_motivo = {}
        for entrada in entradas:
            motivo = entrada.motivo_entrada.value if entrada.motivo_entrada else 'Não informado'
            entradas_por_motivo[motivo] = entradas_por_motivo.get(motivo, 0) + 1
        
        # Estatísticas de saídas por motivo
        saidas_por_motivo = {}
        for saida in saidas:
            motivo = saida.motivo_saida.value if saida.motivo_saida else 'Não informado'
            saidas_por_motivo[motivo] = saidas_por_motivo.get(motivo, 0) + 1
        
        # Crianças ativas no final do período
        criancas_ativas = Crianca.query.filter_by(status=StatusCrianca.ATIVA).count()
        
        relatorio = {
            'periodo': {
                'data_inicio': data_inicio,
                'data_fim': data_fim
            },
            'resumo': {
                'total_entradas': len(entradas),
                'total_saidas': len(saidas),
                'saldo_periodo': len(entradas) - len(saidas),
                'criancas_ativas_final_periodo': criancas_ativas
            },
            'entradas': {
                'total': len(entradas),
                'por_motivo': entradas_por_motivo,
                'detalhes': [entrada.to_dict() for entrada in entradas]
            },
            'saidas': {
                'total': len(saidas),
                'por_motivo': saidas_por_motivo,
                'detalhes': [saida.to_dict() for saida in saidas]
            }
        }
        
        log_audit_action('RELATORIO_GERADO', 'relatorios', None, {'tipo': 'criancas_periodo', 'periodo': f"{data_inicio} a {data_fim}"})
        
        if formato == 'csv':
            return gerar_csv_criancas_periodo(relatorio)
        
        return jsonify(relatorio), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar relatório: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/relatorios/criancas-demografico', methods=['GET'])
@role_required('administrador', 'gestor')
def relatorio_criancas_demografico():
    """Relatório demográfico das crianças"""
    try:
        incluir_inativos = request.args.get('incluir_inativos', 'false').lower() == 'true'
        formato = request.args.get('formato', 'json').lower()
        
        # Base query
        query = Crianca.query
        if not incluir_inativos:
            query = query.filter_by(status=StatusCrianca.ATIVA)
        
        criancas = query.all()
        
        # Estatísticas por sexo
        por_sexo = {'M': 0, 'F': 0, 'Não informado': 0}
        for crianca in criancas:
            sexo = crianca.sexo if crianca.sexo else 'Não informado'
            por_sexo[sexo] = por_sexo.get(sexo, 0) + 1
        
        # Estatísticas por faixa etária
        faixas_etarias = {
            '0-2 anos': 0,
            '3-5 anos': 0,
            '6-11 anos': 0,
            '12-17 anos': 0,
            '18+ anos': 0,
            'Não informado': 0
        }
        
        for crianca in criancas:
            idade = crianca.calcular_idade()
            if idade is None:
                faixas_etarias['Não informado'] += 1
            elif idade <= 2:
                faixas_etarias['0-2 anos'] += 1
            elif idade <= 5:
                faixas_etarias['3-5 anos'] += 1
            elif idade <= 11:
                faixas_etarias['6-11 anos'] += 1
            elif idade <= 17:
                faixas_etarias['12-17 anos'] += 1
            else:
                faixas_etarias['18+ anos'] += 1
        
        # Estatísticas por status
        por_status = {}
        for crianca in criancas:
            status = crianca.status.value
            por_status[status] = por_status.get(status, 0) + 1
        
        # Tempo médio de permanência (apenas para crianças ativas)
        criancas_ativas = [c for c in criancas if c.status == StatusCrianca.ATIVA]
        tempo_permanencia = []
        for crianca in criancas_ativas:
            dias = (datetime.now() - crianca.data_criacao).days
            tempo_permanencia.append(dias)
        
        tempo_medio_permanencia = sum(tempo_permanencia) / len(tempo_permanencia) if tempo_permanencia else 0
        
        relatorio = {
            'data_geracao': datetime.now().isoformat(),
            'incluir_inativos': incluir_inativos,
            'total_criancas': len(criancas),
            'por_sexo': por_sexo,
            'por_faixa_etaria': faixas_etarias,
            'por_status': por_status,
            'tempo_medio_permanencia_dias': round(tempo_medio_permanencia, 1),
            'detalhes_criancas': [
                {
                    'id': c.id,
                    'nome': c.nome_completo,
                    'idade': c.calcular_idade(),
                    'sexo': c.sexo,
                    'status': c.status.value,
                    'data_entrada': c.data_criacao.isoformat(),
                    'dias_permanencia': (datetime.now() - c.data_criacao).days
                } for c in criancas
            ]
        }
        
        log_audit_action('RELATORIO_GERADO', 'relatorios', None, {'tipo': 'demografico', 'incluir_inativos': incluir_inativos})
        
        if formato == 'csv':
            return gerar_csv_demografico(relatorio)
        
        return jsonify(relatorio), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar relatório demográfico: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/relatorios/visitas', methods=['GET'])
@role_required('administrador', 'gestor')
def relatorio_visitas():
    """Relatório de visitas"""
    try:
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        crianca_id = request.args.get('crianca_id', type=int)
        responsavel_id = request.args.get('responsavel_id', type=int)
        formato = request.args.get('formato', 'json').lower()
        
        if not data_inicio or not data_fim:
            return jsonify({'error': 'Data de início e fim são obrigatórias'}), 400
        
        try:
            data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
            data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError:
            return jsonify({'error': 'Formato de data inválido (YYYY-MM-DD)'}), 400
        
        # Base query
        query = RegistroVisita.query.filter(
            RegistroVisita.data_entrada >= data_inicio_dt,
            RegistroVisita.data_entrada <= data_fim_dt
        )
        
        # Filtros opcionais
        if crianca_id:
            query = query.filter(RegistroVisita.crianca_id == crianca_id)
        
        if responsavel_id:
            query = query.filter(RegistroVisita.responsavel_id == responsavel_id)
        
        visitas = query.order_by(RegistroVisita.data_entrada.desc()).all()
        
        # Estatísticas
        total_visitas = len(visitas)
        visitas_finalizadas = len([v for v in visitas if v.visita_finalizada])
        visitas_em_andamento = total_visitas - visitas_finalizadas
        
        # Duração média das visitas finalizadas
        duracoes = [v.calcular_duracao() for v in visitas if v.visita_finalizada and v.calcular_duracao()]
        duracao_media = sum(duracoes) / len(duracoes) if duracoes else 0
        
        # Visitas por criança
        visitas_por_crianca = {}
        for visita in visitas:
            nome_crianca = visita.crianca.nome_completo
            visitas_por_crianca[nome_crianca] = visitas_por_crianca.get(nome_crianca, 0) + 1
        
        # Visitas por responsável
        visitas_por_responsavel = {}
        for visita in visitas:
            nome_responsavel = visita.responsavel.nome_completo
            visitas_por_responsavel[nome_responsavel] = visitas_por_responsavel.get(nome_responsavel, 0) + 1
        
        relatorio = {
            'periodo': {
                'data_inicio': data_inicio,
                'data_fim': data_fim
            },
            'filtros': {
                'crianca_id': crianca_id,
                'responsavel_id': responsavel_id
            },
            'resumo': {
                'total_visitas': total_visitas,
                'visitas_finalizadas': visitas_finalizadas,
                'visitas_em_andamento': visitas_em_andamento,
                'duracao_media_minutos': round(duracao_media, 1)
            },
            'estatisticas': {
                'visitas_por_crianca': visitas_por_crianca,
                'visitas_por_responsavel': visitas_por_responsavel
            },
            'detalhes_visitas': [visita.to_dict() for visita in visitas]
        }
        
        log_audit_action('RELATORIO_GERADO', 'relatorios', None, {'tipo': 'visitas', 'periodo': f"{data_inicio} a {data_fim}"})
        
        if formato == 'csv':
            return gerar_csv_visitas(relatorio)
        
        return jsonify(relatorio), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar relatório de visitas: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/relatorios/auditoria', methods=['GET'])
@role_required('administrador')
def relatorio_auditoria():
    """Relatório de auditoria (apenas administradores)"""
    try:
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        user_id = request.args.get('user_id', type=int)
        acao = request.args.get('acao', '').strip()
        tabela = request.args.get('tabela', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        formato = request.args.get('formato', 'json').lower()
        
        if not data_inicio or not data_fim:
            return jsonify({'error': 'Data de início e fim são obrigatórias'}), 400
        
        try:
            data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
            data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except ValueError:
            return jsonify({'error': 'Formato de data inválido (YYYY-MM-DD)'}), 400
        
        # Base query
        query = AuditLog.query.filter(
            AuditLog.timestamp >= data_inicio_dt,
            AuditLog.timestamp <= data_fim_dt
        )
        
        # Filtros opcionais
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        
        if acao:
            query = query.filter(AuditLog.acao.ilike(f'%{acao}%'))
        
        if tabela:
            query = query.filter(AuditLog.tabela == tabela)
        
        # Paginação
        logs = query.order_by(AuditLog.timestamp.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        # Estatísticas
        total_logs = query.count()
        acoes_por_tipo = db.session.query(
            AuditLog.acao, func.count(AuditLog.id)
        ).filter(
            AuditLog.timestamp >= data_inicio_dt,
            AuditLog.timestamp <= data_fim_dt
        ).group_by(AuditLog.acao).all()
        
        usuarios_mais_ativos = db.session.query(
            AuditLog.user_id, func.count(AuditLog.id)
        ).filter(
            AuditLog.timestamp >= data_inicio_dt,
            AuditLog.timestamp <= data_fim_dt
        ).group_by(AuditLog.user_id).order_by(func.count(AuditLog.id).desc()).limit(10).all()
        
        relatorio = {
            'periodo': {
                'data_inicio': data_inicio,
                'data_fim': data_fim
            },
            'filtros': {
                'user_id': user_id,
                'acao': acao,
                'tabela': tabela
            },
            'resumo': {
                'total_logs': total_logs,
                'acoes_por_tipo': dict(acoes_por_tipo),
                'usuarios_mais_ativos': [
                    {'user_id': user_id, 'total_acoes': count} 
                    for user_id, count in usuarios_mais_ativos
                ]
            },
            'logs': [log.to_dict() for log in logs.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': logs.total,
                'pages': logs.pages,
                'has_next': logs.has_next,
                'has_prev': logs.has_prev
            }
        }
        
        log_audit_action('RELATORIO_GERADO', 'relatorios', None, {'tipo': 'auditoria', 'periodo': f"{data_inicio} a {data_fim}"})
        
        if formato == 'csv':
            return gerar_csv_auditoria(relatorio)
        
        return jsonify(relatorio), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar relatório de auditoria: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/alertas/criancas-permanencia-longa', methods=['GET'])
@login_required
def alertas_permanencia_longa():
    """Alerta de crianças com permanência longa"""
    try:
        dias_limite = request.args.get('dias', 730, type=int)  # 2 anos por padrão
        data_limite = datetime.now() - timedelta(days=dias_limite)
        
        criancas = Crianca.query.filter(
            Crianca.status == StatusCrianca.ATIVA,
            Crianca.data_criacao <= data_limite
        ).order_by(Crianca.data_criacao).all()
        
        alertas = []
        for crianca in criancas:
            dias_permanencia = (datetime.now() - crianca.data_criacao).days
            alertas.append({
                'crianca_id': crianca.id,
                'nome': crianca.nome_completo,
                'idade': crianca.calcular_idade(),
                'data_entrada': crianca.data_criacao.isoformat(),
                'dias_permanencia': dias_permanencia,
                'anos_permanencia': round(dias_permanencia / 365.25, 1)
            })
        
        return jsonify({
            'tipo': 'permanencia_longa',
            'criterio': f'Mais de {dias_limite} dias ({round(dias_limite/365.25, 1)} anos)',
            'total_criancas': len(alertas),
            'criancas': alertas
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar alerta de permanência: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/alertas/criancas-maioridade', methods=['GET'])
@login_required
def alertas_maioridade():
    """Alerta de crianças próximas da maioridade"""
    try:
        idade_limite = request.args.get('idade', 17, type=int)
        
        criancas_ativas = Crianca.query.filter_by(status=StatusCrianca.ATIVA).all()
        alertas = []
        
        for crianca in criancas_ativas:
            idade = crianca.calcular_idade()
            if idade and idade >= idade_limite:
                # Calcula quando fará 18 anos
                data_18_anos = crianca.data_nascimento.replace(year=crianca.data_nascimento.year + 18)
                dias_para_18 = (data_18_anos - date.today()).days
                
                alertas.append({
                    'crianca_id': crianca.id,
                    'nome': crianca.nome_completo,
                    'idade': idade,
                    'data_nascimento': crianca.data_nascimento.isoformat(),
                    'data_18_anos': data_18_anos.isoformat(),
                    'dias_para_maioridade': dias_para_18
                })
        
        # Ordena por proximidade da maioridade
        alertas.sort(key=lambda x: x['dias_para_maioridade'])
        
        return jsonify({
            'tipo': 'proximidade_maioridade',
            'criterio': f'Idade >= {idade_limite} anos',
            'total_criancas': len(alertas),
            'criancas': alertas
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar alerta de maioridade: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/alertas/movimentos-pendentes', methods=['GET'])
@login_required
def alertas_movimentos_pendentes():
    """Alerta de movimentos pendentes de confirmação"""
    try:
        movimentos = MovimentoCrianca.query.filter_by(confirmado=False).order_by(MovimentoCrianca.data_criacao).all()
        
        alertas = []
        for movimento in movimentos:
            dias_pendente = (datetime.now() - movimento.data_criacao).days
            alertas.append({
                'movimento_id': movimento.id,
                'crianca_id': movimento.crianca_id,
                'crianca_nome': movimento.crianca.nome_completo,
                'tipo': movimento.tipo.value,
                'data_movimento': movimento.data_movimento.isoformat(),
                'data_criacao': movimento.data_criacao.isoformat(),
                'dias_pendente': dias_pendente,
                'criado_por': movimento.criado_por.nome_completo if movimento.criado_por else None
            })
        
        return jsonify({
            'tipo': 'movimentos_pendentes',
            'total_movimentos': len(alertas),
            'movimentos': alertas
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar alerta de movimentos: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

@relatorios_bp.route('/alertas/responsaveis-pendentes', methods=['GET'])
@login_required
def alertas_responsaveis_pendentes():
    """Alerta de responsáveis pendentes de aprovação"""
    try:
        responsaveis = Responsavel.query.filter_by(status=StatusResponsavel.PENDENTE_APROVACAO).order_by(Responsavel.data_criacao).all()
        
        alertas = []
        for responsavel in responsaveis:
            dias_pendente = (datetime.now() - responsavel.data_criacao).days
            alertas.append({
                'responsavel_id': responsavel.id,
                'nome': responsavel.nome_completo,
                'tipo': responsavel.tipo.value,
                'data_criacao': responsavel.data_criacao.isoformat(),
                'dias_pendente': dias_pendente,
                'criado_por': responsavel.criado_por.nome_completo if responsavel.criado_por else None
            })
        
        return jsonify({
            'tipo': 'responsaveis_pendentes',
            'total_responsaveis': len(alertas),
            'responsaveis': alertas
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Erro ao gerar alerta de responsáveis: {str(e)}")
        return jsonify({'error': 'Erro interno do servidor'}), 500

def gerar_csv_criancas_periodo(relatorio):
    """Gera CSV do relatório de crianças por período"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Cabeçalho
    writer.writerow(['Tipo', 'Data', 'Criança', 'Motivo', 'Origem/Destino'])
    
    # Entradas
    for entrada in relatorio['entradas']['detalhes']:
        writer.writerow([
            'Entrada',
            entrada['data_movimento'],
            entrada['crianca_nome'],
            entrada['motivo_entrada'] or '',
            entrada['origem_destino'] or ''
        ])
    
    # Saídas
    for saida in relatorio['saidas']['detalhes']:
        writer.writerow([
            'Saída',
            saida['data_movimento'],
            saida['crianca_nome'],
            saida['motivo_saida'] or '',
            saida['origem_destino'] or ''
        ])
    
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=relatorio_criancas_periodo.csv'
    
    return response

def gerar_csv_demografico(relatorio):
    """Gera CSV do relatório demográfico"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Cabeçalho
    writer.writerow(['Nome', 'Idade', 'Sexo', 'Status', 'Data Entrada', 'Dias Permanência'])
    
    # Dados
    for crianca in relatorio['detalhes_criancas']:
        writer.writerow([
            crianca['nome'],
            crianca['idade'] or '',
            crianca['sexo'] or '',
            crianca['status'],
            crianca['data_entrada'],
            crianca['dias_permanencia']
        ])
    
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=relatorio_demografico.csv'
    
    return response

def gerar_csv_visitas(relatorio):
    """Gera CSV do relatório de visitas"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Cabeçalho
    writer.writerow(['Data Entrada', 'Data Saída', 'Criança', 'Responsável', 'Motivo', 'Duração (min)', 'Finalizada'])
    
    # Dados
    for visita in relatorio['detalhes_visitas']:
        writer.writerow([
            visita['data_entrada'],
            visita['data_saida'] or '',
            visita['crianca_nome'],
            visita['responsavel_nome'],
            visita['motivo_visita'] or '',
            visita['duracao_minutos'] or '',
            'Sim' if visita['visita_finalizada'] else 'Não'
        ])
    
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=relatorio_visitas.csv'
    
    return response

def gerar_csv_auditoria(relatorio):
    """Gera CSV do relatório de auditoria"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Cabeçalho
    writer.writerow(['Timestamp', 'Usuário', 'Ação', 'Tabela', 'Registro ID', 'IP'])
    
    # Dados
    for log in relatorio['logs']:
        writer.writerow([
            log['timestamp'],
            log['username'] or '',
            log['acao'],
            log['tabela'],
            log['registro_id'] or '',
            log['ip_address'] or ''
        ])
    
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=relatorio_auditoria.csv'
    
    return response

