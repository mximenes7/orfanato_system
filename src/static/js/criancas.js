// Sistema de Gestão de Orfanatos - Gestão de Crianças

let currentCriancasPage = 1;
let criancasFilters = {};

async function loadCriancas(page = 1) {
    currentCriancasPage = page;
    
    try {
        // Coleta filtros
        const search = document.getElementById('search-criancas')?.value.trim() || '';
        const status = document.getElementById('filter-status')?.value || '';
        const sexo = document.getElementById('filter-sexo')?.value || '';
        const idadeMin = document.getElementById('filter-idade-min')?.value || '';
        const idadeMax = document.getElementById('filter-idade-max')?.value || '';
        
        criancasFilters = { search, status, sexo, idadeMin, idadeMax };
        
        // Monta parâmetros da query
        const params = new URLSearchParams({
            page: page.toString(),
            per_page: '20'
        });
        
        if (search) params.append('search', search);
        if (status) params.append('status', status);
        if (sexo) params.append('sexo', sexo);
        if (idadeMin) params.append('idade_min', idadeMin);
        if (idadeMax) params.append('idade_max', idadeMax);
        
        const response = await apiRequest(`/criancas?${params.toString()}`);
        
        if (response) {
            renderCriancasTable(response.criancas);
            createPagination(response.pagination, 'criancas-pagination', loadCriancas);
        }
        
    } catch (error) {
        console.error('Erro ao carregar crianças:', error);
        showAlert('Erro ao carregar lista de crianças', 'danger');
    }
}

