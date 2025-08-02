// Sistema de Gestão de Orfanatos - Autenticação

async function handleLogin(event) {
    event.preventDefault();
    
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('login-error');
    
    // Limpa erros anteriores
    errorDiv.style.display = 'none';
    
    if (!username || !password) {
        showLoginError('Por favor, preencha todos os campos.');
        return;
    }
    
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                username: username,
                password: password
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // Login bem-sucedido
            app.currentUser = data.user;
            
            // Salva informações do usuário (não salvamos token pois usamos cookies de sessão)
            localStorage.setItem('user_info', JSON.stringify(data.user));
            
            // Atualiza interface
            updateUserInterface();
            
            // Redireciona para dashboard
            navigateToPage('dashboard');
            
            showAlert('Login realizado com sucesso!', 'success');
        } else {
            showLoginError(data.error || 'Erro ao fazer login');
        }
    } catch (error) {
        console.error('Erro no login:', error);
        showLoginError('Erro de conexão. Tente novamente.');
    }
}

function showLoginError(message) {
    const errorDiv = document.getElementById('login-error');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
}

async function changePassword(currentPassword, newPassword) {
    try {
        const response = await apiRequest('/auth/change-password', {
            method: 'POST',
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            })
        });
        
        if (response) {
            showAlert('Senha alterada com sucesso!', 'success');
            return true;
        }
    } catch (error) {
        showAlert('Erro ao alterar senha: ' + error.message, 'danger');
        return false;
    }
}

function showChangePasswordModal() {
    const modalHtml = `
        <div class="modal fade" id="changePasswordModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="bi bi-key me-2"></i>Alterar Senha
                        </h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form id="changePasswordForm">
                            <div class="mb-3">
                                <label for="currentPassword" class="form-label">Senha Atual</label>
                                <input type="password" class="form-control" id="currentPassword" required>
                            </div>
                            <div class="mb-3">
                                <label for="newPassword" class="form-label">Nova Senha</label>
                                <input type="password" class="form-control" id="newPassword" required>
                                <div class="form-text">
                                    A senha deve ter pelo menos 8 caracteres, incluindo maiúscula, minúscula, número e caractere especial.
                                </div>
                            </div>
                            <div class="mb-3">
                                <label for="confirmPassword" class="form-label">Confirmar Nova Senha</label>
                                <input type="password" class="form-control" id="confirmPassword" required>
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancelar</button>
                        <button type="button" class="btn btn-primary" onclick="handleChangePassword()">
                            <i class="bi bi-check-lg me-1"></i>Alterar Senha
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove modal anterior se existir
    const existingModal = document.getElementById('changePasswordModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Adiciona novo modal
    document.getElementById('modals-container').innerHTML = modalHtml;
    
    // Mostra modal
    const modal = new bootstrap.Modal(document.getElementById('changePasswordModal'));
    modal.show();
}

async function handleChangePassword() {
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    // Validações
    if (!currentPassword || !newPassword || !confirmPassword) {
        showAlert('Por favor, preencha todos os campos.', 'warning');
        return;
    }
    
    if (newPassword !== confirmPassword) {
        showAlert('A nova senha e a confirmação não coincidem.', 'warning');
        return;
    }
    
    if (newPassword.length < 8) {
        showAlert('A nova senha deve ter pelo menos 8 caracteres.', 'warning');
        return;
    }
    
    // Valida força da senha
    const hasUpper = /[A-Z]/.test(newPassword);
    const hasLower = /[a-z]/.test(newPassword);
    const hasNumber = /\d/.test(newPassword);
    const hasSpecial = /[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]/.test(newPassword);
    
    if (!hasUpper || !hasLower || !hasNumber || !hasSpecial) {
        showAlert('A senha deve conter pelo menos uma letra maiúscula, uma minúscula, um número e um caractere especial.', 'warning');
        return;
    }
    
    // Tenta alterar a senha
    const success = await changePassword(currentPassword, newPassword);
    
    if (success) {
        // Fecha modal
        const modal = bootstrap.Modal.getInstance(document.getElementById('changePasswordModal'));
        modal.hide();
        
        // Limpa formulário
        document.getElementById('changePasswordForm').reset();
    }
}

// Função para carregar página de perfil
function loadPerfilPage() {
    if (!app.currentUser) return;
    
    const content = `
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h2><i class="bi bi-person-circle me-2"></i>Meu Perfil</h2>
        </div>
        
        <div class="row">
            <div class="col-md-4">
                <div class="card">
                    <div class="card-body text-center">
                        <div class="profile-img-large mx-auto mb-3 bg-primary d-flex align-items-center justify-content-center">
                            <i class="bi bi-person-fill text-white" style="font-size: 3rem;"></i>
                        </div>
                        <h5>${app.currentUser.nome_completo}</h5>
                        <p class="text-muted">${getStatusLabel(app.currentUser.role)}</p>
                        <button class="btn btn-outline-primary" onclick="showChangePasswordModal()">
                            <i class="bi bi-key me-1"></i>Alterar Senha
                        </button>
                    </div>
                </div>
            </div>
            
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header">
                        <h5 class="card-title mb-0">Informações Pessoais</h5>
                    </div>
                    <div class="card-body">
                        <div class="row">
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Nome Completo</label>
                                <p class="form-control-plaintext">${app.currentUser.nome_completo}</p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Username</label>
                                <p class="form-control-plaintext">${app.currentUser.username}</p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Email</label>
                                <p class="form-control-plaintext">${app.currentUser.email}</p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Telefone</label>
                                <p class="form-control-plaintext">${app.currentUser.telefone || 'Não informado'}</p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Nível de Acesso</label>
                                <p class="form-control-plaintext">
                                    <span class="badge bg-primary">${getStatusLabel(app.currentUser.role)}</span>
                                </p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Status</label>
                                <p class="form-control-plaintext">
                                    <span class="badge ${app.currentUser.ativo ? 'bg-success' : 'bg-danger'}">
                                        ${app.currentUser.ativo ? 'Ativo' : 'Inativo'}
                                    </span>
                                </p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Data de Criação</label>
                                <p class="form-control-plaintext">${formatDateTime(app.currentUser.data_criacao)}</p>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label class="form-label fw-bold">Último Login</label>
                                <p class="form-control-plaintext">${formatDateTime(app.currentUser.ultimo_login) || 'Nunca'}</p>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="card mt-4">
                    <div class="card-header">
                        <h5 class="card-title mb-0">Permissões</h5>
                    </div>
                    <div class="card-body">
                        <div class="row">
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Visualizar Dashboard</span>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Visualizar Crianças</span>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Registrar Visitas</span>
                                </div>
                            </div>
                            ${app.currentUser.role !== 'assistente_social' ? `
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Gerenciar Crianças</span>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Gerenciar Movimentos</span>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Gerar Relatórios</span>
                                </div>
                            </div>
                            ` : ''}
                            ${app.currentUser.role === 'administrador' ? `
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Gerenciar Usuários</span>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="d-flex align-items-center mb-2">
                                    <i class="bi bi-check-circle-fill text-success me-2"></i>
                                    <span>Logs de Auditoria</span>
                                </div>
                            </div>
                            ` : ''}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    document.getElementById('dynamic-content').innerHTML = content;
}

// Exporta funções
window.handleLogin = handleLogin;
window.showChangePasswordModal = showChangePasswordModal;
window.handleChangePassword = handleChangePassword;
window.loadPerfilPage = loadPerfilPage;

