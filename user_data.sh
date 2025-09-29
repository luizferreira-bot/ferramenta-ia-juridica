#!/bin/bash
# Script de inicialização para instâncias EC2 - TaxAI Production
# Data: 29/09/2025

# Atualizar sistema
yum update -y

# Instalar dependências
yum install -y python3 python3-pip git nginx

# Instalar Docker
yum install -y docker
systemctl start docker
systemctl enable docker
usermod -a -G docker ec2-user

# Instalar Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Criar diretório da aplicação
mkdir -p /opt/taxai
cd /opt/taxai

# Clonar repositório
git clone https://github.com/luizferreira-bot/TaxAI.git .

# Criar arquivo de configuração de ambiente
cat > .env << EOF
# Configurações de Produção - TaxAI
FLASK_ENV=production
FLASK_DEBUG=False

# Banco de Dados
DB_HOST=${db_host}
DB_NAME=${db_name}
DB_USER=${db_user}
DB_PASSWORD=${db_password}
DB_PORT=5432

# AWS S3
S3_BUCKET=${s3_bucket}
AWS_REGION=us-east-1

# OpenAI
OPENAI_API_KEY=\$OPENAI_API_KEY

# Configurações da aplicação
SECRET_KEY=$(openssl rand -hex 32)
PORT=5000
HOST=0.0.0.0

# Logs
LOG_LEVEL=INFO
LOG_FILE=/var/log/taxai/app.log
EOF

# Criar diretório de logs
mkdir -p /var/log/taxai
chown ec2-user:ec2-user /var/log/taxai

# Instalar dependências Python
pip3 install -r requirements.txt

# Criar arquivo Docker Compose
cat > docker-compose.yml << EOF
version: '3.8'

services:
  taxai-app:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
      - DB_HOST=${db_host}
      - DB_NAME=${db_name}
      - DB_USER=${db_user}
      - DB_PASSWORD=${db_password}
      - S3_BUCKET=${s3_bucket}
    volumes:
      - /var/log/taxai:/var/log/taxai
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - taxai-app
    restart: unless-stopped
EOF

# Criar configuração do Nginx
cat > nginx.conf << EOF
events {
    worker_connections 1024;
}

http {
    upstream taxai_app {
        server taxai-app:5000;
    }

    server {
        listen 80;
        server_name _;

        location / {
            proxy_pass http://taxai_app;
            proxy_set_header Host \$host;
            proxy_set_header X-Real-IP \$remote_addr;
            proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto \$scheme;
        }

        location /health {
            proxy_pass http://taxai_app/health;
            access_log off;
        }
    }
}
EOF

# Criar Dockerfile
cat > Dockerfile << EOF
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código da aplicação
COPY . .

# Criar usuário não-root
RUN useradd --create-home --shell /bin/bash taxai
RUN chown -R taxai:taxai /app
USER taxai

# Expor porta
EXPOSE 5000

# Comando de inicialização
CMD ["python", "api_taxai.py"]
EOF

# Criar script de inicialização da aplicação
cat > start_app.sh << 'EOF'
#!/bin/bash
cd /opt/taxai

# Aguardar banco de dados estar disponível
echo "Aguardando banco de dados..."
while ! nc -z ${db_host} 5432; do
  sleep 1
done
echo "Banco de dados disponível!"

# Iniciar aplicação com Docker Compose
docker-compose up -d

# Configurar logs
echo "Configurando rotação de logs..."
cat > /etc/logrotate.d/taxai << 'LOGROTATE'
/var/log/taxai/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 ec2-user ec2-user
}
LOGROTATE

echo "TaxAI iniciado com sucesso!"
EOF

chmod +x start_app.sh

# Criar serviço systemd
cat > /etc/systemd/system/taxai.service << EOF
[Unit]
Description=TaxAI Application
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/taxai
ExecStart=/opt/taxai/start_app.sh
ExecStop=/usr/local/bin/docker-compose down
User=root

[Install]
WantedBy=multi-user.target
EOF

# Habilitar e iniciar serviço
systemctl daemon-reload
systemctl enable taxai.service

# Configurar CloudWatch Agent (opcional)
yum install -y amazon-cloudwatch-agent

# Aguardar um pouco e iniciar aplicação
sleep 30
systemctl start taxai.service

# Configurar monitoramento básico
echo "*/5 * * * * root /usr/bin/docker ps | grep taxai || systemctl restart taxai.service" >> /etc/crontab

echo "Inicialização completa!"
