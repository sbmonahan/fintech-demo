# Simple API Test Script
param(
    [string]$BaseUrl = "http://localhost",
    [switch]$SkipCreation
)

Write-Host "=== FinTech API Test Suite ===" -ForegroundColor Green

# Test Health Endpoints
Write-Host "`nTesting API Health..." -ForegroundColor Yellow

$apis = @{
    "Accounts" = 7400
    "Transactions" = 7401
    "Payments" = 7402
    "Cards" = 7403
    "Loans" = 7404
}

$healthyCount = 0
foreach ($api in $apis.Keys) {
    $port = $apis[$api]
    $url = "$BaseUrl`:$port/health"
    
    try {
        $response = Invoke-RestMethod -Uri $url -TimeoutSec 5
        if ($response.status -eq "healthy") {
            Write-Host "[OK] $api API (Port $port) - Healthy" -ForegroundColor Green
            $healthyCount++
        } else {
            Write-Host "[WARN] $api API (Port $port) - $($response.status)" -ForegroundColor Yellow
        }
    }
    catch {
        Write-Host "[ERROR] $api API (Port $port) - Connection Failed" -ForegroundColor Red
    }
}

Write-Host "`n$healthyCount out of $($apis.Count) APIs are healthy" -ForegroundColor Cyan

if ($healthyCount -eq 0) {
    Write-Host "No APIs are running. Start them with: ./manage.ps1 start" -ForegroundColor Red
    exit 1
}

# Skip creation tests if requested
if ($SkipCreation) {
    Write-Host "`nSkipping creation tests as requested." -ForegroundColor Yellow
    exit 0
}

# Simple Creation Tests
Write-Host "`nRunning Simple Creation Tests..." -ForegroundColor Yellow

$customerId = "test_$(Get-Date -Format 'HHmmss')"
$headers = @{
    "Authorization" = "Bearer demo-token"
    "Content-Type" = "application/json"
}

# Test Account Creation
try {
    $accountData = @{
        customer_id = $customerId
        account_type = "checking"
        currency = "USD"
        initial_balance = 1000.00
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Uri "$BaseUrl`:7400/api/v1/accounts" -Method POST -Headers $headers -Body $accountData
    Write-Host "[OK] Created Account: $($response.account_id)" -ForegroundColor Green
    $accountId = $response.account_id
}
catch {
    Write-Host "[ERROR] Account Creation Failed: $($_.Exception.Message)" -ForegroundColor Red
    $accountId = $null
}

# Test Transaction Creation (if account exists)
if ($accountId) {
    try {
        $transactionData = @{
            account_id = $accountId
            transaction_type = "debit"
            amount = 50.00
            currency = "USD"
            description = "Test transaction"
        } | ConvertTo-Json

        $response = Invoke-RestMethod -Uri "$BaseUrl`:7401/api/v1/transactions" -Method POST -Headers $headers -Body $transactionData
        Write-Host "[OK] Created Transaction: $($response.transaction_id)" -ForegroundColor Green
    }
    catch {
        Write-Host "[ERROR] Transaction Creation Failed: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test Card Creation (if account exists)
if ($accountId) {
    try {
        $cardData = @{
            account_id = $accountId
            card_type = "debit"
            cardholder_name = "Test User"
        } | ConvertTo-Json

        $response = Invoke-RestMethod -Uri "$BaseUrl`:7403/api/v1/cards" -Method POST -Headers $headers -Body $cardData
        Write-Host "[OK] Created Card: $($response.card_id)" -ForegroundColor Green
    }
    catch {
        Write-Host "[ERROR] Card Creation Failed: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host "`n=== Test Complete ===" -ForegroundColor Green