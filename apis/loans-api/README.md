# Loans API

A comprehensive loan management service for the fintech demo system. This service handles loan applications, approvals, disbursements, and payment processing while integrating with accounts and transactions services.

## Architecture

### Service Role
- **Consumer**: accounts-api, transactions-api
- **Port**: 7404
- **Technology**: FastAPI (Python)
- **Database**: In-memory (demo purposes)

### Service Dependencies
- accounts-api: Account validation and loan account creation
- transactions-api: Loan disbursements and payment recording

## Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. Clone the repository:
```bash
git clone https://github.com/sbmonahan/loans-api.git
cd loans-api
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
uvicorn main:app --host 0.0.0.0 --port 7404 --reload
```

The API will be available at `http://localhost:7404`

## API Documentation

### Core Endpoints

#### Loan Applications
- `POST /api/v1/applications` - Submit loan application
- `GET /api/v1/applications` - List applications
- `GET /api/v1/applications/{applicationId}` - Get application details
- `POST /api/v1/applications/{applicationId}/approve` - Approve application
- `POST /api/v1/applications/{applicationId}/reject` - Reject application

#### Loan Management
- `GET /api/v1/loans` - List loans
- `GET /api/v1/loans/{loanId}` - Get loan details
- `PUT /api/v1/loans/{loanId}` - Update loan
- `POST /api/v1/loans/{loanId}/disburse` - Disburse loan funds

#### Payments & Schedules
- `GET /api/v1/loans/{loanId}/schedule` - Get payment schedule
- `POST /api/v1/loans/{loanId}/payments` - Record payment
- `GET /api/v1/loans/{loanId}/payments` - List payments
- `POST /api/v1/loans/{loanId}/payoff-quote` - Get payoff quote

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
curl http://localhost:7404/health

# Submit loan application
curl -X POST "http://localhost:7404/api/v1/applications" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "applicantId": "cust_123",
    "loanType": "PERSONAL",
    "requestedAmount": 10000.00,
    "termMonths": 36,
    "purpose": "debt consolidation"
  }'
```

## SmartBear Integration

- **SwaggerHub**: fintech-demo/loans-api with Git Sync
- **PactFlow**: Consumer contract testing with accounts-api and transactions-api
- **API Hub**: Collaborative API design and documentation

## Loan Types

- **PERSONAL** - Personal loans
- **AUTO** - Auto loans
- **HOME** - Home loans/mortgages
- **BUSINESS** - Business loans
- **STUDENT** - Student loans

## License

This is a demo application for showcasing SmartBear tools and technologies.