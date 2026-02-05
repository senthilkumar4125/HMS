# 🚀 AWS Deployment Guide - Hospital Management System

## 📋 Prerequisites

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
3. **Docker** installed
4. **Terraform** installed (for Infrastructure as Code)

## 🎯 Deployment Options

### Option 1: Quick ECS Deployment (Recommended)
Fast deployment using pre-built scripts.

### Option 2: Terraform Infrastructure
Complete Infrastructure as Code deployment.

---

## 🚀 Option 1: Quick ECS Deployment

### Step 1: Configure AWS CLI
```bash
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key
# Enter default region (us-east-1)
# Enter default output format (json)
```

### Step 2: Deploy to AWS
```bash
cd aws-deploy
chmod +x deploy-aws.sh
./deploy-aws.sh
```

### Step 3: Monitor Deployment
```bash
# Check ECS service status
aws ecs describe-services --cluster hospital-cluster --services hospital-service

# Check running tasks
aws ecs list-tasks --cluster hospital-cluster

# View logs
aws logs tail /ecs/hospital-management --follow
```

---

## 🏗️ Option 2: Terraform Infrastructure

### Step 1: Initialize Terraform
```bash
cd aws-deploy/terraform
terraform init
```

### Step 2: Plan Deployment
```bash
terraform plan -var="db_password=YourSecurePassword123!" -var="secret_key=YourSuperSecretKey456!"
```

### Step 3: Apply Infrastructure
```bash
terraform apply -var="db_password=YourSecurePassword123!" -var="secret_key=YourSuperSecretKey456!"
```

### Step 4: Build and Push Images
```bash
# Get AWS Account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com"

# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $ECR_REGISTRY

# Build and push images
for service in auth-service patient-service doctor-service; do
    docker build -t hospital-$service:latest ../services/$service
    docker tag hospital-$service:latest $ECR_REGISTRY/hospital-$service:latest
    docker push $ECR_REGISTRY/hospital-$service:latest
done
```

### Step 5: Update Services
```bash
# Update ECS service with new task definition
aws ecs update-service --cluster hospital-cluster --service hospital-service --task-definition hospital-management-system
```

---

## 🔧 Infrastructure Components

### 🌐 Network
- **VPC**: 10.0.0.0/16
- **Public Subnets**: 2 (for ALB and ECS)
- **Private Subnets**: 2 (for RDS and Redis)

### 🗄️ Database
- **RDS PostgreSQL**: Multi-AZ, encrypted
- **Version**: PostgreSQL 15.4
- **Instance**: db.t3.micro (upgradeable)

### 🔴 Cache
- **ElastiCache Redis**: Cluster mode disabled
- **Instance**: cache.t3.micro
- **Encryption**: At rest and in transit

### ⚡ Compute
- **ECS Fargate**: Serverless containers
- **ALB**: Application Load Balancer
- **Auto Scaling**: Configurable

### 🔒 Security
- **Security Groups**: Least privilege
- **IAM Roles**: Service-specific
- **Encryption**: All data encrypted

---

## 📊 Monitoring & Logging

### CloudWatch Logs
```bash
# View all service logs
aws logs tail /ecs/hospital-management --follow

# View specific service logs
aws logs filter-log-events --log-group-name /ecs/hospital-management --filter-pattern "auth-service"
```

### CloudWatch Metrics
- CPU utilization
- Memory usage
- Request count
- Error rates

### Health Checks
- Application health endpoints
- Database connectivity
- Redis connectivity

---

## 🌐 Access Your Application

After deployment, access your services via:

### Load Balancer URL
```bash
# Get the Load Balancer DNS name
terraform output load_balancer_url
# Or check AWS Console → EC2 → Load Balancers
```

### Service Endpoints
- **Main Application**: `http://your-alb-url.com`
- **Auth API**: `http://your-alb-url.com/api/v1/auth`
- **Patient API**: `http://your-alb-url.com/api/v1/patients`
- **Doctor API**: `http://your-alb-url.com/api/v1/doctors`

