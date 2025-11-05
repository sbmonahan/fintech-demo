"""
Reconciliation Batch Consumer
Python batch job for fintech demo system that reconciles transactions across services
"""

import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta, date
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Any
import pandas as pd
import os
from decimal import Decimal, ROUND_HALF_UP
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('reconciliation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
API_URLS = {
    'accounts': os.getenv('ACCOUNTS_URL', 'http://localhost:7400/api/v1'),
    'transactions': os.getenv('TRANSACTIONS_URL', 'http://localhost:7401/api/v1'),
    'payments': os.getenv('PAYMENTS_URL', 'http://localhost:7402/api/v1'),
    'cards': os.getenv('CARDS_URL', 'http://localhost:7403/api/v1'),
    'loans': os.getenv('LOANS_URL', 'http://localhost:7404/api/v1')
}

DEMO_TOKEN = os.getenv('DEMO_TOKEN', 'Bearer demo-token')
OUTPUT_DIR = os.getenv('OUTPUT_DIR', './reports')

@dataclass
class ReconciliationResult:
    """Result of a reconciliation check"""
    account_id: str
    account_number: str
    expected_balance: Decimal
    actual_balance: Decimal
    difference: Decimal
    status: str  # 'MATCH', 'MISMATCH', 'ERROR'
    transaction_count: int
    last_transaction_date: Optional[str] = None
    error_message: Optional[str] = None

@dataclass 
class TransactionSummary:
    """Summary of transactions for an account"""
    account_id: str
    total_credits: Decimal
    total_debits: Decimal
    net_amount: Decimal
    transaction_count: int
    date_range: str

class FinTechAPIClient:
    """HTTP client for interacting with FinTech APIs"""
    
    def __init__(self, base_timeout: int = 30):
        self.headers = {
            'Authorization': DEMO_TOKEN,
            'Content-Type': 'application/json'
        }
        self.timeout = aiohttp.ClientTimeout(total=base_timeout)
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=self.timeout,
            connector=aiohttp.TCPConnector(limit=10, ttl_dns_cache=300)
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if hasattr(self, 'session'):
            await self.session.close()
    
    async def get_accounts(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch all accounts from accounts API"""
        try:
            async with self.session.get(f"{API_URLS['accounts']}/accounts?limit={limit}") as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('accounts', [])
                else:
                    logger.error(f"Failed to fetch accounts: {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Error fetching accounts: {e}")
            return []
    
    async def get_account_transactions(self, account_id: str, from_date: str = None, to_date: str = None) -> List[Dict[str, Any]]:
        """Fetch transactions for a specific account"""
        try:
            params = {'limit': 1000}  # Large limit for batch processing
            if from_date:
                params['from_date'] = from_date
            if to_date:
                params['to_date'] = to_date
            
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            url = f"{API_URLS['transactions']}/accounts/{account_id}/transactions?{query_string}"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('transactions', [])
                else:
                    logger.warning(f"Failed to fetch transactions for account {account_id}: {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Error fetching transactions for account {account_id}: {e}")
            return []
    
    async def get_account_balance(self, account_id: str) -> Optional[Dict[str, Any]]:
        """Get current balance for an account"""
        try:
            async with self.session.get(f"{API_URLS['accounts']}/accounts/{account_id}/balance") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"Failed to fetch balance for account {account_id}: {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching balance for account {account_id}: {e}")
            return None
    
    async def get_payments(self, from_date: str = None, to_date: str = None) -> List[Dict[str, Any]]:
        """Fetch payments from payments API"""
        try:
            params = {'limit': 1000}
            if from_date:
                params['from_date'] = from_date
            if to_date:
                params['to_date'] = to_date
            
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            url = f"{API_URLS['payments']}/payments?{query_string}"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('payments', [])
                else:
                    logger.warning(f"Failed to fetch payments: {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Error fetching payments: {e}")
            return []
    
    async def get_card_transactions(self, from_date: str = None, to_date: str = None) -> List[Dict[str, Any]]:
        """Fetch card transactions from cards API"""
        try:
            # First get all cards, then get transactions for each
            cards_url = f"{API_URLS['cards']}/cards?limit=1000"
            async with self.session.get(cards_url) as response:
                if response.status != 200:
                    logger.warning(f"Failed to fetch cards: {response.status}")
                    return []
                
                cards_data = await response.json()
                cards = cards_data.get('cards', [])
            
            all_transactions = []
            for card in cards:
                card_id = card['card_id']
                params = {'limit': 1000}
                if from_date:
                    params['from_date'] = from_date
                if to_date:
                    params['to_date'] = to_date
                
                query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
                url = f"{API_URLS['cards']}/cards/{card_id}/transactions?{query_string}"
                
                async with self.session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        transactions = data.get('transactions', [])
                        for tx in transactions:
                            tx['card_id'] = card_id
                            tx['account_id'] = card.get('account_id')
                        all_transactions.extend(transactions)
            
            return all_transactions
        except Exception as e:
            logger.error(f"Error fetching card transactions: {e}")
            return []

class ReconciliationEngine:
    """Core reconciliation logic"""
    
    def __init__(self, client: FinTechAPIClient):
        self.client = client
        
    def calculate_expected_balance(self, transactions: List[Dict[str, Any]], initial_balance: Decimal = Decimal('0')) -> Decimal:
        """Calculate expected balance based on transactions"""
        balance = initial_balance
        
        for tx in transactions:
            amount = Decimal(str(tx['amount']))
            if tx['transaction_type'] == 'credit':
                balance += amount
            elif tx['transaction_type'] == 'debit':
                balance -= amount
        
        return balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    
    def create_transaction_summary(self, account_id: str, transactions: List[Dict[str, Any]], date_range: str) -> TransactionSummary:
        """Create summary of transactions for an account"""
        total_credits = Decimal('0')
        total_debits = Decimal('0')
        
        for tx in transactions:
            amount = Decimal(str(tx['amount']))
            if tx['transaction_type'] == 'credit':
                total_credits += amount
            elif tx['transaction_type'] == 'debit':
                total_debits += amount
        
        net_amount = total_credits - total_debits
        
        return TransactionSummary(
            account_id=account_id,
            total_credits=total_credits,
            total_debits=total_debits,
            net_amount=net_amount,
            transaction_count=len(transactions),
            date_range=date_range
        )
    
    async def reconcile_account(self, account: Dict[str, Any], from_date: str = None, to_date: str = None) -> ReconciliationResult:
        """Reconcile a single account"""
        account_id = account['account_id']
        account_number = account.get('account_number', account_id)
        
        try:
            # Get transactions and current balance
            transactions, balance_data = await asyncio.gather(
                self.client.get_account_transactions(account_id, from_date, to_date),
                self.client.get_account_balance(account_id)
            )
            
            if balance_data is None:
                return ReconciliationResult(
                    account_id=account_id,
                    account_number=account_number,
                    expected_balance=Decimal('0'),
                    actual_balance=Decimal('0'),
                    difference=Decimal('0'),
                    status='ERROR',
                    transaction_count=0,
                    error_message='Failed to fetch account balance'
                )
            
            # Calculate expected balance
            initial_balance = Decimal(str(account.get('balance', 0)))
            expected_balance = self.calculate_expected_balance(transactions, Decimal('0'))  # Calculate from zero
            actual_balance = Decimal(str(balance_data.get('current_balance', 0)))
            
            # Calculate difference
            difference = actual_balance - expected_balance
            status = 'MATCH' if abs(difference) < Decimal('0.01') else 'MISMATCH'
            
            # Get last transaction date
            last_tx_date = None
            if transactions:
                sorted_txs = sorted(transactions, key=lambda x: x['created_at'], reverse=True)
                last_tx_date = sorted_txs[0]['created_at']
            
            return ReconciliationResult(
                account_id=account_id,
                account_number=account_number,
                expected_balance=expected_balance,
                actual_balance=actual_balance,
                difference=difference,
                status=status,
                transaction_count=len(transactions),
                last_transaction_date=last_tx_date
            )
            
        except Exception as e:
            logger.error(f"Error reconciling account {account_id}: {e}")
            return ReconciliationResult(
                account_id=account_id,
                account_number=account_number,
                expected_balance=Decimal('0'),
                actual_balance=Decimal('0'),
                difference=Decimal('0'),
                status='ERROR',
                transaction_count=0,
                error_message=str(e)
            )
    
    async def cross_service_reconciliation(self, from_date: str = None, to_date: str = None) -> Dict[str, Any]:
        """Perform cross-service reconciliation between payments, cards, and transactions"""
        try:
            # Fetch data from all services
            payments, card_transactions = await asyncio.gather(
                self.client.get_payments(from_date, to_date),
                self.client.get_card_transactions(from_date, to_date)
            )
            
            # Group by account and compare
            payment_totals = {}
            card_totals = {}
            
            for payment in payments:
                if payment['status'] == 'completed':
                    account_id = payment.get('from_account_id')
                    if account_id:
                        payment_totals[account_id] = payment_totals.get(account_id, Decimal('0')) + Decimal(str(payment['amount']))
            
            for tx in card_transactions:
                if tx.get('status') == 'completed':
                    account_id = tx.get('account_id')
                    if account_id:
                        card_totals[account_id] = card_totals.get(account_id, Decimal('0')) + Decimal(str(tx['amount']))
            
            # Find discrepancies
            all_accounts = set(payment_totals.keys()) | set(card_totals.keys())
            discrepancies = []
            
            for account_id in all_accounts:
                payment_total = payment_totals.get(account_id, Decimal('0'))
                card_total = card_totals.get(account_id, Decimal('0'))
                difference = payment_total - card_total
                
                if abs(difference) > Decimal('0.01'):
                    discrepancies.append({
                        'account_id': account_id,
                        'payment_total': float(payment_total),
                        'card_total': float(card_total),
                        'difference': float(difference)
                    })
            
            return {
                'summary': {
                    'total_payments': len(payments),
                    'total_card_transactions': len(card_transactions),
                    'accounts_checked': len(all_accounts),
                    'discrepancies_found': len(discrepancies)
                },
                'discrepancies': discrepancies,
                'payment_totals': {k: float(v) for k, v in payment_totals.items()},
                'card_totals': {k: float(v) for k, v in card_totals.items()}
            }
            
        except Exception as e:
            logger.error(f"Error in cross-service reconciliation: {e}")
            return {'error': str(e)}

class ReportGenerator:
    """Generate reconciliation reports"""
    
    def __init__(self, output_dir: str = OUTPUT_DIR):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def generate_reconciliation_report(self, results: List[ReconciliationResult], date_range: str) -> str:
        """Generate detailed reconciliation report"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"reconciliation_report_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        # Convert results to dict format
        report_data = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'date_range': date_range,
                'total_accounts': len(results),
                'accounts_matched': len([r for r in results if r.status == 'MATCH']),
                'accounts_mismatched': len([r for r in results if r.status == 'MISMATCH']),
                'accounts_error': len([r for r in results if r.status == 'ERROR'])
            },
            'summary': {
                'total_difference': float(sum(r.difference for r in results)),
                'largest_discrepancy': float(max([abs(r.difference) for r in results], default=0)),
                'total_transactions_processed': sum(r.transaction_count for r in results)
            },
            'results': [asdict(result) for result in results]
        }
        
        # Convert Decimal objects to float for JSON serialization
        def convert_decimals(obj):
            if isinstance(obj, dict):
                return {k: convert_decimals(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_decimals(item) for item in obj]
            elif isinstance(obj, Decimal):
                return float(obj)
            return obj
        
        report_data = convert_decimals(report_data)
        
        with open(filepath, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        logger.info(f"Reconciliation report saved to {filepath}")
        return filepath
    
    def generate_excel_report(self, results: List[ReconciliationResult], summaries: List[TransactionSummary], date_range: str) -> str:
        """Generate Excel report with multiple sheets"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"reconciliation_report_{timestamp}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Reconciliation results sheet
            results_df = pd.DataFrame([asdict(r) for r in results])
            results_df.to_excel(writer, sheet_name='Reconciliation Results', index=False)
            
            # Transaction summaries sheet
            if summaries:
                summaries_df = pd.DataFrame([asdict(s) for s in summaries])
                summaries_df.to_excel(writer, sheet_name='Transaction Summaries', index=False)
            
            # Summary statistics sheet
            summary_stats = {
                'Metric': ['Total Accounts', 'Matched Accounts', 'Mismatched Accounts', 'Error Accounts', 'Total Difference'],
                'Value': [
                    len(results),
                    len([r for r in results if r.status == 'MATCH']),
                    len([r for r in results if r.status == 'MISMATCH']),
                    len([r for r in results if r.status == 'ERROR']),
                    sum(r.difference for r in results)
                ]
            }
            summary_df = pd.DataFrame(summary_stats)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        logger.info(f"Excel report saved to {filepath}")
        return filepath

async def run_reconciliation(from_date: str = None, to_date: str = None, output_format: str = 'json') -> None:
    """Main reconciliation process"""
    logger.info("Starting reconciliation process...")
    
    if not from_date:
        from_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    if not to_date:
        to_date = datetime.now().strftime('%Y-%m-%d')
    
    date_range = f"{from_date} to {to_date}"
    logger.info(f"Reconciling transactions from {date_range}")
    
    async with FinTechAPIClient() as client:
        engine = ReconciliationEngine(client)
        
        # Get all accounts
        accounts = await client.get_accounts()
        if not accounts:
            logger.error("No accounts found. Cannot proceed with reconciliation.")
            return
        
        logger.info(f"Found {len(accounts)} accounts to reconcile")
        
        # Reconcile each account
        reconciliation_tasks = [
            engine.reconcile_account(account, from_date, to_date)
            for account in accounts
        ]
        
        results = await asyncio.gather(*reconciliation_tasks)
        
        # Generate transaction summaries
        summaries = []
        for account in accounts:
            transactions = await client.get_account_transactions(account['account_id'], from_date, to_date)
            summary = engine.create_transaction_summary(account['account_id'], transactions, date_range)
            summaries.append(summary)
        
        # Perform cross-service reconciliation
        cross_service_result = await engine.cross_service_reconciliation(from_date, to_date)
        
        # Generate reports
        report_gen = ReportGenerator()
        
        if output_format == 'json' or output_format == 'both':
            json_report = report_gen.generate_reconciliation_report(results, date_range)
            
            # Add cross-service results to JSON report
            with open(json_report, 'r') as f:
                report_data = json.load(f)
            
            report_data['cross_service_reconciliation'] = cross_service_result
            
            with open(json_report, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
        
        if output_format == 'excel' or output_format == 'both':
            excel_report = report_gen.generate_excel_report(results, summaries, date_range)
        
        # Log summary
        matched = len([r for r in results if r.status == 'MATCH'])
        mismatched = len([r for r in results if r.status == 'MISMATCH'])
        errors = len([r for r in results if r.status == 'ERROR'])
        
        logger.info(f"Reconciliation completed!")
        logger.info(f"  Total accounts: {len(results)}")
        logger.info(f"  Matched: {matched}")
        logger.info(f"  Mismatched: {mismatched}")
        logger.info(f"  Errors: {errors}")
        
        if cross_service_result.get('discrepancies'):
            logger.warning(f"  Cross-service discrepancies found: {len(cross_service_result['discrepancies'])}")

def main():
    """CLI entry point"""
    parser = argparse.ArgumentParser(description='FinTech Demo Reconciliation Batch Job')
    parser.add_argument('--from-date', help='Start date (YYYY-MM-DD)', default=None)
    parser.add_argument('--to-date', help='End date (YYYY-MM-DD)', default=None)
    parser.add_argument('--output-format', choices=['json', 'excel', 'both'], default='json', help='Output format')
    parser.add_argument('--output-dir', help='Output directory for reports', default=OUTPUT_DIR)
    
    args = parser.parse_args()
    
    # Update output directory if specified
    global OUTPUT_DIR
    OUTPUT_DIR = args.output_dir
    
    # Run reconciliation
    asyncio.run(run_reconciliation(args.from_date, args.to_date, args.output_format))

if __name__ == '__main__':
    main()