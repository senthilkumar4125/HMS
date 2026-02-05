terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# VPC Configuration
resource "aws_vpc" "hospital_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "hospital-vpc"
  }
}

# Public Subnets
resource "aws_subnet" "public_subnet_1" {
  vpc_id                  = aws_vpc.hospital_vpc.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "${var.aws_region}a"
  map_public_ip_on_launch = true

  tags = {
    Name = "hospital-public-subnet-1"
  }
}

resource "aws_subnet" "public_subnet_2" {
  vpc_id                  = aws_vpc.hospital_vpc.id
  cidr_block              = "10.0.2.0/24"
  availability_zone       = "${var.aws_region}b"
  map_public_ip_on_launch = true

  tags = {
    Name = "hospital-public-subnet-2"
  }
}

# Private Subnets
resource "aws_subnet" "private_subnet_1" {
  vpc_id            = aws_vpc.hospital_vpc.id
  cidr_block        = "10.0.3.0/24"
  availability_zone = "${var.aws_region}a"

  tags = {
    Name = "hospital-private-subnet-1"
  }
}

resource "aws_subnet" "private_subnet_2" {
  vpc_id            = aws_vpc.hospital_vpc.id
  cidr_block        = "10.0.4.0/24"
  availability_zone = "${var.aws_region}b"

  tags = {
    Name = "hospital-private-subnet-2"
  }
}

# Internet Gateway
resource "aws_internet_gateway" "hospital_igw" {
  vpc_id = aws_vpc.hospital_vpc.id

  tags = {
    Name = "hospital-igw"
  }
}

# Route Tables
resource "aws_route_table" "public_rt" {
  vpc_id = aws_vpc.hospital_vpc.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.hospital_igw.id
  }

  tags = {
    Name = "hospital-public-rt"
  }
}

resource "aws_route_table_association" "public_rta_1" {
  subnet_id      = aws_subnet.public_subnet_1.id
  route_table_id = aws_route_table.public_rt.id
}

resource "aws_route_table_association" "public_rta_2" {
  subnet_id      = aws_subnet.public_subnet_2.id
  route_table_id = aws_route_table.public_rt.id
}

# ECS Cluster
resource "aws_ecs_cluster" "hospital_cluster" {
  name = "hospital-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = {
    Name = "hospital-cluster"
  }
}

# Application Load Balancer
resource "aws_lb" "hospital_alb" {
  name               = "hospital-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb_sg.id]
  subnets            = [aws_subnet.public_subnet_1.id, aws_subnet.public_subnet_2.id]

  enable_deletion_protection = false

  tags = {
    Name = "hospital-alb"
  }
}

# Security Groups
resource "aws_security_group" "alb_sg" {
  name        = "hospital-alb-sg"
  description = "Security group for ALB"
  vpc_id      = aws_vpc.hospital_vpc.id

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
    Name = "hospital-alb-sg"
  }
}

