# Sistema de Gestão de Orfanatos

## 📋 Descrição

O Sistema de Gestão de Orfanatos é uma aplicação web completa desenvolvida para facilitar a administração e o cuidado de crianças em instituições de acolhimento. O sistema oferece funcionalidades abrangentes para gestão de crianças, responsáveis, movimentos de entrada e saída, visitas, relatórios e muito mais.

## ✨ Funcionalidades Principais

### 🔐 Autenticação e Autorização
- **Níveis de Acesso**: Administrador, Gestor, Assistente Social
- **Sistema de Login Seguro**: Hash de senhas, controle de sessão
- **Registro de Atividades**: Log completo de auditoria
- **Tokens de Sessão**: Gerenciamento seguro de sessões

### 👶 Cadastro de Crianças
- **Informações Completas**: Nome, data de nascimento, documentos
- **Upload de Fotos**: Armazenamento seguro de imagens
- **Histórico Médico e Educacional**: Registro detalhado
- **Status de Acompanhamento**: Ativa, Aguardando adoção, Em processo, Reintegrada

### 📊 Registro de Entradas e Saídas
- **Controle de Movimentos**: Data, motivo, origem/destino
- **Documentação**: Anexos de documentos oficiais
- **Observações Detalhadas**: Condições de chegada/saída
- **Confirmação de Movimentos**: Processo de aprovação

### 👥 Gestão de Responsáveis e Visitantes
- **Cadastro Completo**: Dados pessoais e de contato
- **Autorização de Visitas**: Controle de permissões
- **Registro de Visitas**: Data, hora, duração, observações
- **Tipos de Responsáveis**: Familiares, profissionais, voluntários

### 📈 Relatórios e Alertas
- **Relatórios por Período**: Entradas e saídas
- **Análise Demográfica**: Por idade, sexo, tempo de permanência
- **Relatórios de Visitas**: Frequência e duração
- **Sistema de Alertas**: Permanência longa, maioridade, pendências

### 🔒 Segurança e LGPD
- **Criptografia de Dados**: Proteção de informações sensíveis
- **Controle de Acesso**: Permissões granulares por função
- **Conformidade LGPD**: Anonimização e retenção de dados
- **Auditoria Completa**: Rastreamento de todas as ações

## 🛠️ Tecnologias Utilizadas

### Backend
- **Flask**: Framework web Python
- **SQLAlchemy**: ORM para banco de dados
- **Flask-Login**: Gerenciamento de autenticação
- **Flask-Migrate**: Migrações de banco de dados
- **Cryptography**: Criptografia de dados sensíveis

### Frontend
- **HTML5 + CSS3**: Estrutura e estilização
- **Bootstrap 5**: Framework CSS responsivo
- **JavaScript ES6**: Interatividade e AJAX
- **Chart.js**: Gráficos e visualizações

### Banco de Dados
- **SQLite**: Desenvolvimento (pode ser alterado para PostgreSQL/MySQL)

### Segurança
- **Werkzeug**: Hash de senhas
- **Flask-CORS**: Controle de CORS
- **Rate Limiting**: Proteção contra ataques
- **Headers de Segurança**: Proteção XSS, CSRF, etc.

## 📦 Instalação e Configuração

### Pré-requisitos
- Python 3.8+
- pip (gerenciador de pacotes Python)
- Git

### Passo a Passo

1. **Clone o repositório**
```bash
git clone <url-do-repositorio>
cd orfanato_system
```

2. **Crie e ative o ambiente virtual**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. **Instale as dependências**
```bash
pip install -r requirements.txt
```

4. **Configure as variáveis de ambiente**
```bash
export FLASK_ENV=development
export SECRET_KEY=sua-chave-secreta-aqui
export DATABASE_URL=sqlite:///orfanato.db
```

5. **Execute as migrações do banco**
```bash
flask db upgrade
```

6. **Inicie a aplicação**
```bash
python src/main.py
```

A aplicação estará disponível em `http://localhost:5000`

### Usuário Padrão
- **Usuário**: admin
- **Senha**: Admin@123

## 🏗️ Estrutura do Projeto

