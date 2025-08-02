// Sistema de Gestão de Orfanatos - JavaScript Principal

// Estado global da aplicação
const app = {
    currentUser: null,
    currentPage: 'login',
    enums: {},
    apiBase: '/api'
};

// Inicialização da aplicação
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Verifica se há token de autenticação
    const token = localStorage.getItem('auth_token');
    if (token) {
        // Verifica se o token ainda é válido
        checkAuthStatus();
    } else {
        showPage('login');
    }
    
    // Configura event listeners
    setupEventListeners();
    
    // Carrega enums do sistema
    loadEnums();
}

function setupEventListeners() {
    // Navegação
    document.addEventListener('click', function(e) {
        const pageLink = e.target.closest('[data-page]');
        if (pageLink) {
            e.preventDefault();
            const page = pageLink.getAttribute('data-page');
            navigateToPage(page);
        }
    });
    
    // Formulário de login
    const loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }
    
    // Busca global
    document.addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 'k') {
            e.preventDefault();
            showGlobalSearch();
        }
    });
}

function navigateToPage(page) {
    if (!app.currentUser && page !== 'login') {
        showPage('login');
        return;
    }
    
    // Atualiza navegação ativa
    updateActiveNavigation(page);
    
    // Carrega página
    switch (page) {
        case 'dashboard':
            showPage('dashboard');
            loadDashboard();
            break;
        case 'criancas':
            showPage('criancas');
            loadCriancas();
            break;
        case 'movimentos':
            showPage('dynamic-content');
            loadMovimentosPage();
            break;
        case 'responsaveis':
            showPage('dynamic-content');
            loadResponsaveisPage();
            break;
        case 'visitas':
            showPage('dynamic-content');
            loadVisitasPage();
            break;
        case 'relatorios-periodo':
            showPage('dynamic-content');
            loadRelatoriosPeriodoPage();
            break;
        case 'relatorios-demografico':
            showPage('dynamic-content');
            loadRelatoriosDemograficoPage();
            break;
        case 'relatorios-visitas':
            showPage('dynamic-content');
            loadRelatoriosVisitasPage();
            break;
        case 'alertas':
            showPage('dynamic-content');
            loadAlertasPage();
            break;
        case 'usuarios':
            showPage('dynamic-content');
            loadUsuariosPage();
            break;
        case 'perfil':
            showPage('dynamic-content');
            loadPerfilPage();
            break;
        default:
            showPage('dashboard');
            loadDashboard();
    }
    
    app.currentPage = page;
}

function showPage(pageId) {
    // Esconde todas as páginas
    const pages = document.querySelectorAll('.page-content');
    pages.forEach(page => page.style.display = 'none');
    
    // Mostra página específica
    const targetPage = document.getElementById(pageId + '-page') || document.getElementById(pageId);
    if (targetPage) {
        targetPage.style.display = 'block';
    }
}

function updateActiveNavigation(page) {
    // Remove classe active de todos os links
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => link.classList.remove('active'));
    
    // Adiciona classe active ao link atual
    const activeLink = document.querySelector(`[data-page="${page}"]`);
    if (activeLink) {
        activeLink.classList.add('active');
    }
}

// Funções de API
async function apiRequest(endpoint, options = {}) {
    const url = app.apiBase + endpoint;
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    // Adiciona token de autenticação se disponível
    const token = localStorage.getItem('auth_token');
    if (token) {
        defaultOptions.headers['Authorization'] = `Bearer ${token}`;
    }
    
    const finalOptions = { ...defaultOptions, ...options };
    
    try {
        showLoading();
        const response = await fetch(url, finalOptions);
        
        if (response.status === 401) {
            // Token expirado ou inválido
            logout();
            return null;
        }
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Erro na requisição');
        }
        
        return data;
    } catch (error) {
        console.error('Erro na API:', error);
        showAlert('Erro: ' + error.message, 'danger');
        throw error;
    } finally {
        hideLoading();
    }
}

async function checkAuthStatus() {
    try {
        const response = await apiRequest('/auth/me');
        if (response && response.user) {
            app.currentUser = response.user;
            updateUserInterface();
            navigateToPage('dashboard');
        } else {
            logout();
        }
    } catch (error) {
        logout();
    }
}

function updateUserInterface() {
    if (app.currentUser) {
        // Atualiza nome do usuário
        const userNameElement = document.getElementById('user-name');
        if (userNameElement) {
            userNameElement.textContent = app.currentUser.nome_completo;
        }
        
        // Mostra/esconde menus baseado no nível de acesso
        const menuUsuarios = document.getElementById('menu-usuarios');
        if (menuUsuarios && (app.currentUser.role === 'administrador' || app.currentUser.role === 'gestor')) {
            menuUsuarios.style.display = 'block';
        }
        
        // Esconde página de login
        document.getElementById('login-page').style.display = 'none';
    }
}

async function loadEnums() {
    try {
        const response = await apiRequest('/enums');
        if (response) {
            app.enums = response;
            populateEnumSelects();
        }
    } catch (error) {
        console.error('Erro ao carregar enums:', error);
    }
}