function renderCriancasTable(criancas) {
    const tbody = document.getElementById('criancas-table-body');
    if (!tbody) return;
    
    if (criancas.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center py-4">
                    <i class="bi bi-search text-muted" style="font-size: 2rem;"></i>
                    <p class="text-muted mt-2">Nenhuma criança encontrada</p>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = criancas.map(crianca => `
        <tr>
            <td>
                <div class="profile-img bg-primary d-flex align-items-center justify-content-center">
                    ${crianca.foto_url ? 
                        `<img src="${crianca.foto_url}" alt="Foto" class="profile-img">` :
                        `<i class="bi bi-person-fill text-white"></i>`
                    }
                </div>
            </td>
            <td>
                <div>
                    <strong>${crianca.nome_completo}</strong>
                    ${crianca.nome_social ? `<br><small class="text-muted">Nome social: ${crianca.nome_social}</small>` : ''}
                </div>
            </td>
            <td>${crianca.idade || 'N/A'}</td>
            <td>${crianca.sexo === 'M' ? 'Masculino' : crianca.sexo === 'F' ? 'Feminino' : 'N/A'}</td>
            <td>
                <span class="status-badge ${getStatusBadgeClass(crianca.status)}">
                    ${getStatusLabel(crianca.status)}
                </span>
            </td>
            <td>${formatDate(crianca.data_criacao)}</td>
            <td>
                <div class="btn-group" role="group">
                    <button class="btn btn-sm btn-outline-primary" onclick="viewCrianca(${crianca.id})" title="Visualizar">
                        <i class="bi bi-eye"></i>
                    </button>
                    ${app.currentUser?.role !== 'assistente_social' ? `
                        <button class="btn btn-sm btn-outline-warning" onclick="editCrianca(${crianca.id})" title="Editar">
                            <i class="bi bi-pencil"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-info" onclick="showMovimentosModal(${crianca.id})" title="Movimentos">
                            <i class="bi bi-arrow-left-right"></i>
                        </button>
                    ` : ''}
                </div>
            </td>
        </tr>
    `).join('');
}

function showCriancaModal(criancaId = null) {
    const isEdit = criancaId !== null;
    const modalTitle = isEdit ? 'Editar Criança' : 'Nova Criança';
    
    const modalHtml = `
        <div class="modal fade" id="criancaModal" tabindex="-1" data-bs-backdrop="static">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="bi bi-person-plus me-2"></i>${modalTitle}
                        </h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form id="criancaForm" enctype="multipart/form-data">
                            <div class="row">
                                <!-- Informações Básicas -->
                                <div class="col-12">
                                    <h6 class="border-bottom pb-2 mb-3">Informações Básicas</h6>
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="nome_completo" class="form-label">Nome Completo *</label>
                                    <input type="text" class="form-control" id="nome_completo" required>
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="nome_social" class="form-label">Nome Social</label>
                                    <input type="text" class="form-control" id="nome_social">
                                </div>
                                
                                <div class="col-md-4 mb-3">
                                    <label for="data_nascimento" class="form-label">Data de Nascimento</label>
                                    <input type="date" class="form-control" id="data_nascimento">
                                </div>
                                
                                <div class="col-md-4 mb-3">
                                    <label for="sexo" class="form-label">Sexo</label>
                                    <select class="form-select" id="sexo">
                                        <option value="">Selecione</option>
                                        <option value="M">Masculino</option>
                                        <option value="F">Feminino</option>
                                    </select>
                                </div>
                                
                                <div class="col-md-4 mb-3">
                                    <label for="status" class="form-label">Status *</label>
                                    <select class="form-select" id="status" required>
                                        <option value="">Selecione</option>
                                        <option value="ativa">Ativa</option>
                                        <option value="aguardando_adocao">Aguardando Adoção</option>
                                        <option value="em_processo_adocao">Em Processo de Adoção</option>
                                        <option value="reintegrada">Reintegrada</option>
                                        <option value="transferida">Transferida</option>
                                    </select>
                                </div>
                                
                                <!-- Documentos -->
                                <div class="col-12">
                                    <h6 class="border-bottom pb-2 mb-3 mt-3">Documentos</h6>
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="cpf" class="form-label">CPF</label>
                                    <input type="text" class="form-control" id="cpf" placeholder="000.000.000-00">
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="rg" class="form-label">RG</label>
                                    <input type="text" class="form-control" id="rg">
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="certidao_nascimento" class="form-label">Certidão de Nascimento</label>
                                    <input type="text" class="form-control" id="certidao_nascimento">
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="nis" class="form-label">NIS</label>
                                    <input type="text" class="form-control" id="nis">
                                </div>
                                
                                <!-- Informações Adicionais -->
                                <div class="col-12">
                                    <h6 class="border-bottom pb-2 mb-3 mt-3">Informações Adicionais</h6>
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="cor_raca" class="form-label">Cor/Raça</label>
                                    <select class="form-select" id="cor_raca">
                                        <option value="">Selecione</option>
                                        <option value="branca">Branca</option>
                                        <option value="preta">Preta</option>
                                        <option value="parda">Parda</option>
                                        <option value="amarela">Amarela</option>
                                        <option value="indigena">Indígena</option>
                                    </select>
                                </div>
                                
                                <div class="col-md-6 mb-3">
                                    <label for="escolaridade" class="form-label">Escolaridade</label>
                                    <input type="text" class="form-control" id="escolaridade">
                                </div>
                                
                                <div class="col-12 mb-3">
                                    <label for="historico_medico" class="form-label">Histórico Médico</label>
                                    <textarea class="form-control" id="historico_medico" rows="3"></textarea>
                                </div>
                                
                                <div class="col-12 mb-3">
                                    <label for="historico_educacional" class="form-label">Histórico Educacional</label>
                                    <textarea class="form-control" id="historico_educacional" rows="3"></textarea>
                                </div>
                                
                                <div class="col-12 mb-3">
                                    <label for="observacoes" class="form-label">Observações</label>
                                    <textarea class="form-control" id="observacoes" rows="3"></textarea>
                                </div>
                                
                                <!-- Upload de Foto -->
                                <div class="col-12">
                                    <h6 class="border-bottom pb-2 mb-3 mt-3">Foto</h6>
                                </div>
                                
                                <div class="col-12 mb-3">
                                    <label for="foto" class="form-label">Foto da Criança</label>
                                    <input type="file" class="form-control" id="foto" accept="image/*">
                                    <div class="form-text">Formatos aceitos: JPG, PNG. Tamanho máximo: 5MB</div>
                                </div>
                            </div>
                        </form>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancelar</button>
                        <button type="button" class="btn btn-primary" onclick="saveCrianca(${criancaId})">
                            <i class="bi bi-check-lg me-1"></i>${isEdit ? 'Atualizar' : 'Salvar'}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove modal anterior se existir
    const existingModal = document.getElementById('criancaModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Adiciona novo modal
    document.getElementById('modals-container').innerHTML = modalHtml;
    
    // Se for edição, carrega dados da criança
    if (isEdit) {
        loadCriancaData(criancaId);
    }
    
    // Mostra modal
    const modal = new bootstrap.Modal(document.getElementById('criancaModal'));
    modal.show();
}

async function loadCriancaData(criancaId) {
    try {
        const response = await apiRequest(`/criancas/${criancaId}`);
        if (response && response.crianca) {
            const crianca = response.crianca;
            
            // Preenche formulário
            document.getElementById('nome_completo').value = crianca.nome_completo || '';
            document.getElementById('nome_social').value = crianca.nome_social || '';
            document.getElementById('data_nascimento').value = crianca.data_nascimento || '';
            document.getElementById('sexo').value = crianca.sexo || '';
            document.getElementById('status').value = crianca.status || '';
            document.getElementById('cpf').value = crianca.cpf || '';
            document.getElementById('rg').value = crianca.rg || '';
            document.getElementById('certidao_nascimento').value = crianca.certidao_nascimento || '';
            document.getElementById('nis').value = crianca.nis || '';
            document.getElementById('cor_raca').value = crianca.cor_raca || '';
            document.getElementById('escolaridade').value = crianca.escolaridade || '';
            document.getElementById('historico_medico').value = crianca.historico_medico || '';
            document.getElementById('historico_educacional').value = crianca.historico_educacional || '';
            document.getElementById('observacoes').value = crianca.observacoes || '';
        }
    } catch (error) {
        console.error('Erro ao carregar dados da criança:', error);
        showAlert('Erro ao carregar dados da criança', 'danger');
    }
}

async function saveCrianca(criancaId = null) {
    const form = document.getElementById('criancaForm');
    const formData = new FormData();
    
    // Coleta dados do formulário
    const fields = [
        'nome_completo', 'nome_social', 'data_nascimento', 'sexo', 'status',
        'cpf', 'rg', 'certidao_nascimento', 'nis', 'cor_raca', 'escolaridade',
        'historico_medico', 'historico_educacional', 'observacoes'
    ];
    
    fields.forEach(field => {
        const element = document.getElementById(field);
        if (element && element.value.trim()) {
            formData.append(field, element.value.trim());
        }
    });
    
    // Adiciona foto se selecionada
    const fotoInput = document.getElementById('foto');
    if (fotoInput.files.length > 0) {
        formData.append('foto', fotoInput.files[0]);
    }
    
    try {
        const url = criancaId ? `/criancas/${criancaId}` : '/criancas';
        const method = criancaId ? 'PUT' : 'POST';
        
        const response = await fetch(app.apiBase + url, {
            method: method,
            body: formData,
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
            }
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showAlert(data.message || 'Criança salva com sucesso!', 'success');
            
            // Fecha modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('criancaModal'));
            modal.hide();
            
            // Recarrega lista
            loadCriancas(currentCriancasPage);
        } else {
            showAlert(data.error || 'Erro ao salvar criança', 'danger');
        }
    } catch (error) {
        console.error('Erro ao salvar criança:', error);
        showAlert('Erro ao salvar criança', 'danger');
    }
}

async function viewCrianca(criancaId) {
    try {
        const response = await apiRequest(`/criancas/${criancaId}`);
        if (!response || !response.crianca) return;
        
        const crianca = response.crianca;
        
        const modalHtml = `
            <div class="modal fade" id="viewCriancaModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">
                                <i class="bi bi-person-circle me-2"></i>Detalhes da Criança
                            </h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <div class="row">
                                <div class="col-md-4 text-center">
                                    <div class="profile-img-large mx-auto mb-3 bg-primary d-flex align-items-center justify-content-center">
                                        ${crianca.foto_url ? 
                                            `<img src="${crianca.foto_url}" alt="Foto" class="profile-img-large">` :
                                            `<i class="bi bi-person-fill text-white" style="font-size: 3rem;"></i>`
                                        }
                                    </div>
                                    <h5>${crianca.nome_completo}</h5>
                                    <p class="text-muted">${crianca.nome_social ? `Nome social: ${crianca.nome_social}` : ''}</p>
                                    <span class="status-badge ${getStatusBadgeClass(crianca.status)}">
                                        ${getStatusLabel(crianca.status)}
                                    </span>
                                </div>
                                
                                <div class="col-md-8">
                                    <div class="row">
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">Idade</label>
                                            <p class="form-control-plaintext">${crianca.idade || 'N/A'} anos</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">Sexo</label>
                                            <p class="form-control-plaintext">${crianca.sexo === 'M' ? 'Masculino' : crianca.sexo === 'F' ? 'Feminino' : 'N/A'}</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">Data de Nascimento</label>
                                            <p class="form-control-plaintext">${formatDate(crianca.data_nascimento) || 'N/A'}</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">Cor/Raça</label>
                                            <p class="form-control-plaintext">${crianca.cor_raca || 'N/A'}</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">CPF</label>
                                            <p class="form-control-plaintext">${crianca.cpf || 'N/A'}</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">RG</label>
                                            <p class="form-control-plaintext">${crianca.rg || 'N/A'}</p>
                                        </div>
                                        <div class="col-12 mb-3">
                                            <label class="form-label fw-bold">Escolaridade</label>
                                            <p class="form-control-plaintext">${crianca.escolaridade || 'N/A'}</p>
                                        </div>
                                        <div class="col-12 mb-3">
                                            <label class="form-label fw-bold">Histórico Médico</label>
                                            <p class="form-control-plaintext">${crianca.historico_medico || 'N/A'}</p>
                                        </div>
                                        <div class="col-12 mb-3">
                                            <label class="form-label fw-bold">Histórico Educacional</label>
                                            <p class="form-control-plaintext">${crianca.historico_educacional || 'N/A'}</p>
                                        </div>
                                        <div class="col-12 mb-3">
                                            <label class="form-label fw-bold">Observações</label>
                                            <p class="form-control-plaintext">${crianca.observacoes || 'N/A'}</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">Data de Entrada</label>
                                            <p class="form-control-plaintext">${formatDateTime(crianca.data_criacao)}</p>
                                        </div>
                                        <div class="col-md-6 mb-3">
                                            <label class="form-label fw-bold">Última Atualização</label>
                                            <p class="form-control-plaintext">${formatDateTime(crianca.data_atualizacao) || 'N/A'}</p>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fechar</button>
                            ${app.currentUser?.role !== 'assistente_social' ? `
                                <button type="button" class="btn btn-primary" onclick="editCrianca(${criancaId})">
                                    <i class="bi bi-pencil me-1"></i>Editar
                                </button>
                            ` : ''}
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Remove modal anterior se existir
        const existingModal = document.getElementById('viewCriancaModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Adiciona novo modal
        document.getElementById('modals-container').innerHTML = modalHtml;
        
        // Mostra modal
        const modal = new bootstrap.Modal(document.getElementById('viewCriancaModal'));
        modal.show();
        
    } catch (error) {
        console.error('Erro ao visualizar criança:', error);
        showAlert('Erro ao carregar detalhes da criança', 'danger');
    }
}

function editCrianca(criancaId) {
    // Fecha modal de visualização se estiver aberto
    const viewModal = document.getElementById('viewCriancaModal');
    if (viewModal) {
        const modal = bootstrap.Modal.getInstance(viewModal);
        if (modal) modal.hide();
    }
    
    // Abre modal de edição
    showCriancaModal(criancaId);
}

// Configurar event listeners quando a página carregar
document.addEventListener('DOMContentLoaded', function() {
    // Filtros de busca
    const searchInput = document.getElementById('search-criancas');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                loadCriancas(1);
            }, 500);
        });
    }
    
    // Filtros de select
    const filterSelects = ['filter-status', 'filter-sexo'];
    filterSelects.forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.addEventListener('change', () => loadCriancas(1));
        }
    });
    
    // Filtros de idade
    const ageFilters = ['filter-idade-min', 'filter-idade-max'];
    ageFilters.forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.addEventListener('change', () => loadCriancas(1));
        }
    });
});

// Exporta funções
window.loadCriancas = loadCriancas;
window.showCriancaModal = showCriancaModal;
window.saveCrianca = saveCrianca;
window.viewCrianca = viewCrianca;
window.editCrianca = editCrianca;

