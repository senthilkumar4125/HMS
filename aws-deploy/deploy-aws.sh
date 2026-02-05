#!/bin/bash

echo "🚀 Deploying Hospital Management System to AWS ECS..."

# Configuration
AWS_REGION="us-east-1"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# Services
SERVICES=("auth-service" "patient-service" "doctor-service")

echo "📋 AWS Account: $AWS_ACCOUNT_ID"
echo "🌍 Region: $AWS_REGION"
echo "📦 ECR Registry: $ECR_REGISTRY"

# Step 1: Create ECR repositories
echo ""
echo "🔧 Creating ECR repositories..."
for service in "${SERVICES[@]}"; do
    echo "Creating repository for $service..."
    aws ecr create-repository \
        --repository-name "hospital-$service" \
        --region $AWS_REGION \
        --image-scanning-configuration scanOnPush=true \
        2>/dev/null || echo "Repository $service already exists"
done

# Step 2: Build and push Docker images
echo ""
echo "🏗️ Building and pushing Docker images..."
for service in "${SERVICES[@]}"; do
    echo "Building $service..."
    
    # Build Docker image
    docker build -t "hospital-$service:latest" "./services/$service"
    
    # Tag for ECR
    docker tag "hospital-$service:latest" "$ECR_REGISTRY/hospital-$service:latest"
    
    # Push to ECR
    echo "Pushing $service to ECR..."
    docker push "$ECR_REGISTRY/hospital-$service:latest"
done

# Step 3: Update ECS task definition
echo ""
echo "📝 Updating ECS task definition..."
sed "s/YOUR_ACCOUNT/$AWS_ACCOUNT_ID/g" ecs-task-definition.json > ecs-task-definition-updated.json
sed -i "s/REGION/$AWS_REGION/g" ecs-task-definition-updated.json

aws ecs register-task-definition \
    --cli-input-json file://ecs-task-definition-updated.json

# Step 4: Create ECS service
echo ""
echo "🚀 Creating ECS service..."
CLUSTER_NAME="hospital-cluster"
SERVICE_NAME="hospital-service"

# Create cluster if it doesn't exist
aws ecs create-cluster \
    --cluster-name $CLUSTER_NAME \
    --region $AWS_REGION \
    2>/dev/null || echo "Cluster already exists"

# Create service
aws ecs create-service \
    --cluster $CLUSTER_NAME \
    --service-name $SERVICE_NAME \
    --task-definition hospital-management-system \
    --desired-count 1 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-12345],securityGroups=[sg-12345],assignPublicIp=ENABLED}" \
    --region $AWS_REGION \
    2>/dev/null || echo "Service already exists, updating..."

# Update service
aws ecs update-service \
    --cluster $CLUSTER_NAME \
    --service-name $SERVICE_NAME \
    --task-definition hospital-management-system \
    --desired-count 1 \
    --region $AWS_REGION

echo ""
echo "✅ Deployment completed!"
echo ""
echo "🌐 Your application is being deployed..."
echo "📊 Check ECS console: https://console.aws.amazon.com/ecs/home"
echo "🔍 Check task status: aws ecs list-tasks --cluster $CLUSTER_NAME --region $AWS_REGION"

# Get Load Balancer URL (if using ALB)
echo ""
echo "⏳ Waiting for service to be stable..."
sleep 30

# Get service details
SERVICE_ARN=$(aws ecs describe-services \
    --cluster $CLUSTER_NAME \
    --services $SERVICE_NAME \
    --region $AWS_REGION \
    --query 'services[0].serviceArn' \
    --output text)

echo "📍 Service ARN: $SERVICE_ARN"
echo ""
echo "🎯 Your Hospital Management System is deploying to AWS!"
echo "📱 Access your services via the Load Balancer URL once available"
