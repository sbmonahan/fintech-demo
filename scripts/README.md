# Scripts

This directory contains utility scripts for managing and testing the FinTech Demo APIs.

## Scripts Overview

### `test-apis.ps1` (PowerShell)
Comprehensive API testing script for Windows environments.

**Usage:**
```powershell
# Basic testing (all APIs)
./scripts/test-apis.ps1

# Verbose output
./scripts/test-apis.ps1 -Verbose

# Skip resource creation (health checks only)
./scripts/test-apis.ps1 -SkipCreation

# Custom base URL
./scripts/test-apis.ps1 -BaseUrl "http://docker-host"
```

**Features:**
- Health checks for all 5 APIs
- Creates test accounts, transactions, payments, and cards
- Comprehensive error handling and reporting
- Colored output for easy readability
- Resource cleanup tracking

### `test-apis.sh` (Bash)
Cross-platform API testing script for Linux/macOS environments.

**Usage:**
```bash
# Make executable (first time)
chmod +x scripts/test-apis.sh

# Basic testing
./scripts/test-apis.sh

# Verbose output
./scripts/test-apis.sh --verbose

# Skip resource creation
./scripts/test-apis.sh --skip-creation

# Custom base URL
./scripts/test-apis.sh --base-url "http://docker-host"
```

**Dependencies:**
- `curl` - For API calls
- `jq` - For JSON parsing (optional but recommended)

## API Endpoints Tested

### Port Mapping
- **Accounts API**: `http://localhost:7400`
- **Transactions API**: `http://localhost:7401`
- **Payments API**: `http://localhost:7402`
- **Cards API**: `http://localhost:7403`
- **Loans API**: `http://localhost:7404`

### Test Coverage
1. **Health Checks** - Verify all APIs are running
2. **Accounts** - Create checking/savings accounts
3. **Transactions** - Create debit transactions
4. **Payments** - Transfer between accounts
5. **Cards** - Issue debit cards
6. **Loans** - List existing loans

## Prerequisites

Before running the tests:

1. **Start the APIs:**
   ```powershell
   # Using the management script
   ./manage.ps1 start
   
   # Or using docker-compose directly
   docker-compose up -d
   ```

2. **Verify containers are running:**
   ```powershell
   ./manage.ps1 status
   ```

## Environment Variables

Both scripts support these environment variables:

- `BASE_URL` - Base URL for APIs (default: `http://localhost`)
- `VERBOSE` - Enable verbose output (default: `false`)
- `SKIP_CREATION` - Skip resource creation tests (default: `false`)

**Example:**
```bash
export BASE_URL="http://192.168.1.100"
export VERBOSE="true"
./scripts/test-apis.sh
```

## Troubleshooting

### Common Issues

1. **Connection Refused**
   - Ensure Docker containers are running: `docker-compose ps`
   - Check port mappings: `docker-compose logs <service-name>`

2. **API Errors**
   - Use verbose mode to see detailed request/response data
   - Check API logs: `docker-compose logs -f <api-name>`

3. **Missing Dependencies**
   - Install `jq` for better JSON parsing
   - Ensure `curl` is available in your PATH

### Debugging

For detailed debugging:
```powershell
# PowerShell - Enable verbose output
./scripts/test-apis.ps1 -Verbose

# Bash - Enable verbose output and show all curl details
VERBOSE=true ./scripts/test-apis.sh --verbose
```

## Integration with CI/CD

These scripts can be integrated into CI/CD pipelines:

```yaml
# GitHub Actions example
- name: Test APIs
  run: |
    ./scripts/test-apis.sh --skip-creation
  env:
    BASE_URL: "http://localhost"
```

## Output Explanation

The scripts provide colored output with the following indicators:

- 🟢 **Green ✅** - Successful operations
- 🟡 **Yellow ⚠️** - Warnings (non-critical issues)
- 🔴 **Red ❌** - Errors (test failures)
- 🔵 **Blue ℹ️** - Information (status updates)
- 🟣 **Purple ►** - Step indicators

## Resource Management

Both scripts track created resources (accounts, transactions, etc.) for:
- Reference in subsequent tests
- Potential cleanup operations
- Summary reporting

Resource IDs are displayed in the final summary when using verbose mode.