resource "aws_security_group" "ecs_sg" {
  name        = "hospital-ecs-sg"
  description = "Security group for ECS tasks"
  vpc_id      = aws_vpc.hospital_vpc.id

  ingress {
    description = "HTTP from ALB"
    from_port   = 8001
    to_port     = 8003
    protocol    = "tcp"
    security_groups = [aws_security_group.alb_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "hospital-ecs-sg"
  }
}

# RDS PostgreSQL
resource "aws_db_subnet_group" "hospital_db_subnet_group" {
  name       = "hospital-db-subnet-group"
  subnet_ids = [aws_subnet.private_subnet_1.id, aws_subnet.private_subnet_2.id]

  tags = {
    Name = "hospital-db-subnet-group"
  }
}

resource "aws_security_group" "rds_sg" {
  name        = "hospital-rds-sg"
  description = "Security group for RDS"
  vpc_id      = aws_vpc.hospital_vpc.id

  ingress {
    description = "PostgreSQL from ECS"
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    security_groups = [aws_security_group.ecs_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "hospital-rds-sg"
  }
}

resource "aws_db_instance" "hospital_postgres" {
  identifier     = "hospital-postgres"
  engine         = "postgres"
  engine_version = "15.4"
  instance_class = "db.t3.micro"
  
  allocated_storage     = 20
  max_allocated_storage = 100
  storage_encrypted   = true
  
  db_name  = "hospital_db"
  username = "postgres"
  password = var.db_password
  
  db_subnet_group_name = aws_db_subnet_group.hospital_db_subnet_group.name
  vpc_security_group_ids = [aws_security_group.rds_sg.id]
  
  backup_retention_period = 7
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"
  
  skip_final_snapshot = true
  
  tags = {
    Name = "hospital-postgres"
  }
}

# ElastiCache Redis
resource "aws_elasticache_subnet_group" "hospital_cache_subnet" {
  name       = "hospital-cache-subnet"
  subnet_ids = [aws_subnet.private_subnet_1.id, aws_subnet.private_subnet_2.id]
}

resource "aws_security_group" "redis_sg" {
  name        = "hospital-redis-sg"
  description = "Security group for Redis"
  vpc_id      = aws_vpc.hospital_vpc.id

  ingress {
    description = "Redis from ECS"
    from_port   = 6379
    to_port     = 6379
    protocol    = "tcp"
    security_groups = [aws_security_group.ecs_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "hospital-redis-sg"
  }
}

resource "aws_elasticache_cluster" "hospital_redis" {
  cluster_id           = "hospital-redis"
  engine               = "redis"
  node_type            = "cache.t3.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379
  subnet_group_name    = aws_elasticache_subnet_group.hospital_cache_subnet.name
  security_group_ids   = [aws_security_group.redis_sg.id]
  
  tags = {
    Name = "hospital-redis"
  }
}

# ECS Task Definition
resource "aws_ecs_task_definition" "hospital_task" {
  family                   = "hospital-management-system"
  network_mode             = "awsvpc"
  requires_compatibilities  = ["FARGATE"]
  cpu                      = "1024"
  memory                   = "2048"
  execution_role_arn       = aws_iam_role.ecs_execution_role.arn
  task_role_arn           = aws_iam_role.ecs_task_role.arn
  
  container_definitions = jsonencode([
    {
      name  = "auth-service"
      image = "${aws_ecr_repository.auth_repo.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8001
          protocol      = "tcp"
        }
      ]
      environment = [
        {
          name  = "DATABASE_URL"
          value = "postgresql+asyncpg://postgres:${var.db_password}@${aws_db_instance.hospital_postgres.endpoint}:5432/hospital_db"
        },
        {
          name  = "REDIS_URL"
          value = "redis://${aws_elasticache_cluster.hospital_redis.cache_nodes[0].address}:6379/0"
        },
        {
          name  = "SECRET_KEY"
          value = var.secret_key
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = "/ecs/hospital-management"
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    },
    {
      name  = "patient-service"
      image = "${aws_ecr_repository.patient_repo.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8002
          protocol      = "tcp"
        }
      ]
      environment = [
        {
          name  = "DATABASE_URL"
          value = "postgresql+asyncpg://postgres:${var.db_password}@${aws_db_instance.hospital_postgres.endpoint}:5432/hospital_db"
        },
        {
          name  = "REDIS_URL"
          value = "redis://${aws_elasticache_cluster.hospital_redis.cache_nodes[0].address}:6379/0"
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = "/ecs/hospital-management"
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    },
    {
      name  = "doctor-service"
      image = "${aws_ecr_repository.doctor_repo.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8003
          protocol      = "tcp"
        }
      ]
      environment = [
        {
          name  = "DATABASE_URL"
          value = "postgresql+asyncpg://postgres:${var.db_password}@${aws_db_instance.hospital_postgres.endpoint}:5432/hospital_db"
        },
        {
          name  = "REDIS_URL"
          value = "redis://${aws_elasticache_cluster.hospital_redis.cache_nodes[0].address}:6379/0"
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = "/ecs/hospital-management"
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# ECS Service
resource "aws_ecs_service" "hospital_service" {
  name            = "hospital-service"
  cluster         = aws_ecs_cluster.hospital_cluster.id
  task_definition = aws_ecs_task_definition.hospital_task.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = [aws_subnet.public_subnet_1.id, aws_subnet.public_subnet_2.id]
    security_groups   = [aws_security_group.ecs_sg.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.hospital_tg.arn
    container_name   = "auth-service"
    container_port   = 8001
  }

  depends_on = [aws_lb_listener.hospital_listener]
}

# Target Groups
resource "aws_lb_target_group" "hospital_tg" {
  name     = "hospital-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = aws_vpc.hospital_vpc.id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    interval            = 30
    matcher            = "200"
    path                = "/health"
    port                = "traffic-port"
    protocol            = "HTTP"
    timeout             = 5
    unhealthy_threshold = 2
  }

  tags = {
    Name = "hospital-tg"
  }
}

# Load Balancer Listener
resource "aws_lb_listener" "hospital_listener" {
  load_balancer_arn = aws_lb.hospital_alb.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.hospital_tg.arn
  }
}

# ECR Repositories
resource "aws_ecr_repository" "auth_repo" {
  name                 = "hospital-auth-service"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_repository" "patient_repo" {
  name                 = "hospital-patient-service"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_repository" "doctor_repo" {
  name                 = "hospital-doctor-service"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

# IAM Roles
resource "aws_iam_role" "ecs_execution_role" {
  name = "hospital-ecs-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "hospital-ecs-execution-role"
  }
}

resource "aws_iam_role_policy_attachment" "ecs_execution_role_policy" {
  role       = aws_iam_role.ecs_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role" "ecs_task_role" {
  name = "hospital-ecs-task-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "hospital-ecs-task-role"
  }
}

# Outputs
output "load_balancer_dns" {
  description = "DNS name of the load balancer"
  value       = aws_lb.hospital_alb.dns_name
}

output "database_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = aws_db_instance.hospital_postgres.endpoint
}

output "redis_endpoint" {
  description = "ElastiCache Redis endpoint"
  value       = aws_elasticache_cluster.hospital_redis.cache_nodes[0].address
}
