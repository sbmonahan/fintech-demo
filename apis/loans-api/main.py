"""
Loans API - FastAPI Implementation
Loan management service for the fintech demo system
"""

from fastapi import FastAPI, HTTPException, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta
from enum import Enum
import os
import logging
import httpx
import jwt
import json
from decimal import Decimal
import asyncio

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Environment variables
PORT = int(os.getenv("LOANS_PORT", "7404"))
JWT_SECRET = os.getenv("JWT_SECRET", "demo-jwt-secret-key")
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"
ACCOUNTS_URL = os.getenv("ACCOUNTS_URL", "http://localhost:7400/api/v1")
TRANSACTIONS_URL = os.getenv("TRANSACTIONS_URL", "http://localhost:7401/api/v1")
ENABLE_MOCK_DATA = os.getenv("ENABLE_MOCK_DATA", "false").lower() == "true"

# FastAPI app
app = FastAPI(
    title="Loans API",
    description="Loan management service for the fintech demo system",
    version="1.0.0",
    docs_url="/docs" if DEMO_MODE else None,
    redoc_url="/redoc" if DEMO_MODE else None
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if DEMO_MODE else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication
security = HTTPBearer(auto_error=False)

async def authenticate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if DEMO_MODE:
        return {"user_id": "demo_user", "permissions": ["*"]}
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is required"
        )
    
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

# Enums
class LoanStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    ACTIVE = "active"
    CLOSED = "closed"
    DEFAULTED = "defaulted"
    CANCELLED = "cancelled"

class LoanType(str, Enum):
    PERSONAL = "personal"
    MORTGAGE = "mortgage"
    AUTO = "auto"
    BUSINESS = "business"
    STUDENT = "student"
    CREDIT_LINE = "credit_line"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    LATE = "late"

class PaymentType(str, Enum):
    PRINCIPAL = "principal"
    INTEREST = "interest"
    PRINCIPAL_AND_INTEREST = "principal_and_interest"
    PENALTY = "penalty"

# Models
class LoanApplication(BaseModel):
    customer_id: str = Field(..., description="Customer ID")
    loan_type: LoanType = Field(..., description="Type of loan")
    requested_amount: float = Field(..., gt=0, description="Requested loan amount")
    currency: str = Field("USD", pattern=r"^[A-Z]{3}$", description="Currency code")
    term_months: int = Field(..., gt=0, le=480, description="Loan term in months")
    purpose: str = Field(..., min_length=1, max_length=500, description="Loan purpose")
    annual_income: float = Field(..., gt=0, description="Applicant annual income")
    employment_status: str = Field(..., description="Employment status")
    credit_score: Optional[int] = Field(None, ge=300, le=850, description="Credit score")
    collateral_value: Optional[float] = Field(None, ge=0, description="Collateral value")
    
    class Config:
        schema_extra = {
            "example": {
                "customer_id": "cust_123456",
                "loan_type": "personal",
                "requested_amount": 15000.00,
                "currency": "USD",
                "term_months": 36,
                "purpose": "Debt consolidation",
                "annual_income": 75000.00,
                "employment_status": "employed",
                "credit_score": 720,
                "collateral_value": None
            }
        }

class LoanApproval(BaseModel):
    approved_amount: float = Field(..., gt=0, description="Approved loan amount")
    interest_rate: float = Field(..., gt=0, le=50, description="Annual interest rate")
    term_months: int = Field(..., gt=0, le=480, description="Approved term in months")
    monthly_payment: float = Field(..., gt=0, description="Monthly payment amount")
    conditions: Optional[List[str]] = Field(None, description="Loan conditions")

class PaymentRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Payment amount")
    payment_type: PaymentType = Field(PaymentType.PRINCIPAL_AND_INTEREST, description="Type of payment")
    payment_date: Optional[date] = Field(None, description="Scheduled payment date")
    account_id: str = Field(..., description="Account ID for payment source")