```
orfanato_system/
├── src/
│   ├── config/
│   │   ├── config.py          # Configurações gerais
│   │   └── security.py        # Configurações de segurança
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py           # Modelo de usuários
│   │   ├── crianca.py        # Modelo de crianças
│   │   ├── movimento.py      # Modelo de movimentos
│   │   └── responsavel.py    # Modelo de responsáveis
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py           # Rotas de autenticação
│   │   ├── crianca.py        # Rotas de crianças
│   │   ├── movimento.py      # Rotas de movimentos
│   │   ├── responsavel.py    # Rotas de responsáveis
│   │   ├── relatorios.py     # Rotas de relatórios
│   │   └── utils.py          # Rotas utilitárias
│   ├── utils/
│   │   ├── auth.py           # Utilitários de autenticação
│   │   ├── encryption.py     # Sistema de criptografia
│   │   └── access_control.py # Controle de acesso
│   ├── static/
│   │   ├── css/
│   │   ├── js/
│   │   ├── images/
│   │   └── index.html        # Interface principal
│   ├── uploads/              # Arquivos enviados
│   └── main.py              # Aplicação principal
├── migrations/              # Migrações do banco
├── requirements.txt         # Dependências Python
└── README.md               # Este arquivo
```

## 🔧 Configuração Avançada

### Banco de Dados
Para usar PostgreSQL em produção:

```python
# config.py
SQLALCHEMY_DATABASE_URI = 'postgresql://user:password@localhost/orfanato'
```

### Segurança
Configure as seguintes variáveis de ambiente para produção:

```bash
export SECRET_KEY=chave-muito-segura-e-aleatoria
export SECURITY_PASSWORD_SALT=salt-para-senhas
export ENCRYPTION_SALT=salt-para-criptografia
```

### Upload de Arquivos
Configure o diretório de uploads:

```python
UPLOAD_FOLDER = '/caminho/para/uploads'
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
```

## 📚 API Documentation

### Autenticação
```
POST /api/auth/login
POST /api/auth/logout
POST /api/auth/change-password
GET  /api/auth/me
```

### Crianças
```
GET    /api/criancas
POST   /api/criancas
GET    /api/criancas/{id}
PUT    /api/criancas/{id}
DELETE /api/criancas/{id}
POST   /api/criancas/{id}/foto
```

### Movimentos
```
GET  /api/movimentos
POST /api/movimentos
GET  /api/movimentos/{id}
PUT  /api/movimentos/{id}
POST /api/movimentos/{id}/confirmar
```

### Responsáveis
```
GET  /api/responsaveis
POST /api/responsaveis
GET  /api/responsaveis/{id}
PUT  /api/responsaveis/{id}
POST /api/responsaveis/{id}/aprovar
```

### Relatórios
```
GET /api/relatorios/criancas-periodo
GET /api/relatorios/criancas-demografico
GET /api/relatorios/visitas
GET /api/relatorios/auditoria
```

### Alertas
```
GET /api/alertas/criancas-permanencia-longa
GET /api/alertas/criancas-maioridade
GET /api/alertas/movimentos-pendentes
GET /api/alertas/responsaveis-pendentes
```

## 🔐 Segurança e Conformidade

### LGPD (Lei Geral de Proteção de Dados)
O sistema foi desenvolvido com conformidade à LGPD:

- **Criptografia**: Dados sensíveis são criptografados
- **Anonimização**: Dados podem ser anonimizados após período de retenção
- **Auditoria**: Todas as ações são registradas
- **Controle de Acesso**: Acesso granular baseado em funções
- **Direitos do Titular**: Funcionalidades para exercer direitos LGPD

### Medidas de Segurança
- Hash seguro de senhas (Werkzeug)
- Proteção contra ataques de força bruta
- Headers de segurança HTTP
- Validação e sanitização de entrada
- Rate limiting
- Logs de auditoria completos

## 🧪 Testes

Para executar os testes:

```bash
python -m pytest tests/
```

Para executar com cobertura:

```bash
python -m pytest --cov=src tests/
```

## 📊 Monitoramento

### Logs
Os logs são armazenados em:
- Logs de aplicação: `logs/app.log`
- Logs de auditoria: Banco de dados (tabela `audit_logs`)

### Métricas
- Número de crianças ativas
- Movimentos por período
- Visitas registradas
- Alertas ativos

## 🚀 Deploy

### Desenvolvimento
```bash
python src/main.py
```

### Produção
Recomenda-se usar um servidor WSGI como Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 src.main:app
```

### Docker
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "src.main:app"]
```

## 🤝 Contribuição

1. Faça um fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 📞 Suporte

Para suporte técnico ou dúvidas:
- Email: suporte@orfanato.com
- Documentação: [Wiki do Projeto](wiki-url)
- Issues: [GitHub Issues](issues-url)

## 🔄 Changelog

### v1.0.0 (2024-01-XX)
- Lançamento inicial
- Sistema completo de gestão de orfanatos
- Conformidade LGPD
- Interface responsiva
- Sistema de relatórios

---

**Desenvolvido com ❤️ para ajudar instituições de acolhimento a cuidar melhor de nossas crianças.**

