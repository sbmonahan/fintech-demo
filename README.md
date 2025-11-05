# FinTech Demo - Complete Microservices Monorepo

> A comprehensive demonstration of microservices architecture for financial services, featuring 5 API services and multiple consumer applications, all orchestrated with Docker.

## 🏗️ Architecture Overview

This monorepo contains a complete fintech ecosystem with provider APIs and consumer applications:

### 📦 **Monorepo Structure**

```
fintech-demo/
├── 📁 apis/                          # Provider microservices
│   ├── accounts-api/                 # Account management (Python/FastAPI)
│   ├── transactions-api/             # Transaction processing (Python/FastAPI)
│   ├── payments-api/                 # Payment processing (Node.js/Express)
│   ├── cards-api/                    # Card management (Node.js/Express)
│   └── loans-api/                    # Loan processing (Python/FastAPI)
├── 📁 consumers/                      # Consumer applications
│   ├── web-portal-consumer/          # React web portal
│   ├── statement-aggregator/         # Financial reporting (Python)
│   ├── ops-cli/                      # Operations CLI tool (Node.js)
│   ├── risk-engine/                  # Risk assessment (Python)
│   └── reconciliation-batch/         # Batch processing (Python)
├── 📁 scripts/                       # Management and utility scripts
├── 📁 infra/                         # Infrastructure configuration
├── docker-compose.yml               # Main orchestration
├── docker-compose.dev.yml           # Development overrides
├── docker-compose.prod.yml          # Production overrides
├── manage.ps1                       # PowerShell management script
├── manage.sh                        # Bash management script (Linux/macOS)
└── package.json                     # Monorepo workspace configuration
```

### 🌐 **Service Architecture**

#### **Core API Services (Ports 7400-7404)**
- **Accounts API** (7400) - Account creation, balance management, account locking
- **Transactions API** (7401) - Transaction processing, history, and validation
- **Payments API** (7402) - Inter-account transfers and payment processing
- **Cards API** (7403) - Card issuance, management, and transactions
- **Loans API** (7404) - Loan applications, approvals, and management

#### **Consumer Applications**
- **Web Portal** (3000) - React-based customer portal
- **Statement Aggregator** - Generate financial statements and reports
- **Operations CLI** - Command-line tool for operations teams
- **Risk Engine** - Real-time risk assessment and monitoring
- **Reconciliation Batch** - End-of-day reconciliation processing

## 🚀 **Quick Start**