class LoanModificationRequest(BaseModel):
    new_payment_amount: Optional[float] = Field(None, gt=0, description="New monthly payment amount")
    payment_deferral_months: Optional[int] = Field(None, ge=0, le=12, description="Number of months to defer payments")
    reason: str = Field(..., min_length=1, max_length=1000, description="Reason for modification")

# In-memory storage (demo purposes)
loans_db: Dict[str, Dict] = {}
payments_db: Dict[str, List[Dict]] = {}
schedules_db: Dict[str, List[Dict]] = {}
loan_counter = 1
startup_time = datetime.now()

# Helper functions
def generate_loan_id() -> str:
    return f"loan_{os.urandom(6).hex()}"

def generate_payment_id() -> str:
    return f"pmt_{os.urandom(6).hex()}"

def calculate_monthly_payment(principal: float, annual_rate: float, months: int) -> float:
    """Calculate monthly payment using loan formula"""
    if annual_rate == 0:
        return principal / months
    
    monthly_rate = annual_rate / 12 / 100
    payment = principal * (monthly_rate * (1 + monthly_rate) ** months) / ((1 + monthly_rate) ** months - 1)
    return round(payment, 2)

def calculate_interest_rate(credit_score: Optional[int], loan_type: LoanType, amount: float) -> float:
    """Calculate interest rate based on credit score and loan type"""
    base_rates = {
        LoanType.PERSONAL: 12.0,
        LoanType.MORTGAGE: 4.5,
        LoanType.AUTO: 6.0,
        LoanType.BUSINESS: 8.0,
        LoanType.STUDENT: 5.5,
        LoanType.CREDIT_LINE: 15.0
    }
    
    base_rate = base_rates.get(loan_type, 10.0)
    
    # Adjust based on credit score
    if credit_score:
        if credit_score >= 750:
            base_rate -= 2.0
        elif credit_score >= 700:
            base_rate -= 1.0
        elif credit_score >= 650:
            base_rate -= 0.5
        elif credit_score < 600:
            base_rate += 3.0
        elif credit_score < 650:
            base_rate += 1.5
    
    # Adjust based on amount (higher amounts get better rates for some loan types)
    if loan_type in [LoanType.MORTGAGE, LoanType.BUSINESS] and amount > 100000:
        base_rate -= 0.5
    
    return max(base_rate, 2.0)  # Minimum 2% rate

def generate_payment_schedule(loan_id: str, principal: float, annual_rate: float, months: int, start_date: date) -> List[Dict]:
    """Generate amortization schedule"""
    schedule = []
    monthly_payment = calculate_monthly_payment(principal, annual_rate, months)
    monthly_rate = annual_rate / 12 / 100
    remaining_balance = principal
    
    for i in range(months):
        payment_date = start_date + timedelta(days=30 * i)  # Approximate monthly
        
        interest_payment = remaining_balance * monthly_rate
        principal_payment = monthly_payment - interest_payment
        
        # Adjust final payment
        if i == months - 1:
            principal_payment = remaining_balance
            monthly_payment = principal_payment + interest_payment
        
        remaining_balance -= principal_payment
        
        payment = {
            "payment_number": i + 1,
            "due_date": payment_date.isoformat(),
            "total_payment": round(monthly_payment, 2),
            "principal_payment": round(principal_payment, 2),
            "interest_payment": round(interest_payment, 2),
            "remaining_balance": round(max(remaining_balance, 0), 2),
            "status": PaymentStatus.PENDING
        }
        schedule.append(payment)
    
    return schedule

async def verify_account(account_id: str) -> Optional[Dict]:
    """Verify account exists and get details"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{ACCOUNTS_URL}/accounts/{account_id}",
                headers={"Authorization": "Bearer demo-token"}
            )
            return response.json() if response.status_code == 200 else None
    except Exception as e:
        logger.warning(f"Failed to verify account {account_id}: {e}")
        return None

async def create_transaction(loan_id: str, account_id: str, amount: float, description: str):
    """Create transaction record"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(
                f"{TRANSACTIONS_URL}/transactions",
                headers={"Authorization": "Bearer demo-token"},
                json={
                    "account_id": account_id,
                    "transaction_type": "credit",  # Loan disbursement is credit to account
                    "amount": amount,
                    "currency": "USD",
                    "description": description,
                    "reference": loan_id
                }
            )
    except Exception as e:
        logger.error(f"Failed to create transaction for loan {loan_id}: {e}")

