#!/bin/bash
# FinTech Demo API Test Script (Bash)
# Comprehensive testing of all 5 microservices
# Usage: ./scripts/test-apis.sh

set -e

# Configuration
BASE_URL="${BASE_URL:-http://localhost}"
VERBOSE="${VERBOSE:-false}"
SKIP_CREATION="${SKIP_CREATION:-false}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# API Configuration
declare -A APIS=(
    ["accounts"]="7400"
    ["transactions"]="7401"
    ["payments"]="7402"
    ["cards"]="7403"
    ["loans"]="7404"
)

# Test Data
CUSTOMER_ID="cust_demo_$(date +%H%M%S)"
AUTH_HEADER="Authorization: Bearer demo-token"
CONTENT_TYPE="Content-Type: application/json"

# Created Resources (for cleanup/reference)
ACCOUNT_IDS=()
TRANSACTION_IDS=()
PAYMENT_IDS=()
CARD_IDS=()

# Helper Functions
log_header() {
    echo -e "\n${MAGENTA}$(printf '=%.0s' {1..60})${NC}"
    echo -e "${MAGENTA}  $1${NC}"
    echo -e "${MAGENTA}$(printf '=%.0s' {1..60})${NC}"
}

log_step() {
    echo -e "\n${CYAN}► $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# API Call Function
api_call() {
    local method="$1"
    local url="$2"
    local data="$3"
    local description="$4"
    
    if [ "$VERBOSE" = "true" ]; then
        echo -e "  ${NC}→ $method $url"
        if [ -n "$data" ]; then
            echo -e "  ${NC}→ Data: $data"
        fi
    fi
    
    local curl_cmd="curl -s -X $method"
    curl_cmd="$curl_cmd -H '$AUTH_HEADER'"
    curl_cmd="$curl_cmd -H '$CONTENT_TYPE'"
    
    if [ -n "$data" ]; then
        curl_cmd="$curl_cmd -d '$data'"
    fi
    
    curl_cmd="$curl_cmd '$url'"
    
    if response=$(eval $curl_cmd 2>/dev/null); then
        if echo "$response" | grep -q '"error"\|"detail"\|"message".*[Ee]rror'; then
            log_error "$description - API Error: $(echo "$response" | jq -r '.detail // .error // .message' 2>/dev/null || echo "Unknown error")"
            return 1
        else
            log_success "$description - Success"
            echo "$response"
            return 0
        fi
    else
        log_error "$description - Connection Failed"
        return 1
    fi
}

# Test Functions
test_health() {
    log_header "API Health Check"
    
    local healthy_count=0
    local total_count=${#APIS[@]}
    
    for api in "${!APIS[@]}"; do
        local port=${APIS[$api]}
        local url="$BASE_URL:$port/health"
        
        log_step "Testing $api API Health (Port $port)"
        
        if response=$(api_call "GET" "$url" "" "$api API Health Check"); then
            local status=$(echo "$response" | jq -r '.status // "unknown"' 2>/dev/null)
            local uptime=$(echo "$response" | jq -r '.uptime // 0' 2>/dev/null)
            
            if [ "$status" = "healthy" ]; then
                ((healthy_count++))
                log_info "Status: $status, Uptime: ${uptime}s"
            else
                log_warning "Status: $status"
            fi
            
            if [ "$VERBOSE" = "true" ] && echo "$response" | jq -e '.stats' >/dev/null 2>&1; then
                echo -e "  ${NC}Stats: $(echo "$response" | jq -c '.stats')"
            fi
        fi
    done
    
    log_info "$healthy_count out of $total_count APIs are healthy"
    
    if [ $healthy_count -eq 0 ]; then
        log_error "No APIs are healthy. Please check your Docker containers."
        echo -e "${YELLOW}Run: ./manage.ps1 status${NC}"
        exit 1
    fi
}

test_accounts_api() {
    log_header "Accounts API Testing"
    
    # Create Account 1
    log_step "Creating Test Account 1 (Checking)"
    local account_data='{
        "customer_id": "'$CUSTOMER_ID'",
        "account_type": "checking",
        "currency": "USD",
        "initial_balance": 1000.00
    }'
    
    local url="$BASE_URL:${APIS[accounts]}/api/v1/accounts"
    
    if response=$(api_call "POST" "$url" "$account_data" "Account 1 Creation"); then
        local account_id=$(echo "$response" | jq -r '.account_id')
        ACCOUNT_IDS+=("$account_id")
        log_info "Created Account ID: $account_id"
        
        # Test Account Retrieval
        log_step "Retrieving Created Account"
        api_call "GET" "$url/$account_id" "" "Account Retrieval" >/dev/null
        
        # Test Account Balance
        log_step "Checking Account Balance"
        if balance_response=$(api_call "GET" "$url/$account_id/balance" "" "Account Balance Check"); then
            local current_balance=$(echo "$balance_response" | jq -r '.current_balance.amount // 0')
            log_info "Current Balance: \$${current_balance}"
        fi
    fi
    
    # Create Account 2 for payment testing
    if [ "$SKIP_CREATION" != "true" ]; then
        log_step "Creating Test Account 2 (Savings)"
        local account_data2='{
            "customer_id": "'$CUSTOMER_ID'",
            "account_type": "savings",
            "currency": "USD",
            "initial_balance": 500.00
        }'
        
        if response=$(api_call "POST" "$url" "$account_data2" "Account 2 Creation"); then
            local account_id=$(echo "$response" | jq -r '.account_id')
            ACCOUNT_IDS+=("$account_id")
            log_info "Created Account ID: $account_id"
        fi
    fi
    
    # List All Accounts
    log_step "Listing All Accounts"
    if response=$(api_call "GET" "$url" "" "Account Listing"); then
        local total=$(echo "$response" | jq -r '.total // 0')
        log_info "Found $total total accounts"
    fi
}

