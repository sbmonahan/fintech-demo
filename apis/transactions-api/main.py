"""
Transactions API - FastAPI Implementation
Pure provider service for transaction ledger and balance calculations.
"""

from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import os
from dotenv import load_dotenv
import logging
from collections import defaultdict

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Transactions API",
    description="Transaction ledger API for managing financial transactions",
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
JWT_SECRET = os.getenv("JWT_SECRET", "demo-jwt-secret-key")

# Enums
class TransactionType(str, Enum):
    CREDIT = "credit"
    DEBIT = "debit"
    TRANSFER = "transfer"
    FEE = "fee"
    INTEREST = "interest"
    ADJUSTMENT = "adjustment"

class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    VOID = "void"

# Models
class CreateTransactionRequest(BaseModel):
    account_id: str = Field(..., min_length=1)
    transaction_type: TransactionType
    amount: float = Field(..., gt=0)
    currency: str = Field(..., pattern=r'^[A-Z]{3}$')
    description: str = Field(..., min_length=1)
    reference: Optional[str] = None
    counterpart_account_id: Optional[str] = None

class UpdateTransactionRequest(BaseModel):
    status: Optional[TransactionStatus] = None
    description: Optional[str] = None

class Transaction(BaseModel):
    transaction_id: str
    account_id: str
    transaction_type: TransactionType
    amount: float
    currency: str
    description: str
    reference: Optional[str] = None
    counterpart_account_id: Optional[str] = None
    status: TransactionStatus
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime] = None

class TransactionList(BaseModel):
    total: int
    limit: int
    offset: int
    transactions: List[Transaction]

class AccountBalance(BaseModel):
    account_id: str
    current_balance: float
    currency: str
    last_updated: datetime
    transaction_count: int

class HealthStatus(BaseModel):
    status: str
    version: str
    uptime: int
    stats: Dict[str, Any]
    timestamp: datetime

# In-memory storage (demo purposes)
transactions_db: Dict[str, dict] = {}
account_balances: Dict[str, float] = defaultdict(float)
startup_time = datetime.now(timezone.utc)

