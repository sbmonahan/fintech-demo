#!/usr/bin/env python3
"""
Simple connection test for Statement Aggregator
"""

import asyncio
import aiohttp
import sys
from datetime import datetime, date, timedelta

# API URLs
API_URLS = {
    'accounts': 'http://localhost:7400/api/v1',
    'transactions': 'http://localhost:7401/api/v1',
    'payments': 'http://localhost:7402/api/v1',
    'cards': 'http://localhost:7403/api/v1',
    'loans': 'http://localhost:7404/api/v1'
}

HEADERS = {
    'Authorization': 'Bearer demo-token',
    'Content-Type': 'application/json'
}

async def test_api_connection(service, url):
    """Test connection to a single API service"""
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
            # Test health endpoint
            health_url = url.replace('/api/v1', '/health')
            async with session.get(health_url) as response:
                if response.status == 200:
                    health_data = await response.json()
                    print(f"✅ {service.upper()} API - Healthy (uptime: {health_data.get('uptime', 0)}s)")
                    return True
                else:
                    print(f"❌ {service.upper()} API - HTTP {response.status}")
                    return False
    except Exception as e:
        print(f"❌ {service.upper()} API - Connection failed: {e}")
        return False

async def test_data_fetching():
    """Test fetching some sample data"""
    print("\n=== Testing Data Fetching ===")
    
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
            
            # Test accounts endpoint
            async with session.get(f"{API_URLS['accounts']}/accounts?limit=5") as response:
                if response.status == 200:
                    accounts = await response.json()
                    print(f"✅ Accounts: Found {len(accounts.get('accounts', []))} accounts")
                else:
                    print(f"❌ Accounts: HTTP {response.status}")
            
            # Test transactions endpoint
            async with session.get(f"{API_URLS['transactions']}/transactions?limit=5") as response:
                if response.status == 200:
                    transactions = await response.json()
                    print(f"✅ Transactions: Found {len(transactions.get('transactions', []))} transactions")
                else:
                    print(f"❌ Transactions: HTTP {response.status}")
            
            # Test loans endpoint
            async with session.get(f"{API_URLS['loans']}/loans?limit=5") as response:
                if response.status == 200:
                    loans = await response.json()
                    print(f"✅ Loans: Found {len(loans.get('loans', []))} loans")
                else:
                    print(f"❌ Loans: HTTP {response.status}")
                    
    except Exception as e:
        print(f"❌ Data fetching failed: {e}")

async def main():
    """Main test function"""
    print("🚀 Statement Aggregator Connection Test")
    print("=" * 50)
    
    # Test all API connections
    healthy_services = 0
    total_services = len(API_URLS)
    
    for service, url in API_URLS.items():
        if await test_api_connection(service, url):
            healthy_services += 1
    
    print(f"\n📊 Health Summary: {healthy_services}/{total_services} services healthy")
    
    if healthy_services == 0:
        print("❌ No APIs are available. Please start the Docker containers.")
        sys.exit(1)
    elif healthy_services < total_services:
        print("⚠️  Some APIs are unavailable. Statement generation may be limited.")
    else:
        print("✅ All APIs are healthy!")
    
    # Test data fetching if APIs are available
    if healthy_services > 0:
        await test_data_fetching()
        
        print("\n🎉 Statement Aggregator connection test completed!")
        print("The aggregator can successfully connect to the FinTech APIs.")
    
if __name__ == "__main__":
    asyncio.run(main())