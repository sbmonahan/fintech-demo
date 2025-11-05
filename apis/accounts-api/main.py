"""
Accounts API - FastAPI Implementation
Financial accounts management service for the fintech demo system.
"""

from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import os
from dotenv import load_dotenv
import httpx
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Accounts API",
    description="Financial accounts management API for the fintech demo system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Security
security = HTTPBearer()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if os.getenv("DEMO_MODE") == "true" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
TRANSACTIONS_URL = os.getenv("TRANSACTIONS_URL", "http://localhost:7401/api/v1")
JWT_SECRET = os.getenv("JWT_SECRET", "demo-jwt-secret-key")

# Enums
class AccountType(str, Enum):
    CHECKING = "checking"
    SAVINGS = "savings"
    CREDIT = "credit"
    LOAN = "loan"
    INVESTMENT = "investment"

class AccountStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    CLOSED = "closed"
    PENDING = "pending"

# Models
class Money(BaseModel):
    amount: float = Field(..., ge=0)
    currency: str = Field(..., pattern=r'^[A-Z]{3}$')

class CreateAccountRequest(BaseModel):
    customer_id: str = Field(..., min_length=1)
    account_type: AccountType
    currency: str = Field(..., pattern=r'^[A-Z]{3}$')
    initial_balance: float = Field(0.0, ge=0)
    credit_limit: Optional[float] = Field(None, ge=0)
    interest_rate: Optional[float] = Field(None, ge=0, le=100)

class UpdateAccountRequest(BaseModel):
    status: Optional[AccountStatus] = None
    credit_limit: Optional[float] = Field(None, ge=0)
    interest_rate: Optional[float] = Field(None, ge=0, le=100)

class Account(BaseModel):
    account_id: str
    customer_id: str
    account_number: str
    account_type: AccountType
    status: AccountStatus
    currency: str
    balance: Money
    available_balance: Money
    credit_limit: Optional[Money] = None
    interest_rate: Optional[float] = None
    opened_at: datetime
    closed_at: Optional[datetime] = None
    locked_until: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class AccountBalance(BaseModel):
    account_id: str
    current_balance: Money
    available_balance: Money
    pending_debits: Money
    pending_credits: Money
    last_updated: datetime
    calculated_from_transactions: bool = True

class AccountList(BaseModel):
    total: int
    limit: int
    offset: int
    accounts: List[Account]

class HealthStatus(BaseModel):
    status: str
    version: str
    uptime: int
    dependencies: Dict[str, Any]
    timestamp: datetime

# In-memory storage (demo purposes)
accounts_db: Dict[str, dict] = {}
audit_log: List[dict] = []
startup_time = datetime.now(timezone.utc)

# Helper functions
def generate_account_id() -> str:
    """Generate a unique account ID"""
    return f"acc_{uuid.uuid4().hex[:12]}"

def generate_account_number() -> str:
    """Generate a human-readable account number"""
    import random
    return f"{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Verify JWT token (simplified for demo)"""
    if os.getenv("DEMO_MODE") == "true":
        return {"user_id": "demo_user", "permissions": ["*"]}
    
    # In production, implement proper JWT verification
    token = credentials.credentials
    if not token or token != "demo-token":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    return {"user_id": "demo_user", "permissions": ["*"]}