# Helper functions
def generate_transaction_id() -> str:
    """Generate a unique transaction ID"""
    return f"txn_{uuid.uuid4().hex[:12]}"

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Verify JWT token (simplified for demo)"""
    if os.getenv("DEMO_MODE") == "true":
        return {"user_id": "demo_user", "permissions": ["*"]}
    
    token = credentials.credentials
    if not token or token != "demo-token":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    return {"user_id": "demo_user", "permissions": ["*"]}

def calculate_account_balance(account_id: str) -> float:
    """Calculate account balance from transactions"""
    balance = 0.0
    
    for transaction in transactions_db.values():
        if transaction["status"] != TransactionStatus.COMPLETED.value:
            continue
            
        if transaction["account_id"] == account_id:
            if transaction["transaction_type"] in [TransactionType.CREDIT.value, TransactionType.INTEREST.value]:
                balance += transaction["amount"]
            elif transaction["transaction_type"] in [TransactionType.DEBIT.value, TransactionType.FEE.value]:
                balance -= transaction["amount"]
        
        # Handle transfers
        if transaction["transaction_type"] == TransactionType.TRANSFER.value:
            if transaction["counterpart_account_id"] == account_id:
                balance += transaction["amount"]  # Receiving account
    
    return round(balance, 2)

def update_balance_cache(account_id: str):
    """Update cached balance for an account"""
    account_balances[account_id] = calculate_account_balance(account_id)

# API Endpoints
@app.post("/api/v1/transactions", response_model=Transaction, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    request: CreateTransactionRequest,
    current_user: dict = Depends(verify_token)
):
    """Create a new transaction"""
    transaction_id = generate_transaction_id()
    now = datetime.now(timezone.utc)
    
    # Create transaction
    transaction_data = {
        "transaction_id": transaction_id,
        "account_id": request.account_id,
        "transaction_type": request.transaction_type.value,
        "amount": request.amount,
        "currency": request.currency,
        "description": request.description,
        "reference": request.reference,
        "counterpart_account_id": request.counterpart_account_id,
        "status": TransactionStatus.COMPLETED.value,  # Auto-complete for demo
        "created_at": now,
        "updated_at": now,
        "processed_at": now
    }
    
    transactions_db[transaction_id] = transaction_data
    
    # Update balance cache
    update_balance_cache(request.account_id)
    if request.counterpart_account_id:
        update_balance_cache(request.counterpart_account_id)
    
    logger.info(f"Created transaction {transaction_id} for account {request.account_id}")
    return Transaction(**transaction_data)

@app.get("/api/v1/transactions", response_model=TransactionList)
async def list_transactions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    account_id: Optional[str] = None,
    transaction_type: Optional[TransactionType] = None,
    status: Optional[TransactionStatus] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    current_user: dict = Depends(verify_token)
):
    """Retrieve a paginated list of transactions"""
    filtered_transactions = []
    
    for transaction_data in transactions_db.values():
        # Apply filters
        if account_id and transaction_data["account_id"] != account_id:
            continue
        if transaction_type and transaction_data["transaction_type"] != transaction_type.value:
            continue
        if status and transaction_data["status"] != status.value:
            continue
        if from_date and transaction_data["created_at"] < from_date:
            continue
        if to_date and transaction_data["created_at"] > to_date:
            continue
            
        filtered_transactions.append(Transaction(**transaction_data))
    
    # Sort by creation date (newest first)
    filtered_transactions.sort(key=lambda x: x.created_at, reverse=True)
    
    # Pagination
    total = len(filtered_transactions)
    paginated_transactions = filtered_transactions[offset:offset + limit]
    
    return TransactionList(
        total=total,
        limit=limit,
        offset=offset,
        transactions=paginated_transactions
    )

@app.get("/api/v1/transactions/{transaction_id}", response_model=Transaction)
async def get_transaction(
    transaction_id: str,
    current_user: dict = Depends(verify_token)
):
    """Retrieve detailed information about a specific transaction"""
    if transaction_id not in transactions_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    transaction_data = transactions_db[transaction_id]
    return Transaction(**transaction_data)

@app.put("/api/v1/transactions/{transaction_id}", response_model=Transaction)
async def update_transaction(
    transaction_id: str,
    request: UpdateTransactionRequest,
    current_user: dict = Depends(verify_token)
):
    """Update transaction details"""
    if transaction_id not in transactions_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    transaction_data = transactions_db[transaction_id]
    
    # Only allow certain updates
    if request.status and request.status != transaction_data["status"]:
        transaction_data["status"] = request.status.value
        if request.status == TransactionStatus.COMPLETED:
            transaction_data["processed_at"] = datetime.now(timezone.utc)
            
    if request.description:
        transaction_data["description"] = request.description
    
    transaction_data["updated_at"] = datetime.now(timezone.utc)
    
    # Update balance cache if status changed
    update_balance_cache(transaction_data["account_id"])
    if transaction_data["counterpart_account_id"]:
        update_balance_cache(transaction_data["counterpart_account_id"])
    
    logger.info(f"Updated transaction {transaction_id}")
    return Transaction(**transaction_data)

@app.delete("/api/v1/transactions/{transaction_id}", response_model=Transaction)
async def void_transaction(
    transaction_id: str,
    request: dict,
    current_user: dict = Depends(verify_token)
):
    """Void/cancel a transaction"""
    if transaction_id not in transactions_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    transaction_data = transactions_db[transaction_id]
    
    if transaction_data["status"] == TransactionStatus.VOID.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Transaction is already voided"
        )
    
    # Mark as void
    transaction_data["status"] = TransactionStatus.VOID.value
    transaction_data["updated_at"] = datetime.now(timezone.utc)
    
    # Update balance cache
    update_balance_cache(transaction_data["account_id"])
    if transaction_data["counterpart_account_id"]:
        update_balance_cache(transaction_data["counterpart_account_id"])
    
    reason = request.get("reason", "Transaction voided")
    logger.info(f"Voided transaction {transaction_id}: {reason}")
    
    return Transaction(**transaction_data)

@app.get("/api/v1/accounts/{account_id}/transactions", response_model=TransactionList)
async def get_account_transactions(
    account_id: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    current_user: dict = Depends(verify_token)
):
    """Retrieve all transactions for a specific account"""
    filtered_transactions = []
    
    for transaction_data in transactions_db.values():
        # Include transactions where this account is either the main account or counterpart
        if (transaction_data["account_id"] == account_id or 
            transaction_data.get("counterpart_account_id") == account_id):
            
            if from_date and transaction_data["created_at"] < from_date:
                continue
            if to_date and transaction_data["created_at"] > to_date:
                continue
                
            filtered_transactions.append(Transaction(**transaction_data))
    
    # Sort by creation date (newest first)
    filtered_transactions.sort(key=lambda x: x.created_at, reverse=True)
    
    # Pagination
    total = len(filtered_transactions)
    paginated_transactions = filtered_transactions[offset:offset + limit]
    
    return TransactionList(
        total=total,
        limit=limit,
        offset=offset,
        transactions=paginated_transactions
    )

@app.get("/api/v1/accounts/{account_id}/balance", response_model=AccountBalance)
async def get_account_balance(
    account_id: str,
    current_user: dict = Depends(verify_token)
):
    """Calculate current account balance from transactions"""
    balance = calculate_account_balance(account_id)
    
    # Count transactions for this account
    transaction_count = sum(
        1 for t in transactions_db.values()
        if (t["account_id"] == account_id or t.get("counterpart_account_id") == account_id)
        and t["status"] == TransactionStatus.COMPLETED.value
    )
    
    return AccountBalance(
        account_id=account_id,
        current_balance=balance,
        currency="USD",  # Simplified for demo
        last_updated=datetime.now(timezone.utc),
        transaction_count=transaction_count
    )

@app.get("/health", response_model=HealthStatus)
async def health_check():
    """Service health check"""
    uptime = int((datetime.now(timezone.utc) - startup_time).total_seconds())
    
    # Calculate stats
    stats = {
        "total_transactions": len(transactions_db),
        "completed_transactions": sum(
            1 for t in transactions_db.values()
            if t["status"] == TransactionStatus.COMPLETED.value
        ),
        "pending_transactions": sum(
            1 for t in transactions_db.values()
            if t["status"] == TransactionStatus.PENDING.value
        ),
        "unique_accounts": len(set(
            t["account_id"] for t in transactions_db.values()
        )),
        "total_volume": round(sum(
            t["amount"] for t in transactions_db.values()
            if t["status"] == TransactionStatus.COMPLETED.value
        ), 2)
    }
    
    return HealthStatus(
        status="healthy",
        version="1.0.0",
        uptime=uptime,
        stats=stats,
        timestamp=datetime.now(timezone.utc)
    )

# Initialize with some demo data
@app.on_event("startup")
async def startup_event():
    """Initialize with demo data"""
    if os.getenv("ENABLE_MOCK_DATA") == "true":
        logger.info("Initializing with demo transaction data...")
        
        # Create some demo transactions
        demo_transactions = [
            {
                "account_id": "acc_demo123456",
                "transaction_type": TransactionType.CREDIT,
                "amount": 1000.0,
                "currency": "USD",
                "description": "Initial deposit",
                "reference": "DEMO_INIT_001"
            },
            {
                "account_id": "acc_demo123456",
                "transaction_type": TransactionType.DEBIT,
                "amount": 50.0,
                "currency": "USD",
                "description": "ATM withdrawal",
                "reference": "ATM_001"
            },
            {
                "account_id": "acc_demo789012",
                "transaction_type": TransactionType.CREDIT,
                "amount": 2500.0,
                "currency": "USD",
                "description": "Salary deposit",
                "reference": "PAY_001"
            }
        ]
        
        for i, demo_tx in enumerate(demo_transactions):
            transaction_id = f"txn_demo{i:06d}"
            now = datetime.now(timezone.utc) - timedelta(days=i)
            
            transaction_data = {
                "transaction_id": transaction_id,
                "status": TransactionStatus.COMPLETED.value,
                "created_at": now,
                "updated_at": now,
                "processed_at": now,
                "counterpart_account_id": None,
                **demo_tx
            }
            
            transactions_db[transaction_id] = transaction_data
            update_balance_cache(demo_tx["account_id"])

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("TRANSACTIONS_PORT", 7401))
    uvicorn.run(app, host="0.0.0.0", port=port)