# Routes

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    uptime = int((datetime.now() - startup_time).total_seconds())
    
    stats = {
        "total_loans": len(loans_db),
        "active_loans": len([l for l in loans_db.values() if l["status"] == LoanStatus.ACTIVE]),
        "pending_applications": len([l for l in loans_db.values() if l["status"] == LoanStatus.PENDING]),
        "total_payments": sum(len(payments) for payments in payments_db.values())
    }
    
    return {
        "status": "healthy",
        "version": "1.0.0",
        "uptime": uptime,
        "stats": stats,
        "timestamp": datetime.now()
    }

@app.post("/api/v1/loans/applications", status_code=status.HTTP_201_CREATED)
async def submit_loan_application(
    application: LoanApplication,
    current_user: dict = Depends(authenticate_token)
):
    """Submit a new loan application"""
    try:
        loan_id = generate_loan_id()
        now = datetime.now()
        
        # Calculate suggested interest rate
        interest_rate = calculate_interest_rate(
            application.credit_score,
            application.loan_type,
            application.requested_amount
        )
        
        loan = {
            "loan_id": loan_id,
            "customer_id": application.customer_id,
            "loan_type": application.loan_type,
            "requested_amount": application.requested_amount,
            "currency": application.currency,
            "term_months": application.term_months,
            "purpose": application.purpose,
            "annual_income": application.annual_income,
            "employment_status": application.employment_status,
            "credit_score": application.credit_score,
            "collateral_value": application.collateral_value,
            "status": LoanStatus.PENDING,
            "suggested_interest_rate": interest_rate,
            "application_date": now,
            "created_at": now,
            "updated_at": now
        }
        
        loans_db[loan_id] = loan
        logger.info(f"Submitted loan application {loan_id} for customer {application.customer_id}")
        
        return loan
    
    except Exception as e:
        logger.error(f"Error submitting loan application: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to submit loan application"
        )

@app.post("/api/v1/loans/{loan_id}/approve", status_code=status.HTTP_200_OK)
async def approve_loan(
    loan_id: str,
    approval: LoanApproval,
    current_user: dict = Depends(authenticate_token)
):
    """Approve a loan application"""
    try:
        if loan_id not in loans_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Loan not found"
            )
        
        loan = loans_db[loan_id]
        
        if loan["status"] != LoanStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot approve loan with status: {loan['status']}"
            )
        
        now = datetime.now()
        
        # Update loan with approval details
        loan.update({
            "status": LoanStatus.APPROVED,
            "approved_amount": approval.approved_amount,
            "interest_rate": approval.interest_rate,
            "approved_term_months": approval.term_months,
            "monthly_payment": approval.monthly_payment,
            "conditions": approval.conditions or [],
            "approved_date": now,
            "updated_at": now
        })
        
        # Generate payment schedule
        start_date = date.today() + timedelta(days=30)  # First payment in 30 days
        schedule = generate_payment_schedule(
            loan_id,
            approval.approved_amount,
            approval.interest_rate,
            approval.term_months,
            start_date
        )
        
        schedules_db[loan_id] = schedule
        
        logger.info(f"Approved loan {loan_id} for ${approval.approved_amount}")
        
        return loan
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving loan: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to approve loan"
        )

