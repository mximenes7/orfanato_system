// Sistema de Gestão de Orfanatos - Dashboard

let dashboardCharts = {};

async function loadDashboard() {
    try {
        // Carrega estatísticas gerais
        await loadDashboardStats();
        
        // Carrega dados demográficos
        await loadDemographicData();
        
        // Carrega alertas
        await loadDashboardAlerts();
        
    } catch (error) {
        console.error('Erro ao carregar dashboard:', error);
        showAlert('Erro ao carregar dados do dashboard', 'danger');
    }
}

async function loadDashboardStats() {
    try {
        // Carrega estatísticas de crianças
        const criancasResponse = await apiRequest('/criancas?per_page=1');
        const totalCriancas = criancasResponse?.pagination?.total || 0;
        
        // Carrega estatísticas de movimentos do mês atual
        const currentMonth = new Date();
        const firstDay = new Date(currentMonth.getFullYear(), currentMonth.getMonth(), 1);
        const lastDay = new Date(currentMonth.getFullYear(), currentMonth.getMonth() + 1, 0);
        
        const movimentosResponse = await apiRequest(
            `/relatorios/criancas-periodo?data_inicio=${firstDay.toISOString().split('T')[0]}&data_fim=${lastDay.toISOString().split('T')[0]}`
        );
        
        const entradas = movimentosResponse?.resumo?.total_entradas || 0;
        const saidas = movimentosResponse?.resumo?.total_saidas || 0;
        
        // Carrega visitas em andamento
        const visitasResponse = await apiRequest('/visitas?em_andamento=true&per_page=1');
        const visitasAndamento = visitasResponse?.pagination?.total || 0;
        
        // Carrega alertas de permanência longa
        const alertasResponse = await apiRequest('/alertas/criancas-permanencia-longa');
        const permanenciaLonga = alertasResponse?.total_criancas || 0;
        
        // Renderiza cards de estatísticas
        renderStatsCards({
            totalCriancas,
            entradas,
            saidas,
            visitasAndamento,
            permanenciaLonga
        });
        
    } catch (error) {
        console.error('Erro ao carregar estatísticas:', error);
    }
}

function renderStatsCards(stats) {
    const container = document.getElementById('stats-cards');
    if (!container) return;
    
    container.innerHTML = `
        <div class="col-md-3 col-sm-6">
            <div class="stats-card">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <div class="stats-number">${stats.totalCriancas}</div>
                        <div class="stats-label">Crianças Ativas</div>
                    </div>
                    <div class="stats-icon">
                        <i class="bi bi-people-fill"></i>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="col-md-3 col-sm-6">
            <div class="stats-card success">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <div class="stats-number">${stats.entradas}</div>
                        <div class="stats-label">Entradas este Mês</div>
                    </div>
                    <div class="stats-icon">
                        <i class="bi bi-arrow-down-circle-fill"></i>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="col-md-3 col-sm-6">
            <div class="stats-card info">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <div class="stats-number">${stats.saidas}</div>
                        <div class="stats-label">Saídas este Mês</div>
                    </div>
                    <div class="stats-icon">
                        <i class="bi bi-arrow-up-circle-fill"></i>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="col-md-3 col-sm-6">
            <div class="stats-card ${stats.permanenciaLonga > 0 ? 'warning' : 'success'}">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <div class="stats-number">${stats.permanenciaLonga}</div>
                        <div class="stats-label">Permanência Longa</div>
                    </div>
                    <div class="stats-icon">
                        <i class="bi bi-clock-fill"></i>
                    </div>
                </div>
            </div>
        </div>
    `;
}

async function loadDemographicData() {
    try {
        const response = await apiRequest('/relatorios/criancas-demografico');
        if (!response) return;
        
        // Gráfico por sexo
        renderSexChart(response.por_sexo);
        
        // Gráfico por faixa etária
        renderAgeChart(response.por_faixa_etaria);
        
    } catch (error) {
        console.error('Erro ao carregar dados demográficos:', error);
    }
}