### **Prerequisites**
- [Docker Desktop](https://www.docker.com/products/docker-desktop) (with Docker Compose v2+)
- [Node.js 18+](https://nodejs.org/) (for local development)
- 8GB+ RAM recommended

### **1. Start All Services**
```bash
# Clone and setup
git clone https://github.com/sbmonahan/fintech-demo.git
cd fintech-demo

# Start core APIs only
./manage.ps1 start-apis

# Or start everything including consumers
./manage.ps1 start-all

# Check health
./manage.ps1 health
```

### **2. Access the System**
- **Web Portal**: http://localhost:3000
- **API Documentation**: http://localhost:7400/docs (and 7401-7404)
- **Health Checks**: http://localhost:7400/health (and 7401-7404)

## 🛠️ **Development**

### **Workspace Management**
This is a **hybrid monorepo** supporting both Node.js (npm workspaces) and Python (consolidated requirements):

#### **Node.js Workspaces**
```bash
# Install all Node.js dependencies
npm install

# Run tests across all workspaces
npm test

# Use the enhanced workspace manager
node scripts/workspace-manager.js list        # Show all services with tech stack
node scripts/workspace-manager.js install     # Install Node.js dependencies
node scripts/workspace-manager.js test        # Run tests
```

#### **Python Dependency Management**
```bash
# Setup Python virtual environment
.\scripts\setup-python.ps1 setup

# Install Python dependencies
.\scripts\setup-python.ps1 install-apis      # For API development
.\scripts\setup-python.ps1 install-consumers # For consumer development
.\scripts\setup-python.ps1 install-dev       # Development tools

# Or use the workspace manager
node scripts/workspace-manager.js py-setup   # Setup Python environment
node scripts/workspace-manager.js py-install # Install Python dependencies
```

### **Individual Service Development**
```bash
# Work on a specific API
cd apis/accounts-api
npm install
npm run dev

# Work on a consumer
cd consumers/web-portal-consumer
npm install
npm start
```

### **Docker Development Mode**
```bash
# Start in development mode (hot reload)
./manage.ps1 dev

# View logs
./manage.ps1 logs

# View specific service logs
./manage.ps1 logs accounts-api
```

## 📋 **Management Scripts**

### **PowerShell (Windows)**
```powershell
./manage.ps1 [command]
```

### **Bash (Linux/macOS)**
```bash
./manage.sh [command]
```

### **Available Commands**
- `build` - Build all service images
- `start-apis` - Start core API services only
- `start-all` - Start all services including consumers
- `dev` - Start in development mode with hot reload
- `prod` - Start in production mode
- `stop` - Stop all services
- `restart` - Restart core API services
- `health` - Check health of all services
- `logs [service]` - Show logs (optionally for specific service)
- `status` - Show current service status
- `cleanup` - Remove all containers, networks, and volumes

## 🧪 **Testing**

### **API Testing**
```bash
# Quick health check
./scripts/test-apis.ps1 -SkipCreation

# Full functional testing
./scripts/test-apis.ps1
```

### **Individual Service Tests**
```bash
# Test specific workspace
npm test --workspace=apis/accounts-api
npm test --workspace=consumers/web-portal-consumer
```

## 📊 **API Documentation**

Once services are running, access interactive API documentation:

- **Accounts API**: http://localhost:7400/docs
- **Transactions API**: http://localhost:7401/docs
- **Payments API**: http://localhost:7402/docs
- **Cards API**: http://localhost:7403/docs
- **Loans API**: http://localhost:7404/docs

## � **Dependency Management**

This monorepo uses a **hybrid approach** for managing dependencies across different technology stacks:

### **Node.js (npm workspaces)**
- Centralized package management via `package.json` workspaces
- Shared dependencies at the root level
- Individual workspace-specific dependencies
- Automatic dependency hoisting and deduplication

### **Python (consolidated requirements)**
- `requirements.txt` - Shared dependencies across all Python services
- `requirements-apis.txt` - API-specific dependencies (FastAPI, uvicorn, JWT)
- `requirements-consumers.txt` - Consumer-specific dependencies (ML, data viz, reporting)
- `requirements-dev.txt` - Development tools (testing, linting, security)
- Single virtual environment for all Python services

**📖 Complete documentation**: [PYTHON-DEPENDENCIES.md](./PYTHON-DEPENDENCIES.md)

## �🔧 **Configuration**

### **Environment Variables**
Copy `.env-template` to `.env` and customize:

```bash
# API Configuration
ACCOUNTS_URL=http://localhost:7400/api/v1
TRANSACTIONS_URL=http://localhost:7401/api/v1
# ... etc

# Demo Configuration
DEMO_MODE=true
JWT_SECRET=demo-jwt-secret-key-change-in-production
```

### **Service Discovery**
Services communicate via Docker networking:
- **Internal**: `http://accounts-api:7400/api/v1`
- **External**: `http://localhost:7400/api/v1`

## 🏢 **Architecture Patterns**

### **Microservices Design**
- **Independent deployments** - Each API is containerized separately
- **Database per service** - Each service manages its own data
- **API-first design** - OpenAPI/Swagger specifications for all APIs
- **Service mesh ready** - Prepared for service mesh integration

### **Consumer-Driven Contracts**
- **Pact testing** - Contract testing between consumers and providers
- **API versioning** - Semantic versioning with backward compatibility
- **Schema validation** - Request/response validation at API boundaries

### **Observability**
- **Health checks** - Comprehensive health monitoring
- **Structured logging** - Consistent logging across all services
- **Metrics ready** - Prepared for Prometheus/Grafana integration
- **Distributed tracing** - Request correlation across services

## 📈 **Production Deployment**

### **Production Mode**
```bash
# Start in production configuration
./manage.ps1 prod

# Or with Docker Compose directly
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### **Scaling Services**
```bash
# Scale specific services
docker-compose up -d --scale accounts-api=3 --scale transactions-api=2
```

### **Health Monitoring**
```bash
# Continuous health monitoring
./manage.ps1 health

# Check resource usage
docker stats
```

## 🛡️ **Security Features**

- **JWT Authentication** - Bearer token authentication for all APIs
- **CORS Configuration** - Configurable cross-origin resource sharing
- **Input Validation** - Request validation using Pydantic/Joi
- **Rate Limiting** - Configurable rate limiting per service
- **Security Headers** - Standard security headers on all responses

## 🔄 **CI/CD Integration**

This monorepo is designed for modern CI/CD workflows:

- **GitHub Actions** ready with workspace-aware workflows
- **Docker multi-stage builds** for optimized images
- **Environment promotion** - dev → staging → production
- **Automated testing** - Unit, integration, and contract tests
- **Deployment gating** - Health checks and smoke tests

## 📚 **Learning Resources**

### **Key Concepts Demonstrated**
- Microservices architecture
- Container orchestration
- API design and documentation
- Consumer-driven contracts
- Monitoring and observability
- Multi-language service development

### **Technologies Used**
- **Backend**: Python (FastAPI), Node.js (Express)
- **Frontend**: React, TypeScript
- **Data & ML**: pandas, numpy, scikit-learn, matplotlib, seaborn, plotly
- **Infrastructure**: Redis, Prometheus, Docker, Docker Compose
- **Development**: Consolidated Python requirements, npm workspaces
- **Documentation**: OpenAPI/Swagger, comprehensive Python dependency docs
- **Testing**: Jest, Pytest, Pact (contract testing)

## 🤝 **Contributing**

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes** in the appropriate workspace
4. **Test thoroughly**: `npm test`
5. **Commit changes**: `git commit -m 'Add amazing feature'`
6. **Push to branch**: `git push origin feature/amazing-feature`
7. **Open a Pull Request**

### **Development Guidelines**
- Follow existing code style in each workspace
- Add tests for new features
- Update documentation as needed
- Ensure all health checks pass

## 📄 **License**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 **Support**

- **Issues**: [GitHub Issues](https://github.com/sbmonahan/fintech-demo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/sbmonahan/fintech-demo/discussions)
- **Documentation**: See individual service README files

---

**Built with ❤️ for demonstrating modern financial technology architecture**