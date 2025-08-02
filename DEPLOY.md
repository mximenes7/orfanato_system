# Guia de Deploy - Sistema de Gestão de Orfanatos

## 🚀 Opções de Deploy

Este guia apresenta diferentes opções para fazer o deploy do Sistema de Gestão de Orfanatos em produção.

## 📋 Pré-requisitos

- Servidor Linux (Ubuntu 20.04+ recomendado)
- Python 3.8+
- Banco de dados (PostgreSQL recomendado para produção)
- Nginx (para proxy reverso)
- SSL/TLS certificado (Let's Encrypt recomendado)

## 🐳 Deploy com Docker (Recomendado)

### 1. Dockerfile

```dockerfile
FROM python:3.11-slim

# Instala dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Define diretório de trabalho
WORKDIR /app

# Copia requirements e instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia código da aplicação
COPY . .

# Cria diretórios necessários
RUN mkdir -p src/uploads/fotos src/uploads/documentos logs

# Expõe porta
EXPOSE 5000

# Define variáveis de ambiente
ENV FLASK_ENV=production
ENV PYTHONPATH=/app

# Comando para iniciar aplicação
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "src.main:app"]
```

### 2. docker-compose.yml

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
      - DATABASE_URL=postgresql://orfanato:senha@db:5432/orfanato_db
      - SECRET_KEY=sua-chave-secreta-muito-segura
      - SECURITY_PASSWORD_SALT=seu-salt-seguro
      - ENCRYPTION_SALT=seu-salt-criptografia
    volumes:
      - ./uploads:/app/src/uploads
      - ./logs:/app/logs
    depends_on:
      - db
    restart: unless-stopped

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=orfanato_db
      - POSTGRES_USER=orfanato
      - POSTGRES_PASSWORD=senha
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - app
    restart: unless-stopped

volumes:
  postgres_data:
```

### 3. Comandos de Deploy

```bash
# Clone o repositório
git clone <url-do-repositorio>
cd orfanato_system

# Configure variáveis de ambiente
cp .env.example .env
# Edite o arquivo .env com suas configurações

# Inicie os serviços
docker-compose up -d

# Execute migrações
docker-compose exec app flask db upgrade

# Crie usuário administrador
docker-compose exec app python -c "
from src.main import app
from src.models import db, User, UserRole
with app.app_context():
    admin = User(
        username='admin',
        email='admin@orfanato.com',
        nome_completo='Administrador',
        cpf='00000000000',
        role=UserRole.ADMINISTRADOR,
        ativo=True,
        email_verificado=True
    )
    admin.set_password('SuaSenhaSegura@123')
    db.session.add(admin)
    db.session.commit()
"
```

## 🖥️ Deploy Manual (Servidor Linux)

### 1. Preparação do Servidor

```bash
# Atualize o sistema
sudo apt update && sudo apt upgrade -y

# Instale dependências
sudo apt install -y python3 python3-pip python3-venv nginx postgresql postgresql-contrib

# Crie usuário para aplicação
sudo adduser orfanato
sudo usermod -aG sudo orfanato
```

### 2. Configuração do Banco de Dados

```bash
# Configure PostgreSQL
sudo -u postgres psql

-- No console do PostgreSQL:
CREATE DATABASE orfanato_db;
CREATE USER orfanato WITH PASSWORD 'senha_segura';
GRANT ALL PRIVILEGES ON DATABASE orfanato_db TO orfanato;
\q
```

### 3. Deploy da Aplicação

```bash
# Mude para usuário da aplicação
sudo su - orfanato

# Clone repositório
git clone <url-do-repositorio>
cd orfanato_system

# Crie ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Instale dependências
pip install -r requirements.txt
pip install gunicorn psycopg2-binary

# Configure variáveis de ambiente
export FLASK_ENV=production
export DATABASE_URL=postgresql://orfanato:senha_segura@localhost/orfanato_db
export SECRET_KEY=sua-chave-secreta-muito-segura
export SECURITY_PASSWORD_SALT=seu-salt-seguro
export ENCRYPTION_SALT=seu-salt-criptografia

# Execute migrações
flask db upgrade

# Teste a aplicação
gunicorn --bind 127.0.0.1:5000 src.main:app
```

### 4. Configuração do Systemd

Crie o arquivo `/etc/systemd/system/orfanato.service`:

```ini
[Unit]
Description=Sistema de Gestão de Orfanatos
After=network.target

[Service]
User=orfanato
Group=orfanato
WorkingDirectory=/home/orfanato/orfanato_system
Environment=PATH=/home/orfanato/orfanato_system/venv/bin
Environment=FLASK_ENV=production
Environment=DATABASE_URL=postgresql://orfanato:senha_segura@localhost/orfanato_db
Environment=SECRET_KEY=sua-chave-secreta-muito-segura
Environment=SECURITY_PASSWORD_SALT=seu-salt-seguro
Environment=ENCRYPTION_SALT=seu-salt-criptografia
ExecStart=/home/orfanato/orfanato_system/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 src.main:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Ative o serviço
sudo systemctl daemon-reload
sudo systemctl enable orfanato
sudo systemctl start orfanato
sudo systemctl status orfanato
```

### 5. Configuração do Nginx

Crie o arquivo `/etc/nginx/sites-available/orfanato`:

```nginx
server {
    listen 80;
    server_name seu-dominio.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name seu-dominio.com;

    ssl_certificate /etc/letsencrypt/live/seu-dominio.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/seu-dominio.com/privkey.pem;

    # Configurações SSL
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;

    # Headers de segurança
    add_header Strict-Transport-Security "max-age=63072000" always;
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";

    # Configuração do proxy
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Arquivos estáticos
    location /static {
        alias /home/orfanato/orfanato_system/src/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Upload de arquivos
    location /uploads {
        alias /home/orfanato/orfanato_system/src/uploads;
        expires 1y;
        add_header Cache-Control "public";
    }

    # Limite de tamanho de upload
    client_max_body_size 16M;
}
```

```bash
# Ative o site
sudo ln -s /etc/nginx/sites-available/orfanato /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 🔒 Configuração SSL com Let's Encrypt

```bash
# Instale Certbot
sudo apt install certbot python3-certbot-nginx

# Obtenha certificado
sudo certbot --nginx -d seu-dominio.com

# Configure renovação automática
sudo crontab -e
# Adicione a linha:
0 12 * * * /usr/bin/certbot renew --quiet
```

## 🔧 Configurações de Produção

### 1. Variáveis de Ambiente

Crie o arquivo `.env`:

```bash
FLASK_ENV=production
DATABASE_URL=postgresql://orfanato:senha@localhost/orfanato_db
SECRET_KEY=chave-muito-segura-e-aleatoria-de-32-caracteres
SECURITY_PASSWORD_SALT=salt-para-senhas-16-caracteres
ENCRYPTION_SALT=salt-para-criptografia-16-caracteres

# Configurações de email (opcional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=seu-email@gmail.com
MAIL_PASSWORD=sua-senha-app

# Configurações de upload
UPLOAD_FOLDER=/home/orfanato/orfanato_system/src/uploads
MAX_CONTENT_LENGTH=16777216

# Configurações de log
LOG_LEVEL=INFO
LOG_FILE=/home/orfanato/orfanato_system/logs/app.log
```

### 2. Configuração de Logs

```bash
# Crie diretório de logs
mkdir -p /home/orfanato/orfanato_system/logs

# Configure logrotate
sudo tee /etc/logrotate.d/orfanato << EOF
/home/orfanato/orfanato_system/logs/*.log {
    daily
    missingok
    rotate 52
    compress
    delaycompress
    notifempty
    create 644 orfanato orfanato
    postrotate
        systemctl reload orfanato
    endscript
}
EOF
```

## 📊 Monitoramento

### 1. Configuração de Monitoramento

```bash
# Instale ferramentas de monitoramento
sudo apt install htop iotop nethogs

# Configure monitoramento de logs
sudo apt install fail2ban

# Configure fail2ban para aplicação
sudo tee /etc/fail2ban/jail.local << EOF
[orfanato]
enabled = true
port = http,https
filter = orfanato
logpath = /home/orfanato/orfanato_system/logs/app.log
maxretry = 5
bantime = 3600
EOF
```

### 2. Scripts de Backup

```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/orfanato/backups"

# Backup do banco de dados
pg_dump -h localhost -U orfanato orfanato_db > $BACKUP_DIR/db_backup_$DATE.sql

# Backup dos uploads
tar -czf $BACKUP_DIR/uploads_backup_$DATE.tar.gz /home/orfanato/orfanato_system/src/uploads

# Remove backups antigos (mantém 30 dias)
find $BACKUP_DIR -name "*.sql" -mtime +30 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete

echo "Backup concluído: $DATE"
```

```bash
# Torne executável e configure cron
chmod +x backup.sh
crontab -e
# Adicione: 0 2 * * * /home/orfanato/backup.sh
```

## 🔄 Atualizações

### Script de Atualização

```bash
#!/bin/bash
# update.sh

echo "Iniciando atualização..."

# Backup antes da atualização
./backup.sh

# Pare a aplicação
sudo systemctl stop orfanato

# Atualize código
git pull origin main

# Ative ambiente virtual
source venv/bin/activate

# Atualize dependências
pip install -r requirements.txt

# Execute migrações
flask db upgrade

# Reinicie aplicação
sudo systemctl start orfanato

echo "Atualização concluída!"
```

## 🚨 Troubleshooting

### Problemas Comuns

1. **Aplicação não inicia**
   ```bash
   sudo systemctl status orfanato
   sudo journalctl -u orfanato -f
   ```

2. **Erro de banco de dados**
   ```bash
   sudo -u postgres psql
   \l  # Lista bancos
   \c orfanato_db  # Conecta ao banco
   \dt  # Lista tabelas
   ```

3. **Problemas de permissão**
   ```bash
   sudo chown -R orfanato:orfanato /home/orfanato/orfanato_system
   sudo chmod -R 755 /home/orfanato/orfanato_system
   ```

4. **Nginx não funciona**
   ```bash
   sudo nginx -t
   sudo systemctl status nginx
   sudo tail -f /var/log/nginx/error.log
   ```

## 📞 Suporte

Para problemas de deploy:
- Verifique logs: `sudo journalctl -u orfanato -f`
- Teste conectividade: `curl -I http://localhost:5000`
- Verifique portas: `sudo netstat -tlnp | grep :5000`

---

**Este guia cobre os cenários mais comuns de deploy. Para configurações específicas, consulte a documentação oficial das ferramentas utilizadas.**