function renderSexChart(data) {
    const ctx = document.getElementById('sexo-chart');
    if (!ctx) return;
    
    // Destroi gráfico anterior se existir
    if (dashboardCharts.sexChart) {
        dashboardCharts.sexChart.destroy();
    }
    
    const chartData = {
        labels: ['Masculino', 'Feminino', 'Não Informado'],
        datasets: [{
            data: [data.M || 0, data.F || 0, data['Não informado'] || 0],
            backgroundColor: [
                '#0d6efd',
                '#dc3545',
                '#6c757d'
            ],
            borderWidth: 0
        }]
    };
    
    dashboardCharts.sexChart = new Chart(ctx, {
        type: 'doughnut',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

function renderAgeChart(data) {
    const ctx = document.getElementById('idade-chart');
    if (!ctx) return;
    
    // Destroi gráfico anterior se existir
    if (dashboardCharts.ageChart) {
        dashboardCharts.ageChart.destroy();
    }
    
    const labels = Object.keys(data);
    const values = Object.values(data);
    
    const chartData = {
        labels: labels,
        datasets: [{
            label: 'Quantidade',
            data: values,
            backgroundColor: [
                '#198754',
                '#0dcaf0',
                '#ffc107',
                '#fd7e14',
                '#dc3545',
                '#6c757d'
            ],
            borderWidth: 0
        }]
    };
    
    dashboardCharts.ageChart = new Chart(ctx, {
        type: 'bar',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

async function loadDashboardAlerts() {
    const container = document.getElementById('alertas-dashboard');
    if (!container) return;
    
    try {
        // Carrega diferentes tipos de alertas
        const [permanenciaLonga, maioridade, movimentosPendentes, responsaveisPendentes] = await Promise.all([
            apiRequest('/alertas/criancas-permanencia-longa?dias=730'),
            apiRequest('/alertas/criancas-maioridade'),
            apiRequest('/alertas/movimentos-pendentes'),
            apiRequest('/alertas/responsaveis-pendentes')
        ]);
        
        let alertsHtml = '';
        
        // Alerta de permanência longa
        if (permanenciaLonga?.total_criancas > 0) {
            alertsHtml += `
                <div class="alert alert-warning d-flex align-items-center" role="alert">
                    <i class="bi bi-clock-fill me-2"></i>
                    <div>
                        <strong>${permanenciaLonga.total_criancas}</strong> criança(s) com permanência superior a 2 anos.
                        <a href="#alertas" data-page="alertas" class="alert-link ms-2">Ver detalhes</a>
                    </div>
                </div>
            `;
        }
        
        // Alerta de maioridade
        if (maioridade?.total_criancas > 0) {
            alertsHtml += `
                <div class="alert alert-info d-flex align-items-center" role="alert">
                    <i class="bi bi-calendar-event me-2"></i>
                    <div>
                        <strong>${maioridade.total_criancas}</strong> criança(s) próxima(s) da maioridade.
                        <a href="#alertas" data-page="alertas" class="alert-link ms-2">Ver detalhes</a>
                    </div>
                </div>
            `;
        }
        
        // Alerta de movimentos pendentes
        if (movimentosPendentes?.total_movimentos > 0) {
            alertsHtml += `
                <div class="alert alert-warning d-flex align-items-center" role="alert">
                    <i class="bi bi-exclamation-triangle-fill me-2"></i>
                    <div>
                        <strong>${movimentosPendentes.total_movimentos}</strong> movimento(s) pendente(s) de confirmação.
                        <a href="#movimentos" data-page="movimentos" class="alert-link ms-2">Ver detalhes</a>
                    </div>
                </div>
            `;
        }
        
        // Alerta de responsáveis pendentes
        if (responsaveisPendentes?.total_responsaveis > 0) {
            alertsHtml += `
                <div class="alert alert-info d-flex align-items-center" role="alert">
                    <i class="bi bi-person-plus-fill me-2"></i>
                    <div>
                        <strong>${responsaveisPendentes.total_responsaveis}</strong> responsável(is) pendente(s) de aprovação.
                        <a href="#responsaveis" data-page="responsaveis" class="alert-link ms-2">Ver detalhes</a>
                    </div>
                </div>
            `;
        }
        
        if (alertsHtml === '') {
            alertsHtml = `
                <div class="alert alert-success d-flex align-items-center" role="alert">
                    <i class="bi bi-check-circle-fill me-2"></i>
                    <div>Nenhum alerta importante no momento. Tudo funcionando normalmente!</div>
                </div>
            `;
        }
        
        container.innerHTML = alertsHtml;
        
    } catch (error) {
        console.error('Erro ao carregar alertas:', error);
        container.innerHTML = `
            <div class="alert alert-danger" role="alert">
                <i class="bi bi-exclamation-triangle-fill me-2"></i>
                Erro ao carregar alertas.
            </div>
        `;
    }
}

// Função para carregar página de alertas
async function loadAlertasPage() {
    const content = `
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h2><i class="bi bi-exclamation-triangle-fill me-2"></i>Alertas do Sistema</h2>
            <button class="btn btn-outline-primary" onclick="loadAlertasPage()">
                <i class="bi bi-arrow-clockwise me-1"></i>Atualizar
            </button>
        </div>
        
        <div id="alertas-content">
            <div class="text-center">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Carregando...</span>
                </div>
            </div>
        </div>
    `;
    
    document.getElementById('dynamic-content').innerHTML = content;
    
    try {
        // Carrega todos os alertas
        const [permanenciaLonga, maioridade, movimentosPendentes, responsaveisPendentes] = await Promise.all([
            apiRequest('/alertas/criancas-permanencia-longa'),
            apiRequest('/alertas/criancas-maioridade'),
            apiRequest('/alertas/movimentos-pendentes'),
            apiRequest('/alertas/responsaveis-pendentes')
        ]);
        
        let alertsContent = '';
        
        // Permanência longa
        if (permanenciaLonga?.total_criancas > 0) {
            alertsContent += `
                <div class="card mb-4">
                    <div class="card-header bg-warning">
                        <h5 class="card-title mb-0">
                            <i class="bi bi-clock-fill me-2"></i>
                            Crianças com Permanência Longa (${permanenciaLonga.total_criancas})
                        </h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Nome</th>
                                        <th>Idade</th>
                                        <th>Data Entrada</th>
                                        <th>Permanência</th>
                                        <th>Ações</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${permanenciaLonga.criancas.map(crianca => `
                                        <tr>
                                            <td>${crianca.nome}</td>
                                            <td>${crianca.idade || 'N/A'} anos</td>
                                            <td>${formatDate(crianca.data_entrada)}</td>
                                            <td>
                                                <span class="badge bg-warning">
                                                    ${crianca.anos_permanencia} anos
                                                </span>
                                            </td>
                                            <td>
                                                <button class="btn btn-sm btn-outline-primary" onclick="navigateToPage('criancas')">
                                                    <i class="bi bi-eye"></i>
                                                </button>
                                            </td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
        }
        
        // Maioridade
        if (maioridade?.total_criancas > 0) {
            alertsContent += `
                <div class="card mb-4">
                    <div class="card-header bg-info">
                        <h5 class="card-title mb-0">
                            <i class="bi bi-calendar-event me-2"></i>
                            Crianças Próximas da Maioridade (${maioridade.total_criancas})
                        </h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Nome</th>
                                        <th>Idade Atual</th>
                                        <th>Data Nascimento</th>
                                        <th>Dias para 18 anos</th>
                                        <th>Ações</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${maioridade.criancas.map(crianca => `
                                        <tr>
                                            <td>${crianca.nome}</td>
                                            <td>${crianca.idade} anos</td>
                                            <td>${formatDate(crianca.data_nascimento)}</td>
                                            <td>
                                                <span class="badge ${crianca.dias_para_maioridade <= 90 ? 'bg-danger' : 'bg-warning'}">
                                                    ${crianca.dias_para_maioridade} dias
                                                </span>
                                            </td>
                                            <td>
                                                <button class="btn btn-sm btn-outline-primary" onclick="navigateToPage('criancas')">
                                                    <i class="bi bi-eye"></i>
                                                </button>
                                            </td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
        }
        
        // Movimentos pendentes
        if (movimentosPendentes?.total_movimentos > 0) {
            alertsContent += `
                <div class="card mb-4">
                    <div class="card-header bg-warning">
                        <h5 class="card-title mb-0">
                            <i class="bi bi-exclamation-triangle-fill me-2"></i>
                            Movimentos Pendentes de Confirmação (${movimentosPendentes.total_movimentos})
                        </h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Criança</th>
                                        <th>Tipo</th>
                                        <th>Data Movimento</th>
                                        <th>Dias Pendente</th>
                                        <th>Criado Por</th>
                                        <th>Ações</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${movimentosPendentes.movimentos.map(movimento => `
                                        <tr>
                                            <td>${movimento.crianca_nome}</td>
                                            <td>
                                                <span class="badge ${movimento.tipo === 'entrada' ? 'bg-success' : 'bg-info'}">
                                                    ${movimento.tipo}
                                                </span>
                                            </td>
                                            <td>${formatDateTime(movimento.data_movimento)}</td>
                                            <td>
                                                <span class="badge ${movimento.dias_pendente > 7 ? 'bg-danger' : 'bg-warning'}">
                                                    ${movimento.dias_pendente} dias
                                                </span>
                                            </td>
                                            <td>${movimento.criado_por || 'N/A'}</td>
                                            <td>
                                                <button class="btn btn-sm btn-outline-primary" onclick="navigateToPage('movimentos')">
                                                    <i class="bi bi-eye"></i>
                                                </button>
                                            </td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
        }
        
        // Responsáveis pendentes
        if (responsaveisPendentes?.total_responsaveis > 0) {
            alertsContent += `
                <div class="card mb-4">
                    <div class="card-header bg-info">
                        <h5 class="card-title mb-0">
                            <i class="bi bi-person-plus-fill me-2"></i>
                            Responsáveis Pendentes de Aprovação (${responsaveisPendentes.total_responsaveis})
                        </h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Nome</th>
                                        <th>Tipo</th>
                                        <th>Data Cadastro</th>
                                        <th>Dias Pendente</th>
                                        <th>Criado Por</th>
                                        <th>Ações</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${responsaveisPendentes.responsaveis.map(responsavel => `
                                        <tr>
                                            <td>${responsavel.nome}</td>
                                            <td>
                                                <span class="badge bg-secondary">
                                                    ${responsavel.tipo}
                                                </span>
                                            </td>
                                            <td>${formatDateTime(responsavel.data_criacao)}</td>
                                            <td>
                                                <span class="badge ${responsavel.dias_pendente > 7 ? 'bg-danger' : 'bg-warning'}">
                                                    ${responsavel.dias_pendente} dias
                                                </span>
                                            </td>
                                            <td>${responsavel.criado_por || 'N/A'}</td>
                                            <td>
                                                <button class="btn btn-sm btn-outline-primary" onclick="navigateToPage('responsaveis')">
                                                    <i class="bi bi-eye"></i>
                                                </button>
                                            </td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
        }
        
        if (alertsContent === '') {
            alertsContent = `
                <div class="card">
                    <div class="card-body text-center py-5">
                        <i class="bi bi-check-circle-fill text-success" style="font-size: 4rem;"></i>
                        <h4 class="mt-3">Nenhum Alerta</h4>
                        <p class="text-muted">Não há alertas importantes no momento. Tudo funcionando normalmente!</p>
                    </div>
                </div>
            `;
        }
        
        document.getElementById('alertas-content').innerHTML = alertsContent;
        
    } catch (error) {
        console.error('Erro ao carregar alertas:', error);
        document.getElementById('alertas-content').innerHTML = `
            <div class="alert alert-danger" role="alert">
                <i class="bi bi-exclamation-triangle-fill me-2"></i>
                Erro ao carregar alertas.
            </div>
        `;
    }
}

// Exporta funções
window.loadDashboard = loadDashboard;
window.loadAlertasPage = loadAlertasPage;