### API Documentation
- **Swagger UI**: `http://your-alb-url.com/docs`
- **ReDoc**: `http://your-alb-url.com/redoc`

---

## 🔧 Configuration

### Environment Variables
Update `terraform/terraform.tfvars`:
```hcl
aws_region = "us-east-1"
db_password = "YourSecurePassword123!"
secret_key = "YourSuperSecretKey456!"
environment = "production"
```

### Scaling Configuration
```hcl
# In terraform/main.tf
desired_count = 2  # Number of tasks
cpu           = "1024"
memory        = "2048"
```

---

## 🛠️ Troubleshooting

### Common Issues

#### 1. Task Fails to Start
```bash
# Check task definition
aws ecs describe-task-definition --task-definition hospital-management-system

# Check container logs
aws logs get-log-events --log-group-name /ecs/hospital-management --log-stream-prefix ecs/auth-service
```

#### 2. Database Connection Issues
```bash
# Check RDS status
aws rds describe-db-instances --db-instance-identifier hospital-postgres

# Test connectivity from ECS
aws ecs execute-command --cluster hospital-cluster --task <task-id> --container auth-service --command "ping hospital-postgres.xxx.us-east-1.rds.amazonaws.com"
```

#### 3. Load Balancer Health Checks
```bash
# Check target group health
aws elbv2 describe-target-health --target-group-arn <target-group-arn>
```

### Performance Optimization

#### Database
- Enable RDS Performance Insights
- Configure read replicas for read-heavy workloads
- Use Provisioned IOPS for production

#### Cache
- Enable Redis Cluster for high availability
- Configure automatic failover
- Monitor memory usage

#### Application
- Enable ECS Service Auto Scaling
- Use CloudWatch alarms
- Implement circuit breakers

---

## 💰 Cost Optimization

### Estimated Monthly Costs (us-east-1)
- **ECS Fargate**: ~$30/month (2 tasks, 1GB RAM, 0.5 vCPU)
- **RDS PostgreSQL**: ~$25/month (db.t3.micro)
- **ElastiCache Redis**: ~$15/month (cache.t3.micro)
- **ALB**: ~$25/month
- **Data Transfer**: ~$10/month
- **Total**: ~$105/month

### Cost Saving Tips
1. **Use Reserved Instances** for RDS (30% savings)
2. **Enable Auto Scaling** to match demand
3. **Use Spot Instances** for non-critical workloads
4. **Monitor CloudWatch** to optimize resources

---

## 🔒 Security Best Practices

### Network Security
- Use private subnets for databases
- Enable VPC Flow Logs
- Configure Network ACLs

### Application Security
- Rotate secrets regularly
- Use AWS Secrets Manager
- Enable WAF on ALB
- Implement rate limiting

### Compliance
- Enable AWS Config rules
- Use AWS CloudTrail for auditing
- Enable encryption at rest and in transit

---

## 🔄 CI/CD Integration

### GitHub Actions Example
```yaml
name: Deploy to AWS
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v1
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      - name: Deploy to ECS
        run: |
          cd aws-deploy
          ./deploy-aws.sh
```

---

## 📞 Support

### AWS Documentation
- [ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [RDS Documentation](https://docs.aws.amazon.com/rds/)
- [ElastiCache Documentation](https://docs.aws.amazon.com/elasticache/)

### Monitoring
- AWS CloudWatch Console
- AWS X-Ray for tracing
- AWS Trusted Advisor for optimization

---

## 🎯 Next Steps

1. **Deploy the infrastructure** using Terraform
2. **Set up CI/CD pipeline** for automated deployments
3. **Configure monitoring** and alerting
4. **Implement backup strategy** for data protection
5. **Set up disaster recovery** procedures

---

**🚀 Your Hospital Management System is now ready for AWS deployment!**
