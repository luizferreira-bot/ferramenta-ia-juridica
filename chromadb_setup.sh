#!/bin/bash

# Script de setup para ChromaDB na instância EC2
set -e

# Atualizar sistema
apt-get update
apt-get upgrade -y

# Instalar Python 3.11 e pip
apt-get install -y python3.11 python3.11-venv python3-pip git curl

# Instalar Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
usermod -aG docker ubuntu

# Instalar Docker Compose
curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Criar diretório para o projeto
mkdir -p /home/ubuntu/juridico-ai
cd /home/ubuntu/juridico-ai

# Criar arquivo docker-compose para ChromaDB
cat > docker-compose.yml << EOF
version: '3.8'

services:
  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8000:8000"
    volumes:
      - ./chroma_data:/chroma/chroma
    environment:
      - CHROMA_SERVER_HOST=0.0.0.0
      - CHROMA_SERVER_HTTP_PORT=8000
      - PERSIST_DIRECTORY=/chroma/chroma
    restart: unless-stopped
    
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - ./redis_data:/data
    restart: unless-stopped
EOF

# Criar diretórios para dados
mkdir -p chroma_data redis_data

# Iniciar serviços
docker-compose up -d

# Instalar dependências Python
python3.11 -m venv venv
source venv/bin/activate

pip install --upgrade pip
pip install chromadb psycopg2-binary requests beautifulsoup4 scrapy pandas numpy sentence-transformers openai python-dotenv fastapi uvicorn

# Criar arquivo de configuração
cat > .env << EOF
# Configurações do banco de dados
DB_HOST=${db_host}
DB_NAME=${db_name}
DB_USER=${db_user}
DB_PASSWORD=${db_password}
DB_PORT=5432

# Configurações do ChromaDB
CHROMA_HOST=localhost
CHROMA_PORT=8000

# Configurações da API
API_HOST=0.0.0.0
API_PORT=8080

# OpenAI API Key (será configurada posteriormente)
OPENAI_API_KEY=

# Configurações de logging
LOG_LEVEL=INFO
EOF

# Criar estrutura de diretórios
mkdir -p {scrapers,models,api,data,logs,tests}

# Configurar permissões
chown -R ubuntu:ubuntu /home/ubuntu/juridico-ai

# Criar serviço systemd para inicialização automática
cat > /etc/systemd/system/juridico-ai.service << EOF
[Unit]
Description=Juridico AI Services
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/ubuntu/juridico-ai
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
User=ubuntu

[Install]
WantedBy=multi-user.target
EOF

systemctl enable juridico-ai.service

# Log de conclusão
echo "Setup do ChromaDB concluído!" > /home/ubuntu/setup_complete.log
echo "ChromaDB rodando na porta 8000" >> /home/ubuntu/setup_complete.log
echo "Redis rodando na porta 6379" >> /home/ubuntu/setup_complete.log
echo "Ambiente Python criado em /home/ubuntu/juridico-ai/venv" >> /home/ubuntu/setup_complete.log
