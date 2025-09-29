# Configuração de Infraestrutura de Produção - TaxAI
# Arquivo: terraform_taxai_production.tf
# Data: 29/09/2025

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# Configuração do Provider AWS
provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "TaxAI"
      Environment = "production"
      ManagedBy   = "Terraform"
      Owner       = "TaxAI-Team"
    }
  }
}

# Variáveis
variable "aws_region" {
  description = "Região AWS para deploy"
  type        = string
  default     = "us-east-1"
}

variable "domain_name" {
  description = "Nome do domínio principal"
  type        = string
  default     = "taxai.ia.br"
}

variable "environment" {
  description = "Ambiente de deploy"
  type        = string
  default     = "production"
}

# Data Sources
data "aws_availability_zones" "available" {
  state = "available"
}

# VPC e Networking
resource "aws_vpc" "taxai_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "taxai-vpc-${var.environment}"
  }
}

resource "aws_internet_gateway" "taxai_igw" {
  vpc_id = aws_vpc.taxai_vpc.id

  tags = {
    Name = "taxai-igw-${var.environment}"
  }
}

# Subnets Públicas
resource "aws_subnet" "taxai_public_subnet_1" {
  vpc_id                  = aws_vpc.taxai_vpc.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = {
    Name = "taxai-public-subnet-1-${var.environment}"
    Type = "Public"
  }
}

resource "aws_subnet" "taxai_public_subnet_2" {
  vpc_id                  = aws_vpc.taxai_vpc.id
  cidr_block              = "10.0.2.0/24"
  availability_zone       = data.aws_availability_zones.available.names[1]
  map_public_ip_on_launch = true

  tags = {
    Name = "taxai-public-subnet-2-${var.environment}"
    Type = "Public"
  }
}

# Subnets Privadas
resource "aws_subnet" "taxai_private_subnet_1" {
  vpc_id            = aws_vpc.taxai_vpc.id
  cidr_block        = "10.0.3.0/24"
  availability_zone = data.aws_availability_zones.available.names[0]

  tags = {
    Name = "taxai-private-subnet-1-${var.environment}"
    Type = "Private"
  }
}

resource "aws_subnet" "taxai_private_subnet_2" {
  vpc_id            = aws_vpc.taxai_vpc.id
  cidr_block        = "10.0.4.0/24"
  availability_zone = data.aws_availability_zones.available.names[1]

  tags = {
    Name = "taxai-private-subnet-2-${var.environment}"
    Type = "Private"
  }
}

# Route Tables
resource "aws_route_table" "taxai_public_rt" {
  vpc_id = aws_vpc.taxai_vpc.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.taxai_igw.id
  }

  tags = {
    Name = "taxai-public-rt-${var.environment}"
  }
}

resource "aws_route_table_association" "taxai_public_rta_1" {
  subnet_id      = aws_subnet.taxai_public_subnet_1.id
  route_table_id = aws_route_table.taxai_public_rt.id
}

resource "aws_route_table_association" "taxai_public_rta_2" {
  subnet_id      = aws_subnet.taxai_public_subnet_2.id
  route_table_id = aws_route_table.taxai_public_rt.id
}

# Security Groups
resource "aws_security_group" "taxai_alb_sg" {
  name_prefix = "taxai-alb-sg-"
  vpc_id      = aws_vpc.taxai_vpc.id

  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "taxai-alb-sg-${var.environment}"
  }
}

resource "aws_security_group" "taxai_ec2_sg" {
  name_prefix = "taxai-ec2-sg-"
  vpc_id      = aws_vpc.taxai_vpc.id

  ingress {
    description     = "HTTP from ALB"
    from_port       = 5000
    to_port         = 5000
    protocol        = "tcp"
    security_groups = [aws_security_group.taxai_alb_sg.id]
  }

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "taxai-ec2-sg-${var.environment}"
  }
}

resource "aws_security_group" "taxai_rds_sg" {
  name_prefix = "taxai-rds-sg-"
  vpc_id      = aws_vpc.taxai_vpc.id

  ingress {
    description     = "PostgreSQL from EC2"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.taxai_ec2_sg.id]
  }

  tags = {
    Name = "taxai-rds-sg-${var.environment}"
  }
}

# S3 Bucket para armazenamento
resource "aws_s3_bucket" "taxai_storage" {
  bucket = "taxai-storage-${var.environment}-${random_string.bucket_suffix.result}"

  tags = {
    Name = "taxai-storage-${var.environment}"
  }
}

resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
}