function populateEnumSelects() {
    // Popula select de status de crianças
    const statusSelect = document.getElementById('filter-status');
    if (statusSelect && app.enums.status_crianca) {
        statusSelect.innerHTML = '<option value="">Todos os Status</option>';
        app.enums.status_crianca.forEach(status => {
            const option = document.createElement('option');
            option.value = status.value;
            option.textContent = status.label;
            statusSelect.appendChild(option);
        });
    }
}

// Funções de UI
function showLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.style.display = 'flex';
    }
}

function hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

function showAlert(message, type = 'info', duration = 5000) {
    const alertContainer = document.createElement('div');
    alertContainer.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    alertContainer.style.cssText = 'top: 90px; right: 20px; z-index: 1050; min-width: 300px;';
    
    alertContainer.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alertContainer);
    
    // Remove automaticamente após o tempo especificado
    setTimeout(() => {
        if (alertContainer.parentNode) {
            alertContainer.remove();
        }
    }, duration);
}

function showConfirm(message, callback) {
    const confirmed = confirm(message);
    if (confirmed && callback) {
        callback();
    }
}

function formatDate(dateString) {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleDateString('pt-BR');
}

function formatDateTime(dateString) {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleString('pt-BR');
}

function formatCurrency(value) {
    if (!value) return 'R$ 0,00';
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(value);
}

function calculateAge(birthDate) {
    if (!birthDate) return null;
    const today = new Date();
    const birth = new Date(birthDate);
    let age = today.getFullYear() - birth.getFullYear();
    const monthDiff = today.getMonth() - birth.getMonth();
    
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
        age--;
    }
    
    return age;
}

function getStatusBadgeClass(status) {
    const statusClasses = {
        'ativa': 'status-ativa',
        'aguardando_adocao': 'status-aguardando-adocao',
        'em_processo_adocao': 'status-em-processo-adocao',
        'reintegrada': 'status-reintegrada',
        'transferida': 'status-transferida'
    };
    
    return statusClasses[status] || 'bg-secondary';
}

function getStatusLabel(status) {
    const statusLabels = {
        'ativa': 'Ativa',
        'aguardando_adocao': 'Aguardando Adoção',
        'em_processo_adocao': 'Em Processo de Adoção',
        'reintegrada': 'Reintegrada',
        'transferida': 'Transferida'
    };
    
    return statusLabels[status] || status;
}

// Funções de paginação
function createPagination(pagination, containerId, loadFunction) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    container.innerHTML = '';
    
    if (pagination.pages <= 1) return;
    
    // Botão anterior
    if (pagination.has_prev) {
        const prevButton = createPaginationButton(pagination.page - 1, '‹ Anterior', loadFunction);
        container.appendChild(prevButton);
    }
    
    // Números das páginas
    const startPage = Math.max(1, pagination.page - 2);
    const endPage = Math.min(pagination.pages, pagination.page + 2);
    
    if (startPage > 1) {
        container.appendChild(createPaginationButton(1, '1', loadFunction));
        if (startPage > 2) {
            const ellipsis = document.createElement('li');
            ellipsis.className = 'page-item disabled';
            ellipsis.innerHTML = '<span class="page-link">...</span>';
            container.appendChild(ellipsis);
        }
    }
    
    for (let i = startPage; i <= endPage; i++) {
        const button = createPaginationButton(i, i.toString(), loadFunction);
        if (i === pagination.page) {
            button.classList.add('active');
        }
        container.appendChild(button);
    }
    
    if (endPage < pagination.pages) {
        if (endPage < pagination.pages - 1) {
            const ellipsis = document.createElement('li');
            ellipsis.className = 'page-item disabled';
            ellipsis.innerHTML = '<span class="page-link">...</span>';
            container.appendChild(ellipsis);
        }
        container.appendChild(createPaginationButton(pagination.pages, pagination.pages.toString(), loadFunction));
    }
    
    // Botão próximo
    if (pagination.has_next) {
        const nextButton = createPaginationButton(pagination.page + 1, 'Próximo ›', loadFunction);
        container.appendChild(nextButton);
    }
}

function createPaginationButton(page, text, loadFunction) {
    const li = document.createElement('li');
    li.className = 'page-item';
    
    const a = document.createElement('a');
    a.className = 'page-link';
    a.href = '#';
    a.textContent = text;
    a.onclick = (e) => {
        e.preventDefault();
        loadFunction(page);
    };
    
    li.appendChild(a);
    return li;
}

// Função de busca global
function showGlobalSearch() {
    // Implementar modal de busca global
    console.log('Busca global não implementada ainda');
}

// Função de logout
function logout() {
    localStorage.removeItem('auth_token');
    app.currentUser = null;
    app.currentPage = 'login';
    showPage('login');
    
    // Limpa interface
    const userNameElement = document.getElementById('user-name');
    if (userNameElement) {
        userNameElement.textContent = 'Usuário';
    }
    
    // Esconde menus administrativos
    const menuUsuarios = document.getElementById('menu-usuarios');
    if (menuUsuarios) {
        menuUsuarios.style.display = 'none';
    }
}

// Exporta funções globais
window.app = app;
window.navigateToPage = navigateToPage;
window.logout = logout;
window.showAlert = showAlert;
window.showConfirm = showConfirm;
window.apiRequest = apiRequest;