test_transactions_api() {
    if [ ${#ACCOUNT_IDS[@]} -eq 0 ]; then
        log_warning "No account IDs available, skipping Transactions API tests"
        return
    fi
    
    log_header "Transactions API Testing"
    
    local account_id="${ACCOUNT_IDS[0]}"
    
    # Create Transaction
    log_step "Creating Test Transaction"
    local transaction_data='{
        "account_id": "'$account_id'",
        "transaction_type": "debit",
        "amount": 50.00,
        "currency": "USD",
        "description": "Test purchase - API validation"
    }'
    
    local url="$BASE_URL:${APIS[transactions]}/api/v1/transactions"
    
    if response=$(api_call "POST" "$url" "$transaction_data" "Transaction Creation"); then
        local transaction_id=$(echo "$response" | jq -r '.transaction_id')
        TRANSACTION_IDS+=("$transaction_id")
        log_info "Created Transaction ID: $transaction_id"
        
        # List Transactions for Account
        log_step "Listing Account Transactions"
        if response=$(api_call "GET" "$url?account_id=$account_id" "" "Transaction Listing"); then
            local total=$(echo "$response" | jq -r '.total // 0')
            log_info "Found $total transactions for account"
        fi
    fi
}

test_payments_api() {
    if [ ${#ACCOUNT_IDS[@]} -lt 2 ]; then
        log_warning "Need at least 2 accounts for payment testing, skipping"
        return
    fi
    
    log_header "Payments API Testing"
    
    local from_account="${ACCOUNT_IDS[0]}"
    local to_account="${ACCOUNT_IDS[1]}"
    
    # Create Payment
    log_step "Creating Test Payment"
    local payment_data='{
        "from_account_id": "'$from_account'",
        "to_account_id": "'$to_account'",
        "amount": 25.00,
        "currency": "USD",
        "payment_type": "transfer",
        "description": "Test payment - API validation"
    }'
    
    local url="$BASE_URL:${APIS[payments]}/api/v1/payments"
    
    if response=$(api_call "POST" "$url" "$payment_data" "Payment Creation"); then
        local payment_id=$(echo "$response" | jq -r '.payment_id')
        PAYMENT_IDS+=("$payment_id")
        log_info "Created Payment ID: $payment_id"
        
        # List Payments
        log_step "Listing All Payments"
        if response=$(api_call "GET" "$url" "" "Payment Listing"); then
            local total=$(echo "$response" | jq -r '.total // 0')
            log_info "Found $total total payments"
        fi
    fi
}

test_cards_api() {
    if [ ${#ACCOUNT_IDS[@]} -eq 0 ]; then
        log_warning "No account IDs available, skipping Cards API tests"
        return
    fi
    
    log_header "Cards API Testing"
    
    local account_id="${ACCOUNT_IDS[0]}"
    
    # Create Card
    log_step "Creating Test Card"
    local card_data='{
        "account_id": "'$account_id'",
        "card_type": "debit",
        "cardholder_name": "John Demo"
    }'
    
    local url="$BASE_URL:${APIS[cards]}/api/v1/cards"
    
    if response=$(api_call "POST" "$url" "$card_data" "Card Creation"); then
        local card_id=$(echo "$response" | jq -r '.card_id')
        CARD_IDS+=("$card_id")
        local card_number=$(echo "$response" | jq -r '.card_number')
        log_info "Created Card ID: $card_id, Number: $card_number"
        
        # List Cards
        log_step "Listing All Cards"
        if response=$(api_call "GET" "$url" "" "Card Listing"); then
            local total=$(echo "$response" | jq -r '.total // 0')
            log_info "Found $total total cards"
        fi
    fi
}

test_loans_api() {
    log_header "Loans API Testing"
    
    # List Loans
    log_step "Listing Current Loans"
    local url="$BASE_URL:${APIS[loans]}/api/v1/loans"
    
    if response=$(api_call "GET" "$url" "" "Loan Listing"); then
        local total=$(echo "$response" | jq -r '.total // 0')
        log_info "Loans API responding correctly (found $total loans)"
    fi
}

show_summary() {
    log_header "Test Summary Report"
    
    echo -e "\n${CYAN}📊 Created Resources:${NC}"
    echo -e "  • Accounts: ${#ACCOUNT_IDS[@]}"
    echo -e "  • Transactions: ${#TRANSACTION_IDS[@]}"
    echo -e "  • Payments: ${#PAYMENT_IDS[@]}"
    echo -e "  • Cards: ${#CARD_IDS[@]}"
    
    if [ "$VERBOSE" = "true" ] && [ ${#ACCOUNT_IDS[@]} -gt 0 ]; then
        echo -e "\n${CYAN}🔗 Resource IDs:${NC}"
        echo -e "  Account IDs: $(IFS=', '; echo "${ACCOUNT_IDS[*]}")"
        [ ${#TRANSACTION_IDS[@]} -gt 0 ] && echo -e "  Transaction IDs: $(IFS=', '; echo "${TRANSACTION_IDS[*]}")"
        [ ${#PAYMENT_IDS[@]} -gt 0 ] && echo -e "  Payment IDs: $(IFS=', '; echo "${PAYMENT_IDS[*]}")"
        [ ${#CARD_IDS[@]} -gt 0 ] && echo -e "  Card IDs: $(IFS=', '; echo "${CARD_IDS[*]}")"
    fi
    
    echo -e "\n${GREEN}🎉 API Testing Complete!${NC}"
}

# Main execution
main() {
    echo -e "${MAGENTA}🚀 FinTech Demo API Test Suite${NC}"
    echo -e "${NC}Testing all 5 microservices with comprehensive validation\n"
    
    # Check dependencies
    if ! command -v jq &> /dev/null; then
        log_warning "jq is not installed. JSON parsing will be limited."
        echo -e "${YELLOW}Install jq for better output formatting:${NC}"
        echo -e "  • Ubuntu/Debian: sudo apt-get install jq"
        echo -e "  • macOS: brew install jq"
        echo -e "  • Windows: Install via chocolatey or download from https://jqlang.github.io/jq/"
    fi
    
    # Run tests
    test_health
    
    if [ "$SKIP_CREATION" != "true" ]; then
        test_accounts_api
        test_transactions_api
        test_payments_api
        test_cards_api
    fi
    
    test_loans_api
    show_summary
}

# Handle command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-creation)
            SKIP_CREATION="true"
            shift
            ;;
        --verbose|-v)
            VERBOSE="true"
            shift
            ;;
        --base-url)
            BASE_URL="$2"
            shift 2
            ;;
        --help|-h)
            echo "Usage: $0 [options]"
            echo "Options:"
            echo "  --skip-creation    Skip resource creation tests"
            echo "  --verbose, -v      Enable verbose output"
            echo "  --base-url URL     Set base URL (default: http://localhost)"
            echo "  --help, -h         Show this help"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Run main function if script is executed (not sourced)
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main
fi