resource "aws_s3_bucket_versioning" "taxai_storage_versioning" {
  bucket = aws_s3_bucket.taxai_storage.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "taxai_storage_encryption" {
  bucket = aws_s3_bucket.taxai_storage.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# RDS Subnet Group
resource "aws_db_subnet_group" "taxai_db_subnet_group" {
  name       = "taxai-db-subnet-group-${var.environment}"
  subnet_ids = [aws_subnet.taxai_private_subnet_1.id, aws_subnet.taxai_private_subnet_2.id]

  tags = {
    Name = "taxai-db-subnet-group-${var.environment}"
  }
}

# RDS Instance
resource "aws_db_instance" "taxai_database" {
  identifier = "taxai-db-${var.environment}"

  engine         = "postgres"
  engine_version = "15.4"
  instance_class = "db.t3.micro"

  allocated_storage     = 20
  max_allocated_storage = 100
  storage_type          = "gp2"
  storage_encrypted     = true

  db_name  = "taxaidb"
  username = "taxai_admin"
  password = "TaxAI2025!@#"

  vpc_security_group_ids = [aws_security_group.taxai_rds_sg.id]
  db_subnet_group_name   = aws_db_subnet_group.taxai_db_subnet_group.name

  backup_retention_period = 7
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"

  skip_final_snapshot = true
  deletion_protection = false

  tags = {
    Name = "taxai-database-${var.environment}"
  }
}

# Launch Template para EC2
resource "aws_launch_template" "taxai_launch_template" {
  name_prefix   = "taxai-lt-"
  image_id      = "ami-0c02fb55956c7d316" # Amazon Linux 2023
  instance_type = "t3.medium"

  vpc_security_group_ids = [aws_security_group.taxai_ec2_sg.id]

  user_data = base64encode(templatefile("${path.module}/user_data.sh", {
    db_host     = aws_db_instance.taxai_database.endpoint
    db_name     = aws_db_instance.taxai_database.db_name
    db_user     = aws_db_instance.taxai_database.username
    db_password = aws_db_instance.taxai_database.password
    s3_bucket   = aws_s3_bucket.taxai_storage.bucket
  }))

  tag_specifications {
    resource_type = "instance"
    tags = {
      Name = "taxai-instance-${var.environment}"
    }
  }
}

# Application Load Balancer
resource "aws_lb" "taxai_alb" {
  name               = "taxai-alb-${var.environment}"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.taxai_alb_sg.id]
  subnets            = [aws_subnet.taxai_public_subnet_1.id, aws_subnet.taxai_public_subnet_2.id]

  enable_deletion_protection = false

  tags = {
    Name = "taxai-alb-${var.environment}"
  }
}

# Target Group
resource "aws_lb_target_group" "taxai_tg" {
  name     = "taxai-tg-${var.environment}"
  port     = 5000
  protocol = "HTTP"
  vpc_id   = aws_vpc.taxai_vpc.id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    interval            = 30
    matcher             = "200"
    path                = "/health"
    port                = "traffic-port"
    protocol            = "HTTP"
    timeout             = 5
    unhealthy_threshold = 2
  }

  tags = {
    Name = "taxai-tg-${var.environment}"
  }
}

# Auto Scaling Group
resource "aws_autoscaling_group" "taxai_asg" {
  name                = "taxai-asg-${var.environment}"
  vpc_zone_identifier = [aws_subnet.taxai_public_subnet_1.id, aws_subnet.taxai_public_subnet_2.id]
  target_group_arns   = [aws_lb_target_group.taxai_tg.arn]
  health_check_type   = "ELB"

  min_size         = 1
  max_size         = 3
  desired_capacity = 2

  launch_template {
    id      = aws_launch_template.taxai_launch_template.id
    version = "$Latest"
  }

  tag {
    key                 = "Name"
    value               = "taxai-asg-instance-${var.environment}"
    propagate_at_launch = true
  }
}

# ALB Listener
resource "aws_lb_listener" "taxai_listener" {
  load_balancer_arn = aws_lb.taxai_alb.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.taxai_tg.arn
  }
}

# Route 53 Hosted Zone
resource "aws_route53_zone" "taxai_zone" {
  name = var.domain_name

  tags = {
    Name = "taxai-zone-${var.environment}"
  }
}

# Route 53 Record
resource "aws_route53_record" "taxai_record" {
  zone_id = aws_route53_zone.taxai_zone.zone_id
  name    = var.domain_name
  type    = "A"

  alias {
    name                   = aws_lb.taxai_alb.dns_name
    zone_id                = aws_lb.taxai_alb.zone_id
    evaluate_target_health = true
  }
}

# CloudFront Distribution
resource "aws_cloudfront_distribution" "taxai_cdn" {
  origin {
    domain_name = aws_lb.taxai_alb.dns_name
    origin_id   = "taxai-alb-origin"

    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "http-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  enabled = true
  aliases = [var.domain_name]

  default_cache_behavior {
    allowed_methods        = ["DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "taxai-alb-origin"
    compress               = true
    viewer_protocol_policy = "redirect-to-https"

    forwarded_values {
      query_string = true
      cookies {
        forward = "none"
      }
    }

    min_ttl     = 0
    default_ttl = 3600
    max_ttl     = 86400
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }

  tags = {
    Name = "taxai-cdn-${var.environment}"
  }
}

# Outputs
output "alb_dns_name" {
  description = "DNS name do Application Load Balancer"
  value       = aws_lb.taxai_alb.dns_name
}

output "cloudfront_domain_name" {
  description = "Domain name do CloudFront"
  value       = aws_cloudfront_distribution.taxai_cdn.domain_name
}

output "route53_name_servers" {
  description = "Name servers do Route 53"
  value       = aws_route53_zone.taxai_zone.name_servers
}

output "rds_endpoint" {
  description = "Endpoint do RDS"
  value       = aws_db_instance.taxai_database.endpoint
  sensitive   = true
}

output "s3_bucket_name" {
  description = "Nome do bucket S3"
  value       = aws_s3_bucket.taxai_storage.bucket
}