@app.post("/api/v1/loans/{loan_id}/disburse", status_code=status.HTTP_200_OK)
async def disburse_loan(
    loan_id: str,
    account_id: str,
    current_user: dict = Depends(authenticate_token)
):
    """Disburse approved loan funds to account"""
    try:
        if loan_id not in loans_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Loan not found"
            )
        
        loan = loans_db[loan_id]
        
        if loan["status"] != LoanStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot disburse loan with status: {loan['status']}"
            )
        
        # Verify account exists
        account = await verify_account(account_id)
        if not account:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid account ID"
            )
        
        now = datetime.now()
        
        # Update loan status to active
        loan.update({
            "status": LoanStatus.ACTIVE,
            "disbursed_account_id": account_id,
            "disbursement_date": now,
            "updated_at": now
        })
        
        # Create transaction record
        await create_transaction(
            loan_id,
            account_id,
            loan["approved_amount"],
            f"Loan disbursement - {loan['loan_type']} loan"
        )
        
        logger.info(f"Disbursed loan {loan_id} to account {account_id}")
        
        return {
            "loan_id": loan_id,
            "disbursed_amount": loan["approved_amount"],
            "account_id": account_id,
            "disbursement_date": now,
            "status": "success"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error disbursing loan: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disburse loan"
        )

@app.get("/api/v1/loans")
async def list_loans(
    customer_id: Optional[str] = None,
    status: Optional[LoanStatus] = None,
    loan_type: Optional[LoanType] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(authenticate_token)
):
    """List loans with filtering"""
    try:
        filtered_loans = list(loans_db.values())
        
        # Apply filters
        if customer_id:
            filtered_loans = [l for l in filtered_loans if l["customer_id"] == customer_id]
        if status:
            filtered_loans = [l for l in filtered_loans if l["status"] == status]
        if loan_type:
            filtered_loans = [l for l in filtered_loans if l["loan_type"] == loan_type]
        
        # Sort by creation date (newest first)
        filtered_loans.sort(key=lambda x: x["created_at"], reverse=True)
        
        # Pagination
        total = len(filtered_loans)
        paginated_loans = filtered_loans[offset:offset + limit]
        
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "loans": paginated_loans
        }
    
    except Exception as e:
        logger.error(f"Error listing loans: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list loans"
        )

@app.get("/api/v1/loans/{loan_id}")
async def get_loan_details(
    loan_id: str,
    current_user: dict = Depends(authenticate_token)
):
    """Get loan details"""
    if loan_id not in loans_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Loan not found"
        )
    
    loan = loans_db[loan_id]
    
    # Include payment schedule if available
    if loan_id in schedules_db:
        loan["payment_schedule"] = schedules_db[loan_id]
    
    # Include payment history if available
    if loan_id in payments_db:
        loan["payment_history"] = payments_db[loan_id]
    
    return loan

@app.post("/api/v1/loans/{loan_id}/payments", status_code=status.HTTP_201_CREATED)
async def make_payment(
    loan_id: str,
    payment: PaymentRequest,
    current_user: dict = Depends(authenticate_token)
):
    """Make a loan payment"""
    try:
        if loan_id not in loans_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Loan not found"
            )
        
        loan = loans_db[loan_id]
        
        if loan["status"] != LoanStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot make payment on loan with status: {loan['status']}"
            )
        
        # Verify account exists
        account = await verify_account(payment.account_id)
        if not account:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid account ID"
            )
        
        payment_id = generate_payment_id()
        now = datetime.now()
        payment_date = payment.payment_date or date.today()
        
        # Create payment record
        payment_record = {
            "payment_id": payment_id,
            "loan_id": loan_id,
            "amount": payment.amount,
            "payment_type": payment.payment_type,
            "payment_date": payment_date.isoformat(),
            "account_id": payment.account_id,
            "status": PaymentStatus.COMPLETED,
            "processed_at": now,
            "created_at": now
        }
        
        # Add to payment history
        if loan_id not in payments_db:
            payments_db[loan_id] = []
        payments_db[loan_id].append(payment_record)
        
        # Update loan updated_at
        loan["updated_at"] = now
        
        # Create transaction record (debit from account for payment)
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(
                    f"{TRANSACTIONS_URL}/transactions",
                    headers={"Authorization": "Bearer demo-token"},
                    json={
                        "account_id": payment.account_id,
                        "transaction_type": "debit",
                        "amount": payment.amount,
                        "currency": "USD",
                        "description": f"Loan payment - {loan['loan_type']} loan",
                        "reference": payment_id
                    }
                )
        except Exception as e:
            logger.warning(f"Failed to create transaction for payment {payment_id}: {e}")
        
        logger.info(f"Processed loan payment {payment_id} for loan {loan_id}")
        
        return payment_record
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing payment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process payment"
        )

