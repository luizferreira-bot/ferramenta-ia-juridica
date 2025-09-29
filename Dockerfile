# TaxAI - Dockerfile para Produção
FROM python:3.11-slim

# Definir diretório de trabalho
WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    curl \
    wget \
    chromium \
    chromium-driver \
    && rm -rf /var/lib/apt/lists/*

# Configurar Chrome para Selenium
ENV CHROME_BIN=/usr/bin/chromium
ENV CHROME_DRIVER=/usr/bin/chromedriver

# Copiar requirements primeiro (para cache do Docker)
COPY requirements_production.txt .

# Instalar dependências Python
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir -r requirements_production.txt

# Baixar modelos do spaCy
RUN python -m spacy download pt_core_news_sm

# Copiar código da aplicação
COPY . .

# Criar diretório para dados
RUN mkdir -p /app/data /app/logs

# Definir variáveis de ambiente
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production

# Expor porta
EXPOSE 8080

# Comando de inicialização
CMD ["uvicorn", "api_taxai:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "2"]
