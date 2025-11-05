"""
Tests for Accounts API
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert "version" in data

def test_create_account():
    """Test account creation"""
    account_data = {
        "customer_id": "test_customer_123",
        "account_type": "checking",
        "currency": "USD",
        "initial_balance": 1000.0
    }
    
    response = client.post(
        "/api/v1/accounts",
        json=account_data,
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == "test_customer_123"
    assert data["account_type"] == "checking"
    assert data["currency"] == "USD"
    assert data["balance"]["amount"] == 1000.0
    assert "account_id" in data
    assert "account_number" in data

def test_list_accounts():
    """Test listing accounts"""
    response = client.get(
        "/api/v1/accounts",
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "accounts" in data
    assert isinstance(data["accounts"], list)

def test_get_account_not_found():
    """Test getting non-existent account"""
    response = client.get(
        "/api/v1/accounts/nonexistent",
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert response.status_code == 404

def test_unauthorized_access():
    """Test unauthorized access"""
    response = client.get("/api/v1/accounts")
    assert response.status_code == 403

def test_get_account_balance():
    """Test getting account balance"""
    # First create an account
    account_data = {
        "customer_id": "balance_test_customer",
        "account_type": "savings",
        "currency": "USD",
        "initial_balance": 500.0
    }
    
    create_response = client.post(
        "/api/v1/accounts",
        json=account_data,
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert create_response.status_code == 201
    account_id = create_response.json()["account_id"]
    
    # Get balance
    balance_response = client.get(
        f"/api/v1/accounts/{account_id}/balance",
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert balance_response.status_code == 200
    balance_data = balance_response.json()
    assert balance_data["account_id"] == account_id
    assert "current_balance" in balance_data
    assert "available_balance" in balance_data

def test_lock_unlock_account():
    """Test locking and unlocking account"""
    # First create an account
    account_data = {
        "customer_id": "lock_test_customer",
        "account_type": "checking",
        "currency": "USD",
        "initial_balance": 100.0
    }
    
    create_response = client.post(
        "/api/v1/accounts",
        json=account_data,
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert create_response.status_code == 201
    account_id = create_response.json()["account_id"]
    
    # Lock account
    lock_response = client.post(
        f"/api/v1/accounts/{account_id}/lock",
        json={"reason": "Testing lock functionality"},
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert lock_response.status_code == 200
    locked_account = lock_response.json()
    assert locked_account["locked_until"] is not None
    
    # Unlock account
    unlock_response = client.post(
        f"/api/v1/accounts/{account_id}/unlock",
        headers={"Authorization": "Bearer demo-token"}
    )
    
    assert unlock_response.status_code == 200
    unlocked_account = unlock_response.json()
    assert unlocked_account["locked_until"] is None