@app.get("/api/v1/loans/{loan_id}/schedule")
async def get_payment_schedule(
    loan_id: str,
    current_user: dict = Depends(authenticate_token)
):
    """Get loan payment schedule"""
    if loan_id not in loans_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Loan not found"
        )
    
    if loan_id not in schedules_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment schedule not found"
        )
    
    return {
        "loan_id": loan_id,
        "schedule": schedules_db[loan_id]
    }

@app.get("/api/v1/loans/{loan_id}/payments")
async def get_payment_history(
    loan_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(authenticate_token)
):
    """Get loan payment history"""
    if loan_id not in loans_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Loan not found"
        )
    
    payments = payments_db.get(loan_id, [])
    
    # Sort by payment date (newest first)
    payments.sort(key=lambda x: x["created_at"], reverse=True)
    
    # Pagination
    total = len(payments)
    paginated_payments = payments[offset:offset + limit]
    
    return {
        "loan_id": loan_id,
        "total": total,
        "limit": limit,
        "offset": offset,
        "payments": paginated_payments
    }

@app.post("/api/v1/loans/{loan_id}/modify")
async def request_loan_modification(
    loan_id: str,
    modification: LoanModificationRequest,
    current_user: dict = Depends(authenticate_token)
):
    """Request loan modification"""
    try:
        if loan_id not in loans_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Loan not found"
            )
        
        loan = loans_db[loan_id]
        
        if loan["status"] != LoanStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot modify loan with status: {loan['status']}"
            )
        
        now = datetime.now()
        
        # Create modification request record
        modification_record = {
            "modification_id": f"mod_{os.urandom(6).hex()}",
            "loan_id": loan_id,
            "new_payment_amount": modification.new_payment_amount,
            "payment_deferral_months": modification.payment_deferral_months,
            "reason": modification.reason,
            "status": "pending",
            "requested_at": now,
            "created_at": now
        }
        
        # Add to loan record
        if "modifications" not in loan:
            loan["modifications"] = []
        loan["modifications"].append(modification_record)
        loan["updated_at"] = now
        
        logger.info(f"Requested loan modification for loan {loan_id}")
        
        return modification_record
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error requesting loan modification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to request loan modification"
        )

# Initialize demo data
if ENABLE_MOCK_DATA:
    logger.info("Initializing with demo loan data...")
    
    demo_loan = {
        "loan_id": "loan_demo123456",
        "customer_id": "cust_demo123",
        "loan_type": LoanType.PERSONAL,
        "requested_amount": 15000.00,
        "approved_amount": 15000.00,
        "currency": "USD",
        "term_months": 36,
        "approved_term_months": 36,
        "purpose": "Debt consolidation",
        "annual_income": 75000.00,
        "employment_status": "employed",
        "credit_score": 720,
        "status": LoanStatus.ACTIVE,
        "interest_rate": 10.5,
        "monthly_payment": 487.89,
        "disbursed_account_id": "acc_demo123456",
        "application_date": datetime.now() - timedelta(days=30),
        "approved_date": datetime.now() - timedelta(days=25),
        "disbursement_date": datetime.now() - timedelta(days=20),
        "created_at": datetime.now() - timedelta(days=30),
        "updated_at": datetime.now() - timedelta(days=20)
    }
    
    loans_db[demo_loan["loan_id"]] = demo_loan
    
    # Generate payment schedule for demo loan
    schedule = generate_payment_schedule(
        demo_loan["loan_id"],
        demo_loan["approved_amount"],
        demo_loan["interest_rate"],
        demo_loan["approved_term_months"],
        date.today()
    )
    schedules_db[demo_loan["loan_id"]] = schedule

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting Loans API server on port {PORT}")
    logger.info(f"Demo mode: {'enabled' if DEMO_MODE else 'disabled'}")
    
    uvicorn.run(app, host="0.0.0.0", port=PORT)