async def get_balance_from_transactions_api(account_id: str) -> Optional[AccountBalance]:
    """Fetch real-time balance from transactions API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{TRANSACTIONS_URL}/accounts/{account_id}/balance",
                headers={"Authorization": "Bearer demo-token"},
                timeout=5.0
            )
            if response.status_code == 200:
                data = response.json()
                return AccountBalance(
                    account_id=account_id,
                    current_balance=Money(amount=data.get("current_balance", 0), currency="USD"),
                    available_balance=Money(amount=data.get("current_balance", 0), currency="USD"),
                    pending_debits=Money(amount=0, currency="USD"),
                    pending_credits=Money(amount=0, currency="USD"),
                    last_updated=datetime.now(timezone.utc)
                )
    except Exception as e:
        logger.warning(f"Failed to fetch balance from transactions API: {e}")
    return None

def log_audit_event(account_id: str, action: str, changes: dict, user_id: str, reason: str = ""):
    """Log audit events"""
    audit_log.append({
        "id": str(uuid.uuid4()),
        "account_id": account_id,
        "action": action,
        "changes": changes,
        "performed_by": user_id,
        "timestamp": datetime.now(timezone.utc),
        "reason": reason
    })

# API Endpoints
@app.post("/api/v1/accounts", response_model=Account, status_code=status.HTTP_201_CREATED)
async def create_account(
    request: CreateAccountRequest,
    current_user: dict = Depends(verify_token)
):
    """Create a new financial account"""
    account_id = generate_account_id()
    account_number = generate_account_number()
    now = datetime.now(timezone.utc)
    
    # Create account
    account_data = {
        "account_id": account_id,
        "customer_id": request.customer_id,
        "account_number": account_number,
        "account_type": request.account_type.value,
        "status": AccountStatus.ACTIVE.value,
        "currency": request.currency,
        "balance": {"amount": request.initial_balance, "currency": request.currency},
        "available_balance": {"amount": request.initial_balance, "currency": request.currency},
        "credit_limit": {"amount": request.credit_limit, "currency": request.currency} if request.credit_limit else None,
        "interest_rate": request.interest_rate,
        "opened_at": now,
        "closed_at": None,
        "locked_until": None,
        "created_at": now,
        "updated_at": now
    }
    
    accounts_db[account_id] = account_data
    
    # Log audit event
    log_audit_event(account_id, "created", account_data, current_user["user_id"])
    
    logger.info(f"Created account {account_id} for customer {request.customer_id}")
    return Account(**account_data)

@app.get("/api/v1/accounts", response_model=AccountList)
async def list_accounts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    customer_id: Optional[str] = None,
    account_type: Optional[AccountType] = None,
    status: Optional[AccountStatus] = None,
    current_user: dict = Depends(verify_token)
):
    """Retrieve a paginated list of accounts"""
    filtered_accounts = []
    
    for account_data in accounts_db.values():
        # Apply filters
        if customer_id and account_data["customer_id"] != customer_id:
            continue
        if account_type and account_data["account_type"] != account_type.value:
            continue
        if status and account_data["status"] != status.value:
            continue
            
        filtered_accounts.append(Account(**account_data))
    
    # Pagination
    total = len(filtered_accounts)
    paginated_accounts = filtered_accounts[offset:offset + limit]
    
    return AccountList(
        total=total,
        limit=limit,
        offset=offset,
        accounts=paginated_accounts
    )

@app.get("/api/v1/accounts/{account_id}", response_model=Account)
async def get_account(
    account_id: str,
    current_user: dict = Depends(verify_token)
):
    """Retrieve detailed information about a specific account"""
    if account_id not in accounts_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    account_data = accounts_db[account_id]
    return Account(**account_data)

@app.put("/api/v1/accounts/{account_id}", response_model=Account)
async def update_account(
    account_id: str,
    request: UpdateAccountRequest,
    current_user: dict = Depends(verify_token)
):
    """Update account details"""
    if account_id not in accounts_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    account_data = accounts_db[account_id]
    changes = {}
    
    if request.status:
        changes["status"] = request.status.value
        account_data["status"] = request.status.value
        
    if request.credit_limit is not None:
        changes["credit_limit"] = request.credit_limit
        account_data["credit_limit"] = {"amount": request.credit_limit, "currency": account_data["currency"]}
        
    if request.interest_rate is not None:
        changes["interest_rate"] = request.interest_rate
        account_data["interest_rate"] = request.interest_rate
    
    account_data["updated_at"] = datetime.now(timezone.utc)
    
    # Log audit event
    log_audit_event(account_id, "updated", changes, current_user["user_id"])
    
    logger.info(f"Updated account {account_id}: {changes}")
    return Account(**account_data)

@app.get("/api/v1/accounts/{account_id}/balance", response_model=AccountBalance)
async def get_account_balance(
    account_id: str,
    as_of_date: Optional[datetime] = None,
    current_user: dict = Depends(verify_token)
):
    """Get real-time account balance (calculated from transactions-api)"""
    if account_id not in accounts_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    # Try to get balance from transactions API
    balance = await get_balance_from_transactions_api(account_id)
    
    if balance:
        return balance
    
    # Fallback to stored balance
    account_data = accounts_db[account_id]
    return AccountBalance(
        account_id=account_id,
        current_balance=Money(**account_data["balance"]),
        available_balance=Money(**account_data["available_balance"]),
        pending_debits=Money(amount=0, currency=account_data["currency"]),
        pending_credits=Money(amount=0, currency=account_data["currency"]),
        last_updated=account_data["updated_at"],
        calculated_from_transactions=False
    )

@app.post("/api/v1/accounts/{account_id}/lock", response_model=Account)
async def lock_account(
    account_id: str,
    request: dict,
    current_user: dict = Depends(verify_token)
):
    """Lock account temporarily"""
    if account_id not in accounts_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    account_data = accounts_db[account_id]
    duration_hours = request.get("duration_hours", 24)
    reason = request.get("reason", "Account locked")
    
    # Set lock expiration
    lock_until = datetime.now(timezone.utc).replace(microsecond=0)
    lock_until = lock_until.replace(hour=lock_until.hour + duration_hours)
    
    account_data["locked_until"] = lock_until
    account_data["updated_at"] = datetime.now(timezone.utc)
    
    # Log audit event
    log_audit_event(account_id, "locked", {"locked_until": lock_until}, current_user["user_id"], reason)
    
    logger.info(f"Locked account {account_id} until {lock_until}")
    return Account(**account_data)

@app.post("/api/v1/accounts/{account_id}/unlock", response_model=Account)
async def unlock_account(
    account_id: str,
    current_user: dict = Depends(verify_token)
):
    """Unlock account"""
    if account_id not in accounts_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    account_data = accounts_db[account_id]
    account_data["locked_until"] = None
    account_data["updated_at"] = datetime.now(timezone.utc)
    
    # Log audit event
    log_audit_event(account_id, "unlocked", {"locked_until": None}, current_user["user_id"])
    
    logger.info(f"Unlocked account {account_id}")
    return Account(**account_data)

@app.get("/health", response_model=HealthStatus)
async def health_check():
    """Service health check"""
    uptime = int((datetime.now(timezone.utc) - startup_time).total_seconds())
    
    # Check dependencies
    dependencies = {
        "transactions_api": {"status": "available", "response_time_ms": 0},
        "database": {"status": "connected"}
    }
    
    try:
        async with httpx.AsyncClient() as client:
            start_time = datetime.now()
            response = await client.get(f"{TRANSACTIONS_URL}/health", timeout=2.0)
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            dependencies["transactions_api"] = {
                "status": "available" if response.status_code == 200 else "degraded",
                "response_time_ms": round(response_time, 2)
            }
    except Exception:
        dependencies["transactions_api"]["status"] = "unavailable"
    
    service_status = "healthy"
    if dependencies["transactions_api"]["status"] == "unavailable":
        service_status = "degraded"
    
    return HealthStatus(
        status=service_status,
        version="1.0.0",
        uptime=uptime,
        dependencies=dependencies,
        timestamp=datetime.now(timezone.utc)
    )

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("ACCOUNTS_PORT", 7400))
    uvicorn.run(app, host="0.0.0.0", port=port)