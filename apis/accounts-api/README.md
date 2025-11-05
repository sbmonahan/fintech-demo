# Accounts API

Financial accounts management API providing CRUD operations for customer accounts, balance inquiries, and account lifecycle management. This API also consumes the transactions-api to calculate real-time account balances.

## 🏗️ Architecture

- **Framework**: FastAPI (Python)
- **Provider**: Pure provider + consumer of transactions-api
- **Port**: 7400
- **Dependencies**: transactions-api for balance calculations

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- pip
- Shared `.env` file in `../../../.env`

### Installation & Run

```bash
# Install dependencies
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run the server
uvicorn src.provider.app:app --port 7400 --reload
```

The API will be available at `http://localhost:7400`

### API Documentation
- OpenAPI Spec: `/openapi/openapi.yaml`
- Interactive Docs: `http://localhost:7400/docs`
- ReDoc: `http://localhost:7400/redoc`

## 📋 API Endpoints

### Accounts Management
- `POST /api/v1/accounts` - Create new account
- `GET /api/v1/accounts` - List accounts (with pagination)
- `GET /api/v1/accounts/{id}` - Get account details
- `PUT/PATCH /api/v1/accounts/{id}` - Update account
- `DELETE /api/v1/accounts/{id}` - Close account

### Balance Operations
- `GET /api/v1/accounts/{id}/balance` - Get real-time balance
- `GET /api/v1/accounts/{id}/transactions` - Get account transactions (proxied)

### Search & Utilities  
- `GET /api/v1/accounts/search` - Search accounts
- `GET /api/v1/accounts/{id}/audit` - Audit log
- `POST /api/v1/accounts/{id}/lock` - Lock account
- `POST /api/v1/accounts/{id}/unlock` - Unlock account
- `GET /api/v1/health` - Health check

## 🔗 Service Dependencies

This service consumes:
- **transactions-api** (`http://localhost:7402/api/v1`) - For balance calculations and transaction history

## 🧪 Testing

### Unit Tests
```bash
pytest tests/
```

### Pact Consumer Tests
```bash
pytest contract/pact-tests/consumer/
```

### Pact Provider Verification
```bash
pytest contract/pact-tests/provider/
```

## 📝 Environment Variables

Set these in the shared `.env` file at the project root:

```env
# Service Configuration
ACCOUNTS_PORT=7400
ACCOUNTS_URL=http://localhost:7400/api/v1

# Dependencies
TRANSACTIONS_URL=http://localhost:7402/api/v1

# Database
DATABASE_URL=sqlite:///accounts.db

# Security
JWT_SECRET=your-secret-key
```

## 🔧 Development

### Project Structure
```
accounts-api/
├── openapi/
│   └── openapi.yaml          # OpenAPI 3.0 specification
├── src/
│   ├── provider/             # FastAPI application
│   │   ├── app.py           # Main application
│   │   ├── models.py        # Pydantic models
│   │   └── database.py      # Database connection
│   └── clients/             # External API clients
│       └── transactions_client.py
├── contract/
│   ├── pact-tests/
│   │   ├── consumer/        # Consumer contract tests
│   │   └── provider/        # Provider verification tests
├── tests/                   # Unit tests
├── scripts/                 # Utility scripts
├── requirements.txt         # Python dependencies
└── README.md
```

### Adding New Features
1. Update OpenAPI spec in `/openapi/openapi.yaml`
2. Implement endpoints in `/src/provider/`
3. Add corresponding tests
4. Update Pact contracts if external dependencies change

### SwaggerHub Integration
This API is automatically synchronized with SwaggerHub:
- Organization: `fintech-demo`
- Project: `fintech-demo`
- Git Sync enabled for `/openapi/openapi.yaml`

## 🚢 Deployment

### Local Development
```bash
uvicorn src.provider.app:app --port 7400 --reload
```

### Production
```bash
uvicorn src.provider.app:app --host 0.0.0.0 --port 7400
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and add tests
4. Update OpenAPI spec if needed
5. Run tests and ensure Pact contracts pass
6. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🏢 SmartBear Demo

This service is part of the SmartBear FinTech Demo showcasing:
- ✅ **SwaggerHub** - API design and documentation
- ✅ **API Hub for Design** - API lifecycle management  
- ✅ **PactFlow** - Contract testing (optional)
- ✅ **Git Sync** - Automated spec synchronization