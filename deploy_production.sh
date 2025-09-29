#!/bin/bash
# Script de Deploy de Produção - TaxAI
# Data: 29/09/2025
# Uso: ./deploy_production.sh

set -e

echo "🚀 INICIANDO DEPLOY DE PRODUÇÃO - TAXAI"
echo "========================================"

# Verificar se Terraform está instalado
if ! command -v terraform &> /dev/null; then
    echo "📦 Instalando Terraform..."
    wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
    echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
    sudo apt update && sudo apt install terraform -y
fi

# Verificar credenciais AWS
echo "🔐 Verificando credenciais AWS..."
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ Erro: Credenciais AWS não configuradas ou inválidas"
    echo "Configure suas credenciais AWS com: aws configure"
    exit 1
fi

echo "✅ Credenciais AWS válidas"

# Inicializar Terraform
echo "🏗️  Inicializando Terraform..."
terraform init

# Validar configuração
echo "✅ Validando configuração Terraform..."
terraform validate

# Planejar deploy
echo "📋 Criando plano de execução..."
terraform plan -out=tfplan

# Confirmar deploy
echo ""
echo "⚠️  ATENÇÃO: Este deploy criará recursos na AWS que podem gerar custos!"
echo "Recursos que serão criados:"
echo "- VPC com subnets públicas e privadas"
echo "- Application Load Balancer"
echo "- Auto Scaling Group (2 instâncias t3.medium)"
echo "- RDS PostgreSQL (db.t3.micro)"
echo "- S3 Bucket"
echo "- Route 53 Hosted Zone"
echo "- CloudFront Distribution"
echo ""
read -p "Deseja continuar com o deploy? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deploy cancelado pelo usuário"
    exit 1
fi

# Executar deploy
echo "🚀 Executando deploy..."
terraform apply tfplan

# Obter outputs
echo ""
echo "📊 INFORMAÇÕES DO DEPLOY"
echo "========================"
echo "ALB DNS Name: $(terraform output -raw alb_dns_name)"
echo "CloudFront Domain: $(terraform output -raw cloudfront_domain_name)"
echo "S3 Bucket: $(terraform output -raw s3_bucket_name)"
echo ""
echo "🌐 CONFIGURAÇÃO DNS"
echo "==================="
echo "Configure os seguintes Name Servers no Registro.br:"
terraform output -json route53_name_servers | jq -r '.[]'

echo ""
echo "✅ DEPLOY CONCLUÍDO COM SUCESSO!"
echo ""
echo "📝 PRÓXIMOS PASSOS:"
echo "1. Configure os Name Servers no Registro.br"
echo "2. Aguarde propagação DNS (até 48h)"
echo "3. Configure certificado SSL no CloudFront"
echo "4. Configure variáveis de ambiente nas instâncias EC2"
echo "5. Execute testes de funcionalidade"
echo ""
echo "🔗 Acesse: http://$(terraform output -raw alb_dns_name)"
echo "🔗 CDN: http://$(terraform output -raw cloudfront_domain_name)"

# Salvar informações importantes
cat > deployment_info.txt << EOF
TaxAI - Informações do Deploy de Produção
Data: $(date)

ALB DNS: $(terraform output -raw alb_dns_name)
CloudFront: $(terraform output -raw cloudfront_domain_name)
S3 Bucket: $(terraform output -raw s3_bucket_name)

Name Servers para configurar no Registro.br:
$(terraform output -json route53_name_servers | jq -r '.[]')

Comandos úteis:
- Ver logs: terraform show
- Destruir recursos: terraform destroy
- Atualizar: terraform apply
EOF

echo "💾 Informações salvas em: deployment_info.txt"
