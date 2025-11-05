# Payments API

A comprehensive payment processing service for the fintech demo system. This service handles payment processing, transfers, and payment method management while integrating with accounts and transactions services.

## Architecture

### Service Role
- **Consumer**: accounts-api, transactions-api
- **Port**: 7402
- **Technology**: FastAPI (Python)
- **Database**: In-memory (demo purposes)

### Service Dependencies
- accounts-api: Account validation and balance checks
- transactions-api: Transaction recording and balance updates

## Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. Clone the repository:
```bash
git clone https://github.com/sbmonahan/payments-api.git
cd payments-api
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
uvicorn main:app --host 0.0.0.0 --port 7402 --reload
```

The API will be available at `http://localhost:7402`

## API Documentation

### Core Endpoints

#### Payment Processing
- `POST /api/v1/payments` - Process payment
- `GET /api/v1/payments` - List payments
- `GET /api/v1/payments/{paymentId}` - Get payment details
- `POST /api/v1/payments/{paymentId}/refund` - Refund payment
- `POST /api/v1/payments/{paymentId}/capture` - Capture authorized payment

#### Transfers
- `POST /api/v1/transfers` - Create transfer between accounts
- `GET /api/v1/transfers` - List transfers
- `GET /api/v1/transfers/{transferId}` - Get transfer details

#### Payment Methods
- `GET /api/v1/payment-methods` - List payment methods
- `POST /api/v1/payment-methods` - Add payment method
- `DELETE /api/v1/payment-methods/{methodId}` - Remove payment method

#### Health & Status
- `GET /health` - Service health check
- `GET /api/v1/status` - Detailed service status

## Testing

### Unit Tests
```bash
pytest tests/
```

### Pact Contract Testing
```bash
pytest tests/pact/
```

### API Testing
```bash
# Health check
curl http://localhost:7402/health

# Process a payment
curl -X POST "http://localhost:7402/api/v1/payments" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "fromAccount": "acc_123",
    "toAccount": "acc_456", 
    "amount": 100.00,
    "description": "Payment for services"
  }'
```

## SmartBear Integration

- **SwaggerHub**: fintech-demo/payments-api with Git Sync
- **PactFlow**: Consumer contract testing with accounts-api and transactions-api
- **API Hub**: Collaborative API design and documentation

## License

This is a demo application for showcasing SmartBear tools and technologies.