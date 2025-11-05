# Operations CLI for FinTech Demo System

A comprehensive command-line interface for managing the FinTech demo system. This CLI provides operations teams with tools to manage accounts, transactions, payments, cards, and loans across all services.

## Features

- **Service Health Monitoring**: Check the health of all API services
- **Account Management**: List, create, and manage customer accounts
- **Transaction Operations**: View and create transactions
- **Payment Processing**: Monitor and manage payments
- **Card Management**: Issue and manage customer cards
- **Loan Operations**: Handle loan applications and approvals
- **Batch Operations**: Perform bulk operations across services
- **Data Export/Import**: Export system data for analysis and reporting

## Installation

```bash
npm install
cp .env.example .env
# Edit .env with your service URLs and configuration
```

## Usage

### Basic Commands

```bash
# Check service health
./fintech-ops health

# List all accounts
./fintech-ops accounts list

# Create new account interactively
./fintech-ops accounts create

# Get account balance
./fintech-ops accounts balance <account-id>

# List transactions
./fintech-ops transactions list --limit 20

# Create transaction
./fintech-ops transactions create

# List payments
./fintech-ops payments list --status pending

# Export data
./fintech-ops export accounts --output accounts.json
```

### Advanced Operations

```bash
# Filter accounts by customer
./fintech-ops accounts list --customer cust_123

# Filter transactions by account and type
./fintech-ops transactions list --account acc_123 --type credit

# Batch lock accounts (with confirmation)
./fintech-ops batch-lock-accounts --customer cust_123 --reason "Security review"

# Export filtered data
./fintech-ops export transactions --limit 5000 --output monthly_transactions.json
```

## Configuration

The CLI can be configured via environment variables or `.env` file:

- `ACCOUNTS_URL`: Accounts service URL (default: http://localhost:7400/api/v1)
- `TRANSACTIONS_URL`: Transactions service URL (default: http://localhost:7401/api/v1)
- `PAYMENTS_URL`: Payments service URL (default: http://localhost:7402/api/v1)
- `CARDS_URL`: Cards service URL (default: http://localhost:7403/api/v1)
- `LOANS_URL`: Loans service URL (default: http://localhost:7404/api/v1)
- `DEMO_TOKEN`: Authentication token (default: Bearer demo-token)

## Command Reference

### Health Commands
- `health` - Check health of all services

### Account Commands
- `accounts list [options]` - List accounts
  - `-l, --limit <number>` - Limit results (default: 20)
  - `-c, --customer <id>` - Filter by customer ID
- `accounts create` - Create account interactively
- `accounts balance <accountId>` - Get account balance details

### Transaction Commands
- `transactions list [options]` - List transactions
  - `-a, --account <id>` - Filter by account ID
  - `-l, --limit <number>` - Limit results (default: 10)
  - `-t, --type <type>` - Filter by type (credit/debit)
- `transactions create` - Create transaction interactively

### Payment Commands
- `payments list [options]` - List payments
  - `-l, --limit <number>` - Limit results (default: 10)
  - `-s, --status <status>` - Filter by payment status

### Export Commands
- `export <type> [options]` - Export data to JSON
  - Types: accounts, transactions, payments, cards, loans
  - `-o, --output <file>` - Output file path
  - `-l, --limit <number>` - Limit records (default: 1000)

### Batch Commands
- `batch-lock-accounts [options]` - Lock multiple accounts
  - `-c, --customer <id>` - Customer ID filter
  - `-r, --reason <reason>` - Lock reason

## Output Features

- **Colored Output**: Status indicators and error messages with colors
- **Table Formatting**: Clean tabular display of data
- **Progress Indicators**: Spinners for long-running operations
- **Interactive Prompts**: User-friendly input collection
- **Export Capabilities**: JSON export for integration with other tools

## Error Handling

The CLI includes comprehensive error handling:
- Network timeout and connectivity errors
- API authentication and authorization errors
- Invalid input validation
- Service unavailability handling
- Graceful fallbacks for partial failures

## Development

```bash
# Run in development mode
npm run dev

# Run tests
npm test

# Lint code
npm run lint

# Build for production
npm run build
```

## Examples

### Daily Operations Workflow

```bash
# 1. Check system health
./fintech-ops health

# 2. Review recent transactions
./fintech-ops transactions list --limit 50

# 3. Check pending payments
./fintech-ops payments list --status pending

# 4. Export daily report
./fintech-ops export transactions --output daily_transactions.json
```

### Customer Support Workflow

```bash
# 1. Find customer accounts
./fintech-ops accounts list --customer cust_123

# 2. Check account balance
./fintech-ops accounts balance acc_456

# 3. Review account transactions
./fintech-ops transactions list --account acc_456 --limit 20

# 4. Check payment history
./fintech-ops payments list --limit 10
```

### Security Operations

```bash
# 1. Lock suspicious accounts
./fintech-ops batch-lock-accounts --customer cust_suspicious --reason "Security review"

# 2. Export audit data
./fintech-ops export accounts --output security_audit.json
```

## Integration

The CLI is designed to integrate with:
- **Monitoring Systems**: Health check outputs can be consumed by monitoring tools
- **Reporting Systems**: JSON exports can be imported into BI tools
- **Automation Scripts**: Commands can be scripted for automated operations
- **CI/CD Pipelines**: Health checks can validate deployments

## Security

- **Token Authentication**: Secure API access with Bearer tokens
- **Input Validation**: Comprehensive validation of all user inputs
- **Confirmation Prompts**: Destructive operations require confirmation
- **Audit Logging**: All operations are logged for audit purposes

This CLI tool provides operations teams with comprehensive control over the FinTech demo system while maintaining security and ease of use.