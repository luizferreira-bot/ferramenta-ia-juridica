
# Configuração AWS para produção
provider "aws" {
  region = "us-east-1"
}

# VPC e Networking
resource "aws_vpc" "juridica_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  
  tags = {
    Name = "juridica-ia-vpc"
    Environment = "production"
  }
}

# RDS PostgreSQL para dados estruturados
resource "aws_db_instance" "juridica_db" {
  identifier = "juridica-ia-db"
  engine     = "postgres"
  engine_version = "15.4"
  instance_class = "db.r6g.xlarge"
  allocated_storage = 1000
  storage_encrypted = true
  
  db_name  = "juridica"
  username = "juridica_admin"
  password = var.db_password
  
  vpc_security_group_ids = [aws_security_group.db_sg.id]
  db_subnet_group_name   = aws_db_subnet_group.juridica_db_subnet.name
  
  backup_retention_period = 30
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"
  
  tags = {
    Name = "juridica-ia-database"
    Environment = "production"
  }
}

# ECS Cluster para API
resource "aws_ecs_cluster" "juridica_cluster" {
  name = "juridica-ia-cluster"
  
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
  
  tags = {
    Name = "juridica-ia-cluster"
    Environment = "production"
  }
}

# Application Load Balancer
resource "aws_lb" "juridica_alb" {
  name               = "juridica-ia-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb_sg.id]
  subnets           = aws_subnet.public[*].id
  
  enable_deletion_protection = true
  
  tags = {
    Name = "juridica-ia-alb"
    Environment = "production"
  }
}

# CloudFront CDN
resource "aws_cloudfront_distribution" "juridica_cdn" {
  origin {
    domain_name = aws_lb.juridica_alb.dns_name
    origin_id   = "juridica-api"
    
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }
  
  enabled = true
  
  default_cache_behavior {
    allowed_methods        = ["DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "juridica-api"
    compress               = true
    viewer_protocol_policy = "redirect-to-https"
    
    forwarded_values {
      query_string = true
      cookies {
        forward = "none"
      }
    }
  }
  
  restrictions {
    geo_restriction {
      restriction_type = "whitelist"
      locations        = ["BR"]
    }
  }
  
  viewer_certificate {
    cloudfront_default_certificate = true
  }
  
  tags = {
    Name = "juridica-ia-cdn"
    Environment = "production"
  }
}
