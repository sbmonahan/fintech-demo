# Cards API

A comprehensive card management service for the fintech demo system. This service handles credit/debit card lifecycle management, transactions, and security features while integrating with accounts and transactions services.

## Architecture

### Service Role
- **Consumer**: accounts-api, transactions-api
- **Port**: 7403
- **Technology**: Express.js (Node.js)
- **Database**: In-memory (demo purposes)

### Service Dependencies
- accounts-api: Account validation and linking
- transactions-api: Card transaction recording

## Quick Start

### Prerequisites
- Node.js 16+
- npm

### Installation

1. Clone the repository:
```bash
git clone https://github.com/sbmonahan/cards-api.git
cd cards-api
```

2. Install dependencies:
```bash
npm install
```

3. Set up environment variables:
```bash
# Copy from the shared fintech-demo/.env file
cp ../../../.env .env
```

4. Start the server:
```bash
npm run dev
```

The API will be available at `http://localhost:7403`

## API Documentation

### Core Endpoints

#### Card Management
- `POST /api/v1/cards` - Issue new card
- `GET /api/v1/cards` - List cards
- `GET /api/v1/cards/{cardId}` - Get card details
- `PUT /api/v1/cards/{cardId}` - Update card
- `DELETE /api/v1/cards/{cardId}` - Close card

#### Card Controls
- `POST /api/v1/cards/{cardId}/lock` - Lock card
- `POST /api/v1/cards/{cardId}/unlock` - Unlock card
- `POST /api/v1/cards/{cardId}/limits` - Set spending limits

#### Transactions
- `GET /api/v1/cards/{cardId}/transactions` - Get card transactions
- `POST /api/v1/cards/{cardId}/authorize` - Authorize transaction

#### Health & Status
- `GET /health` - Service health check
- `GET /api/v1/status` - Detailed service status

## Testing

### Unit Tests
```bash
npm test
```

### Pact Contract Testing
```bash
npm run test:pact
```

### API Testing
```bash
# Health check
curl http://localhost:7403/health

# Issue a new card
curl -X POST "http://localhost:7403/api/v1/cards" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "accountId": "acc_123",
    "cardType": "DEBIT",
    "cardHolderName": "John Doe"
  }'
```

## SmartBear Integration

- **SwaggerHub**: fintech-demo/cards-api with Git Sync
- **PactFlow**: Consumer contract testing with accounts-api and transactions-api
- **API Hub**: Collaborative API design and documentation

## Development

### Local Development
```bash
# Install dependencies
npm install

# Run in development mode
npm run dev

# Run tests
npm test
```

## License

This is a demo application for showcasing SmartBear tools and technologies.