# FinTech Demo - Docker Setup

This directory contains the complete FinTech demo system with 5 microservices and consumer applications, all orchestrated using Docker Compose.

## 🏗️ Architecture

### Core API Services (Ports 7400-7404)
- **Accounts API** (7400) - Account management (Python/FastAPI)
- **Transactions API** (7401) - Transaction processing (Python/FastAPI)
- **Payments API** (7402) - Payment processing (Node.js/Express)
- **Cards API** (7403) - Card management (Node.js/Express)
- **Loans API** (7404) - Loan processing (Python/FastAPI)

### Consumer Applications
- **Web Portal** (3000) - React frontend
- **Statement Aggregator** - Financial statement generation
- **Ops CLI** - Operations management CLI
- **Risk Engine** - Risk assessment service
- **Reconciliation Batch** - Data reconciliation

## 🚀 Quick Start

### Prerequisites
- Docker Desktop
- Docker Compose v2+
- 8GB+ RAM recommended

### Start Core APIs Only
```bash
# Using PowerShell script (Windows)
.\manage.ps1 build
.\manage.ps1 start-apis

# Using Docker Compose directly
docker-compose build
docker-compose up -d accounts-api transactions-api payments-api cards-api loans-api
```

### Start All Services
```bash
# Using PowerShell script
.\manage.ps1 start-all

# Using Docker Compose directly
docker-compose --profile consumers up -d
```

### Development Mode (Hot Reload)
```bash
# Using PowerShell script
.\manage.ps1 dev

# Using Docker Compose directly
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

## 🔧 Management Scripts

### PowerShell (Windows)
```powershell
.\manage.ps1 [command]
```

### Available Commands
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

## 🏥 Health Checks

Check if all services are running:
```bash
# Using management script
.\manage.ps1 health

# Manual checks
curl http://localhost:7400/health  # Accounts
curl http://localhost:7401/health  # Transactions
curl http://localhost:7402/health  # Payments
curl http://localhost:7403/health  # Cards
curl http://localhost:7404/health  # Loans
```

## 📊 Monitoring

### Service Status
```bash
.\manage.ps1 status
```

### View Logs
```bash
# All services
.\manage.ps1 logs

# Specific service
.\manage.ps1 logs accounts-api
```

### Resource Usage
```bash
docker stats
```

## 🌐 API Documentation

Once services are running, access API documentation:

- **Accounts API**: http://localhost:7400/docs
- **Transactions API**: http://localhost:7401/docs  
- **Payments API**: http://localhost:7402/docs
- **Cards API**: http://localhost:7403/docs
- **Loans API**: http://localhost:7404/docs

## 🔗 Service Dependencies

```mermaid
graph TD
    A[Accounts API] --> B[Transactions API]
    B --> C[Payments API]
    B --> D[Cards API]
    A --> E[Loans API]
    
    F[Web Portal] --> A
    F --> B
    F --> C
    F --> D
    F --> E
    
    G[Statement Aggregator] --> A
    G --> B
    G --> C
    G --> D
    G --> E
```

## 📁 File Structure

```
fintech-demo/
├── docker-compose.yml          # Main compose file
├── docker-compose.dev.yml      # Development overrides
├── docker-compose.prod.yml     # Production overrides
├── manage.ps1                  # PowerShell management script
├── manage.sh                   # Bash management script
├── apis/
│   ├── accounts-api/
│   ├── transactions-api/
│   ├── payments-api/
│   ├── cards-api/
│   └── loans-api/
└── consumers/
    ├── web-portal-consumer/
    ├── statement-aggregator/
    ├── ops-cli/
    ├── risk-engine/
    └── reconciliation-batch/
```

## 🛠️ Troubleshooting

### Port Conflicts
If ports are already in use:
```bash
# Check what's using the ports
netstat -ano | findstr :7400

# Stop conflicting processes or change ports in docker-compose.yml
```

### Memory Issues
```bash
# Increase Docker memory limit in Docker Desktop settings
# Recommended: 8GB+ RAM

# Or reduce services
.\manage.ps1 start-apis  # Start only core APIs
```

### Container Issues
```bash
# Restart all services
.\manage.ps1 restart

# Complete cleanup and rebuild
.\manage.ps1 cleanup
.\manage.ps1 build
.\manage.ps1 start-apis
```

### Network Issues
```bash
# Recreate network
docker network rm fintech-demo-network
.\manage.ps1 restart
```

## 🔒 Security Notes

- Demo tokens are used for authentication
- CORS is enabled for all origins in demo mode
- For production, update JWT secrets and disable demo mode
- Use proper secrets management in production

## 📈 Performance Optimization

- Services are configured with resource limits
- Health checks ensure service availability
- Use production mode for better performance
- Consider using Docker Swarm or Kubernetes for scaling

## 🤝 Contributing

1. Make changes to individual service code
2. Test with development mode: `.\manage.ps1 dev`
3. Rebuild containers: `.\manage.ps1 build`
4. Update documentation as needed