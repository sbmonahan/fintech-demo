# Transactions API

A comprehensive transaction management service that provides transaction ledger functionality and balance calculations for the fintech demo system. This service acts as the core transaction provider consumed by accounts, payments, cards, and loans services.

## Architecture

### Service Role
- **Pure Provider**: Does not consume other APIs
- **Port**: 7401
- **Technology**: FastAPI (Python)
- **Database**: In-memory (demo purposes)

### API Consumers
- accounts-api (balance calculations)
- payments-api (payment processing)
- cards-api (card transactions)
- loans-api (loan disbursements/payments)

## Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. Clone the repository:
```bash
git clone https://github.com/sbmonahan/transactions-api.git
cd transactions-api
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
# Copy from the shared fintech-demo/.env file
cp ../../../.env .env
```

4. Start the server:
```bash
uvicorn main:app --host 0.0.0.0 --port 7401 --reload
```

The API will be available at `http://localhost:7401`

## API Documentation

### Core Endpoints

#### Transaction Management
- `POST /api/v1/transactions` - Create new transaction
- `GET /api/v1/transactions` - List transactions with filtering
- `GET /api/v1/transactions/{transactionId}` - Get specific transaction
- `PUT /api/v1/transactions/{transactionId}` - Update transaction
- `DELETE /api/v1/transactions/{transactionId}` - Void transaction

#### Balance Operations
- `GET /api/v1/accounts/{accountId}/balance` - Calculate current balance
- `GET /api/v1/accounts/{accountId}/balance/history` - Balance history
- `POST /api/v1/accounts/{accountId}/balance/snapshot` - Create balance snapshot

#### Transaction Categories
- `GET /api/v1/transaction-types` - List available transaction types
- `GET /api/v1/categories` - List transaction categories

#### Health & Status
- `GET /health` - Service health check
- `GET /api/v1/status` - Detailed service status

### Transaction Types
- CREDIT - Money in
- DEBIT - Money out
- TRANSFER - Money moved between accounts
- FEE - Service charges
- INTEREST - Interest earned/paid
- ADJUSTMENT - Balance corrections

### API Features
- Transaction audit trail with immutable records
- Real-time balance calculation engine
- Transaction categorization and tagging
- Date range filtering and pagination
- Transaction status management (pending, completed, failed, void)

## Testing

### Unit Tests
```bash
pytest tests/
```

### Pact Contract Testing
```bash
# Install pact dependencies
pip install pact-python

# Run consumer tests (when consumers are ready)
pytest tests/pact/
```

### API Testing
```bash
# Health check
curl http://localhost:7401/health

# Create a transaction
curl -X POST "http://localhost:7401/api/v1/transactions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "accountId": "acc_123",
    "type": "CREDIT",
    "amount": 1000.00,
    "description": "Initial deposit",
    "category": "DEPOSIT"
  }'

# Get account balance
curl "http://localhost:7401/api/v1/accounts/acc_123/balance" \
  -H "Authorization: Bearer your-token"
```

## SmartBear Integration

### SwaggerHub
- **Organization**: fintech-demo
- **API Name**: transactions-api
- **Git Sync**: Enabled with this repository
- **Auto-Mock**: Available at SwaggerHub mock URL

### API Hub for Design
- Integrated with SwaggerHub for collaborative API design
- Design-first workflow with OpenAPI 3.0 specification

### PactFlow Contract Testing
- Provider verification tests for all consumer relationships
- Contract testing with accounts-api, payments-api, cards-api, loans-api
- CI/CD pipeline integration

## Development

### Local Development
```bash
# Install in development mode
pip install -e .

# Run with hot reload
uvicorn main:app --reload --port 7401

# Format code
black .

# Lint code
flake8 .
```

### Environment Variables
Required variables (from shared .env):
- `TRANSACTIONS_URL` - This service URL (http://localhost:7401)
- `JWT_SECRET_KEY` - JWT signing key
- `DATABASE_URL` - Database connection (optional, uses in-memory)

## Docker Support

```bash
# Build image
docker build -t transactions-api .

# Run container
docker run -p 7401:7401 --env-file .env transactions-api
```

## Deployment

### Production Checklist
- [ ] Set up production database
- [ ] Configure environment variables
- [ ] Set up monitoring and logging
- [ ] Configure load balancing
- [ ] Set up backup procedures

### CI/CD Pipeline
- GitHub Actions for automated testing
- SwaggerHub Git Sync for API documentation
- PactFlow integration for contract verification
- Automated deployment to staging/production

## API Specification

The complete OpenAPI 3.0 specification is available in `openapi.yaml` and automatically synced with SwaggerHub for collaborative design and documentation.

## License

This is a demo application for showcasing SmartBear tools and technologies.