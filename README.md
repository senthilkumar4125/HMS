# 🏥 Cloud Native Hospital Management System

A modern, scalable, microservices-based Hospital Management System built with FastAPI, PostgreSQL, Redis, and Docker.

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### 1. Clone & Setup
```bash
cd cloud-native-hms
cp .env.example .env
# Edit .env with your configuration
```

### 2. Start Services
```bash
# Make start script executable (Linux/Mac)
chmod +x start.sh

# Start all services
./start.sh

# Or manually:
docker-compose up -d
```

### 3. Access Services
- 🔐 **Auth Service**: http://localhost:8001/docs
- 👥 **Patient Service**: http://localhost:8002/docs  
- 👨‍⚕️ **Doctor Service**: http://localhost:8003/docs
- 🗄️ **Database**: localhost:5432
- 🔴 **Redis**: localhost:6379

## 📋 Services Overview

### ✅ Completed Services
1. **Authentication Service** (Port 8001)
   - JWT authentication & authorization
   - Role-based access control (RBAC)
   - Two-factor authentication
   - User management

2. **Patient Service** (Port 8002)
   - Patient registration & management
   - Medical records
   - Allergy tracking
   - Vaccination records

3. **Doctor Service** (Port 8003)
   - Doctor profiles & schedules
   - Availability management
   - Specialization tracking

### 🔄 In Progress
- Appointment Service
- Billing Service
- Inventory Service
- Lab Service
- Admission Service

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Nginx Proxy   │    │   Services      │
│   (React)       │◄──►│   (Port 80)     │◄──►│   (8001-8008)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
                                              ┌─────────────────┐
                                              │   PostgreSQL    │
                                              │   (Port 5432)   │
                                              └─────────────────┘
                                                       │
                                              ┌─────────────────┐
                                              │     Redis       │
                                              │   (Port 6379)   │
                                              └─────────────────┘
```

## 🔧 Development

### Environment Variables
Copy `.env.example` to `.env` and configure:
- Database connection
- Redis connection
- JWT secrets
- Email settings

### Database Migrations
```bash
# Run migrations for each service
docker-compose exec auth-service alembic upgrade head
docker-compose exec patient-service alembic upgrade head
```

### Logs
```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f auth-service
```

## 📊 Features

### 🔐 Authentication & Security
- JWT-based authentication
- Role-based access control (Admin, Doctor, Nurse, Patient, etc.)
- Two-factor authentication
- Rate limiting
- Session management

### 👥 Patient Management
- Complete patient profiles
- Medical history tracking
- Allergy management
- Vaccination records
- Advanced search & filtering

### 👨‍⚕️ Doctor Management
- Doctor profiles & specializations
- Schedule management
- Availability tracking
- Rating system

### 🏥 Hospital Operations
- Appointment scheduling
- Medical records management
- Billing & invoicing
- Inventory management
- Lab results tracking
- Patient admissions

## 🔒 Security Features

- **Authentication**: JWT with refresh tokens
- **Authorization**: Role-based permissions
- **Data Protection**: Encrypted sensitive data
- **API Security**: Rate limiting & CORS
- **Audit Logging**: Complete activity tracking
- **HIPAA Compliance**: Patient data protection

## 📈 Monitoring & Health

### Health Checks
Each service provides:
- `/health` - Basic health check
- `/health/ready` - Readiness probe
- `/health/live` - Liveness probe

### Metrics
- Request logging
- Performance metrics
- Error tracking
- Resource usage

## 🚀 Deployment

### Development
```bash
docker-compose up -d
```

### Production
```bash
# Use production compose file
docker-compose -f docker-compose.prod.yml up -d
```

### Kubernetes
Kubernetes manifests coming soon...

## 🧪 Testing

### Run Tests
```bash
# Test individual services
docker-compose exec auth-service pytest
docker-compose exec patient-service pytest
```

### API Testing
Use the interactive Swagger docs at each service port.

## 📚 API Documentation

- **Auth Service**: http://localhost:8001/docs
- **Patient Service**: http://localhost:8002/docs
- **Doctor Service**: http://localhost:8003/docs

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions:
- Create an issue on GitHub
- Check the documentation
- Review the API docs

---

## 🎯 What's Next?

### Immediate
- [ ] Complete remaining microservices
- [ ] Add React frontend
- [ ] Implement real-time notifications
- [ ] Add comprehensive testing

### Future
- [ ] Kubernetes deployment
- [ ] Mobile app
- [ ] AI-powered diagnostics
- [ ] Telemedicine integration
- [ ] Analytics dashboard

---

**🏥 Built with ❤️ for modern healthcare management**
