import pytest
from fastapi.testclient import TestClient
from main import app
import os

# Set demo mode for testing
os.environ["DEMO_MODE"] = "true"
os.environ["ENABLE_MOCK_DATA"] = "true"

client = TestClient(app)

class TestLoansAPI:
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "uptime" in data
        assert "stats" in data

    def test_submit_loan_application(self):
        """Test submitting a loan application"""
        application_data = {
            "customer_id": "cust_test123",
            "loan_type": "personal",
            "requested_amount": 15000.00,
            "currency": "USD",
            "term_months": 36,
            "purpose": "Debt consolidation",
            "annual_income": 75000.00,
            "employment_status": "employed",
            "credit_score": 720
        }
        
        response = client.post("/api/v1/loans/applications", json=application_data)
        assert response.status_code == 201
        data = response.json()
        assert "loan_id" in data
        assert data["customer_id"] == "cust_test123"
        assert data["loan_type"] == "personal"
        assert data["status"] == "pending"
        
        return data["loan_id"]  # Return for use in other tests

    def test_approve_loan(self):
        """Test approving a loan"""
        # First create an application
        loan_id = self.test_submit_loan_application()
        
        approval_data = {
            "approved_amount": 15000.00,
            "interest_rate": 10.5,
            "term_months": 36,
            "monthly_payment": 487.89,
            "conditions": ["Must maintain employment"]
        }
        
        response = client.post(f"/api/v1/loans/{loan_id}/approve", json=approval_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "approved"
        assert data["approved_amount"] == 15000.00
        assert data["interest_rate"] == 10.5

    def test_list_loans(self):
        """Test listing loans"""
        response = client.get("/api/v1/loans")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "loans" in data
        assert isinstance(data["loans"], list)

    def test_get_loan_details(self):
        """Test getting loan details"""
        # Test with demo loan
        response = client.get("/api/v1/loans/loan_demo123456")
        assert response.status_code == 200
        data = response.json()
        assert data["loan_id"] == "loan_demo123456"
        assert "payment_schedule" in data

    def test_make_payment(self):
        """Test making a loan payment"""
        payment_data = {
            "amount": 487.89,
            "payment_type": "principal_and_interest",
            "account_id": "acc_demo123456"
        }
        
        response = client.post("/api/v1/loans/loan_demo123456/payments", json=payment_data)
        assert response.status_code == 201
        data = response.json()
        assert "payment_id" in data
        assert data["amount"] == 487.89
        assert data["status"] == "completed"

    def test_get_payment_schedule(self):
        """Test getting payment schedule"""
        response = client.get("/api/v1/loans/loan_demo123456/schedule")
        assert response.status_code == 200
        data = response.json()
        assert data["loan_id"] == "loan_demo123456"
        assert "schedule" in data
        assert isinstance(data["schedule"], list)

    def test_get_payment_history(self):
        """Test getting payment history"""
        response = client.get("/api/v1/loans/loan_demo123456/payments")
        assert response.status_code == 200
        data = response.json()
        assert data["loan_id"] == "loan_demo123456"
        assert "payments" in data
        assert isinstance(data["payments"], list)

    def test_request_loan_modification(self):
        """Test requesting loan modification"""
        modification_data = {
            "new_payment_amount": 400.00,
            "reason": "Financial hardship due to job loss"
        }
        
        response = client.post("/api/v1/loans/loan_demo123456/modify", json=modification_data)
        assert response.status_code == 200
        data = response.json()
        assert "modification_id" in data
        assert data["new_payment_amount"] == 400.00
        assert data["status"] == "pending"

    def test_error_handling(self):
        """Test error handling"""
        # Test non-existent loan
        response = client.get("/api/v1/loans/nonexistent")
        assert response.status_code == 404
        
        # Test invalid loan application
        invalid_data = {
            "customer_id": "test",
            "loan_type": "invalid_type",
            "requested_amount": -1000  # Invalid amount
        }
        
        response = client.post("/api/v1/loans/applications", json=invalid_data)
        assert response.status_code == 422  # Validation error

if __name__ == "__main__":
    pytest.main([__file__])