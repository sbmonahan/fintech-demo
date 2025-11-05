#!/usr/bin/env python3
"""
Statement Aggregator for FinTech Demo System

Comprehensive statement generation service that aggregates data from all
FinTech API services to produce detailed financial statements, reports,
and analytics for customers and regulatory compliance.

Features:
- Multi-format statement generation (PDF, HTML, Excel)
- Account statements with transaction history
- Payment summaries and analysis
- Card spending reports
- Loan payment schedules and amortization
- Regulatory compliance reports
- Scheduled automated statement delivery
- Interactive charts and visualizations
"""

import asyncio
import logging
import json
import os
import sys
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from decimal import Decimal
import calendar

import aiohttp
import pandas as pd
from jinja2 import Environment, FileSystemLoader, Template
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, TaskID
from rich import print as rprint
from dotenv import load_dotenv
import schedule
import time
from dateutil.relativedelta import relativedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table as RLTable, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.piecharts import Pie
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import weasyprint

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('statement_aggregator.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Rich console
console = Console()

@dataclass
class StatementPeriod:
    """Statement period configuration"""
    start_date: date
    end_date: date
    period_type: str  # monthly, quarterly, yearly, custom
    description: str

@dataclass
class CustomerProfile:
    """Customer profile information"""
    customer_id: str
    name: str
    email: str
    address: Dict[str, str]
    phone: str
    account_ids: List[str]
    preferences: Dict[str, Any]

@dataclass
class StatementData:
    """Complete statement data structure"""
    statement_id: str
    customer: CustomerProfile
    period: StatementPeriod
    accounts: List[Dict[str, Any]]
    transactions: List[Dict[str, Any]]
    payments: List[Dict[str, Any]]
    cards: List[Dict[str, Any]]
    loans: List[Dict[str, Any]]
    summary: Dict[str, Any]
    generated_at: datetime

class FinTechAPIClient:
    """Enhanced async HTTP client for FinTech API services"""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.base_urls = {
            'accounts': os.getenv('ACCOUNTS_URL', 'http://localhost:7400/api/v1'),
            'transactions': os.getenv('TRANSACTIONS_URL', 'http://localhost:7401/api/v1'),
            'payments': os.getenv('PAYMENTS_URL', 'http://localhost:7402/api/v1'),
            'cards': os.getenv('CARDS_URL', 'http://localhost:7403/api/v1'),
            'loans': os.getenv('LOANS_URL', 'http://localhost:7404/api/v1')
        }
        self.headers = {
            'Authorization': os.getenv('DEMO_TOKEN', 'Bearer demo-token'),
            'Content-Type': 'application/json'
        }
        self.timeout = aiohttp.ClientTimeout(total=60)

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=self.timeout
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def _make_request(self, method: str, service: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request to API service with retry logic"""
        if not self.session:
            raise RuntimeError("API client not initialized. Use within async context manager.")
        
        url = f"{self.base_urls[service]}/{endpoint.lstrip('/')}"
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                async with self.session.request(method, url, **kwargs) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 404:
                        return {}  # Return empty dict for not found
                    else:
                        logger.warning(f"API request failed: {method} {url} -> {response.status}")
                        if attempt == max_retries - 1:
                            response.raise_for_status()
            except asyncio.TimeoutError:
                if attempt == max_retries - 1:
                    logger.error(f"Request timeout after {max_retries} attempts: {method} {url}")
                    raise
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
            except aiohttp.ClientError as e:
                if attempt == max_retries - 1:
                    logger.error(f"Client error: {method} {url} -> {e}")
                    raise
                await asyncio.sleep(2 ** attempt)

    # Account methods
    async def get_customer_accounts(self, customer_id: str) -> List[Dict[str, Any]]:
        result = await self._make_request('GET', 'accounts', '/accounts', params={'customer_id': customer_id})
        return result.get('accounts', [])

    async def get_account_balance(self, account_id: str) -> Dict[str, Any]:
        return await self._make_request('GET', 'accounts', f'/accounts/{account_id}/balance')

    # Transaction methods
    async def get_account_transactions(self, account_id: str, start_date: date, end_date: date, limit: int = 1000) -> List[Dict[str, Any]]:
        params = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'limit': limit
        }
        result = await self._make_request('GET', 'transactions', f'/accounts/{account_id}/transactions', params=params)
        return result.get('transactions', [])

    async def get_transactions_by_period(self, start_date: date, end_date: date, customer_id: str = None, limit: int = 5000) -> List[Dict[str, Any]]:
        params = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'limit': limit
        }
        if customer_id:
            params['customer_id'] = customer_id
            
        result = await self._make_request('GET', 'transactions', '/transactions', params=params)
        return result.get('transactions', [])

    # Payment methods
    async def get_customer_payments(self, customer_id: str, start_date: date, end_date: date, limit: int = 1000) -> List[Dict[str, Any]]:
        params = {
            'customer_id': customer_id,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'limit': limit
        }
        result = await self._make_request('GET', 'payments', '/payments', params=params)
        return result.get('payments', [])

    # Card methods
    async def get_customer_cards(self, customer_id: str) -> List[Dict[str, Any]]:
        params = {'customer_id': customer_id}
        result = await self._make_request('GET', 'cards', '/cards', params=params)
        return result.get('cards', [])

    async def get_card_transactions(self, card_id: str, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        params = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat()
        }
        result = await self._make_request('GET', 'cards', f'/cards/{card_id}/transactions', params=params)
        return result.get('transactions', [])

    # Loan methods
    async def get_customer_loans(self, customer_id: str) -> List[Dict[str, Any]]:
        params = {'customer_id': customer_id}
        result = await self._make_request('GET', 'loans', '/loans', params=params)
        return result.get('loans', [])

    async def get_loan_payments(self, loan_id: str, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        params = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat()
        }
        result = await self._make_request('GET', 'loans', f'/loans/{loan_id}/payments', params=params)
        return result.get('payments', [])

class StatementGenerator:
    """Core statement generation engine"""
    
    def __init__(self):
        self.api_client = FinTechAPIClient()
        self.template_env = Environment(loader=FileSystemLoader('templates'))
        self.output_dir = Path('statements')
        self.output_dir.mkdir(exist_ok=True)
        
        # Chart styling
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")

    async def collect_statement_data(self, customer_id: str, period: StatementPeriod) -> StatementData:
        """Collect comprehensive statement data from all services"""
        console.print(f"[yellow]Collecting statement data for customer {customer_id}...[/yellow]")
        
        async with self.api_client:
            with Progress() as progress:
                task = progress.add_task("[cyan]Fetching data...", total=6)
                
                # Get customer accounts
                accounts = await self.api_client.get_customer_accounts(customer_id)
                progress.update(task, advance=1)
                
                if not accounts:
                    raise ValueError(f"No accounts found for customer {customer_id}")
                
                # Get account balances
                for account in accounts:
                    try:
                        balance_info = await self.api_client.get_account_balance(account['account_id'])
                        account.update(balance_info)
                    except Exception as e:
                        logger.warning(f"Failed to get balance for account {account['account_id']}: {e}")
                        account.update({
                            'current_balance': account.get('balance', 0),
                            'available_balance': account.get('balance', 0),
                            'pending_credits': 0,
                            'pending_debits': 0
                        })
                progress.update(task, advance=1)
                
                # Get transactions
                all_transactions = []
                for account in accounts:
                    try:
                        tx_list = await self.api_client.get_account_transactions(
                            account['account_id'], period.start_date, period.end_date
                        )
                        all_transactions.extend(tx_list)
                    except Exception as e:
                        logger.warning(f"Failed to get transactions for account {account['account_id']}: {e}")
                progress.update(task, advance=1)
                
                # Get payments
                try:
                    payments = await self.api_client.get_customer_payments(
                        customer_id, period.start_date, period.end_date
                    )
                except Exception as e:
                    logger.warning(f"Failed to get payments: {e}")
                    payments = []
                progress.update(task, advance=1)
                
                # Get cards and card transactions
                try:
                    cards = await self.api_client.get_customer_cards(customer_id)
                    for card in cards:
                        try:
                            card_txs = await self.api_client.get_card_transactions(
                                card['card_id'], period.start_date, period.end_date
                            )
                            card['transactions'] = card_txs
                        except Exception as e:
                            logger.warning(f"Failed to get transactions for card {card['card_id']}: {e}")
                            card['transactions'] = []
                except Exception as e:
                    logger.warning(f"Failed to get cards: {e}")
                    cards = []
                progress.update(task, advance=1)
                
                # Get loans and loan payments
                try:
                    loans = await self.api_client.get_customer_loans(customer_id)
                    for loan in loans:
                        try:
                            loan_payments = await self.api_client.get_loan_payments(
                                loan['loan_id'], period.start_date, period.end_date
                            )
                            loan['payments'] = loan_payments
                        except Exception as e:
                            logger.warning(f"Failed to get payments for loan {loan['loan_id']}: {e}")
                            loan['payments'] = []
                except Exception as e:
                    logger.warning(f"Failed to get loans: {e}")
                    loans = []
                progress.update(task, advance=1)
        
        # Create customer profile
        customer = CustomerProfile(
            customer_id=customer_id,
            name=f"Customer {customer_id}",  # Mock data
            email=f"customer.{customer_id}@example.com",
            address={
                "street": "123 Main Street",
                "city": "Financial District", 
                "state": "NY",
                "zip": "10001"
            },
            phone="(555) 123-4567",
            account_ids=[acc['account_id'] for acc in accounts],
            preferences={"statement_format": "pdf", "delivery_method": "email"}
        )
        
        # Calculate summary
        summary = self._calculate_summary(accounts, all_transactions, payments, cards, loans, period)
        
        # Create statement data
        statement_data = StatementData(
            statement_id=f"stmt_{customer_id}_{period.start_date}_{period.end_date}",
            customer=customer,
            period=period,
            accounts=accounts,
            transactions=all_transactions,
            payments=payments,
            cards=cards,
            loans=loans,
            summary=summary,
            generated_at=datetime.now()
        )
        
        return statement_data

    def _calculate_summary(self, accounts: List[Dict], transactions: List[Dict], 
                          payments: List[Dict], cards: List[Dict], loans: List[Dict],
                          period: StatementPeriod) -> Dict[str, Any]:
        """Calculate statement summary statistics"""
        
        # Account summaries
        total_balance = sum(float(acc.get('current_balance', 0)) for acc in accounts)
        total_available = sum(float(acc.get('available_balance', 0)) for acc in accounts)
        
        # Transaction summaries
        total_credits = sum(float(tx.get('amount', 0)) for tx in transactions if tx.get('transaction_type') == 'credit')
        total_debits = sum(float(tx.get('amount', 0)) for tx in transactions if tx.get('transaction_type') == 'debit')
        net_change = total_credits - total_debits
        
        # Payment summaries
        total_payments = sum(float(pay.get('amount', 0)) for pay in payments)
        completed_payments = [pay for pay in payments if pay.get('status') == 'completed']
        
        # Card summaries
        total_card_spend = 0
        for card in cards:
            card_transactions = card.get('transactions', [])
            card_spend = sum(float(tx.get('amount', 0)) for tx in card_transactions)
            total_card_spend += card_spend
        
        # Loan summaries
        total_loan_balance = sum(float(loan.get('outstanding_balance', 0)) for loan in loans)
        total_loan_payments = 0
        for loan in loans:
            loan_payments = loan.get('payments', [])
            loan_payment_sum = sum(float(payment.get('amount', 0)) for payment in loan_payments)
            total_loan_payments += loan_payment_sum
        
        return {
            'period': {
                'start_date': period.start_date.isoformat(),
                'end_date': period.end_date.isoformat(),
                'days': (period.end_date - period.start_date).days,
                'description': period.description
            },
            'accounts': {
                'count': len(accounts),
                'total_balance': round(total_balance, 2),
                'available_balance': round(total_available, 2),
                'types': list(set(acc.get('account_type') for acc in accounts))
            },
            'transactions': {
                'count': len(transactions),
                'total_credits': round(total_credits, 2),
                'total_debits': round(total_debits, 2),
                'net_change': round(net_change, 2)
            },
            'payments': {
                'count': len(payments),
                'completed_count': len(completed_payments),
                'total_amount': round(total_payments, 2)
            },
            'cards': {
                'count': len(cards),
                'total_spend': round(total_card_spend, 2)
            },
            'loans': {
                'count': len(loans),
                'total_balance': round(total_loan_balance, 2),
                'total_payments': round(total_loan_payments, 2)
            }
        }

    def generate_visualizations(self, statement_data: StatementData) -> Dict[str, str]:
        """Generate charts and visualizations for the statement"""
        viz_dir = self.output_dir / 'visualizations' / statement_data.statement_id
        viz_dir.mkdir(parents=True, exist_ok=True)
        
        chart_paths = {}
        
        # 1. Account Balance Overview (Pie Chart)
        if statement_data.accounts:
            fig = plt.figure(figsize=(10, 6))
            
            account_balances = [float(acc.get('current_balance', 0)) for acc in statement_data.accounts]
            account_labels = [f"{acc.get('account_type', 'Unknown')} ({acc.get('account_id', '')[:8]})" 
                             for acc in statement_data.accounts]
            
            plt.pie(account_balances, labels=account_labels, autopct='%1.1f%%')
            plt.title('Account Balance Distribution')
            
            balance_chart_path = viz_dir / 'account_balances.png'
            plt.savefig(balance_chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            chart_paths['account_balances'] = str(balance_chart_path)
        
        # 2. Transaction Timeline (Line Chart)
        if statement_data.transactions:
            df_tx = pd.DataFrame(statement_data.transactions)
            df_tx['created_at'] = pd.to_datetime(df_tx['created_at'])
            df_tx['amount'] = pd.to_numeric(df_tx['amount'])
            df_tx['date'] = df_tx['created_at'].dt.date
            
            daily_summary = df_tx.groupby(['date', 'transaction_type'])['amount'].sum().unstack(fill_value=0)
            
            fig, ax = plt.subplots(figsize=(12, 6))
            if 'credit' in daily_summary.columns:
                ax.plot(daily_summary.index, daily_summary['credit'], label='Credits', color='green', marker='o')
            if 'debit' in daily_summary.columns:
                ax.plot(daily_summary.index, daily_summary['debit'], label='Debits', color='red', marker='s')
            
            ax.set_title('Daily Transaction Activity')
            ax.set_xlabel('Date')
            ax.set_ylabel('Amount ($)')
            ax.legend()
            ax.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            
            timeline_chart_path = viz_dir / 'transaction_timeline.png'
            plt.savefig(timeline_chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            chart_paths['transaction_timeline'] = str(timeline_chart_path)
        
        # 3. Payment Status Distribution (Bar Chart)
        if statement_data.payments:
            payment_status_counts = {}
            for payment in statement_data.payments:
                status = payment.get('status', 'unknown')
                payment_status_counts[status] = payment_status_counts.get(status, 0) + 1
            
            fig, ax = plt.subplots(figsize=(10, 6))
            statuses = list(payment_status_counts.keys())
            counts = list(payment_status_counts.values())
            
            colors_map = {'completed': 'green', 'pending': 'orange', 'failed': 'red', 'unknown': 'gray'}
            bar_colors = [colors_map.get(status, 'blue') for status in statuses]
            
            ax.bar(statuses, counts, color=bar_colors)
            ax.set_title('Payment Status Distribution')
            ax.set_ylabel('Number of Payments')
            
            payment_chart_path = viz_dir / 'payment_status.png'
            plt.savefig(payment_chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            chart_paths['payment_status'] = str(payment_chart_path)
        
        # 4. Monthly Spending Trend (if sufficient data)
        if statement_data.transactions:
            df_tx = pd.DataFrame(statement_data.transactions)
            df_tx['created_at'] = pd.to_datetime(df_tx['created_at'])
            df_tx['amount'] = pd.to_numeric(df_tx['amount'])
            df_tx['month'] = df_tx['created_at'].dt.to_period('M')
            
            monthly_debits = df_tx[df_tx['transaction_type'] == 'debit'].groupby('month')['amount'].sum()
            
            if len(monthly_debits) > 1:
                fig, ax = plt.subplots(figsize=(10, 6))
                monthly_debits.plot(kind='bar', ax=ax, color='red', alpha=0.7)
                ax.set_title('Monthly Spending Trend')
                ax.set_ylabel('Total Spending ($)')
                ax.set_xlabel('Month')
                plt.xticks(rotation=45)
                
                spending_chart_path = viz_dir / 'spending_trend.png'
                plt.savefig(spending_chart_path, dpi=300, bbox_inches='tight')
                plt.close()
                chart_paths['spending_trend'] = str(spending_chart_path)
        
        return chart_paths

    async def generate_pdf_statement(self, statement_data: StatementData) -> str:
        """Generate PDF statement using ReportLab"""
        pdf_path = self.output_dir / f"{statement_data.statement_id}.pdf"
        
        # Create PDF document
        doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.darkblue
        )
        story.append(Paragraph("Financial Statement", title_style))
        
        # Statement period and customer info
        info_style = styles['Normal']
        story.append(Paragraph(f"<b>Statement Period:</b> {statement_data.period.start_date} to {statement_data.period.end_date}", info_style))
        story.append(Paragraph(f"<b>Customer:</b> {statement_data.customer.name}", info_style))
        story.append(Paragraph(f"<b>Customer ID:</b> {statement_data.customer.customer_id}", info_style))
        story.append(Paragraph(f"<b>Generated:</b> {statement_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')}", info_style))
        story.append(Spacer(1, 20))
        
        # Summary section
        story.append(Paragraph("Account Summary", styles['Heading2']))
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Balance', f"${statement_data.summary['accounts']['total_balance']:,.2f}"],
            ['Available Balance', f"${statement_data.summary['accounts']['available_balance']:,.2f}"],
            ['Number of Accounts', str(statement_data.summary['accounts']['count'])],
            ['Transaction Count', str(statement_data.summary['transactions']['count'])],
            ['Total Credits', f"${statement_data.summary['transactions']['total_credits']:,.2f}"],
            ['Total Debits', f"${statement_data.summary['transactions']['total_debits']:,.2f}"],
            ['Net Change', f"${statement_data.summary['transactions']['net_change']:,.2f}"]
        ]
        
        summary_table = RLTable(summary_data)
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(summary_table)
        story.append(Spacer(1, 20))
        
        # Account details
        if statement_data.accounts:
            story.append(Paragraph("Account Details", styles['Heading2']))
            
            account_data = [['Account ID', 'Type', 'Balance', 'Available', 'Status']]
            for account in statement_data.accounts:
                account_data.append([
                    account.get('account_id', '')[:12],
                    account.get('account_type', ''),
                    f"${float(account.get('current_balance', 0)):,.2f}",
                    f"${float(account.get('available_balance', 0)):,.2f}",
                    'Locked' if account.get('is_locked') else 'Active'
                ])
            
            account_table = RLTable(account_data)
            account_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(account_table)
            story.append(PageBreak())
        
        # Transaction history (last 20 transactions)
        if statement_data.transactions:
            story.append(Paragraph("Recent Transactions", styles['Heading2']))
            
            # Sort transactions by date
            sorted_transactions = sorted(
                statement_data.transactions,
                key=lambda x: x.get('created_at', ''),
                reverse=True
            )[:20]
            
            tx_data = [['Date', 'Account', 'Type', 'Amount', 'Description']]
            for tx in sorted_transactions:
                date_str = tx.get('created_at', '')[:10] if tx.get('created_at') else ''
                tx_data.append([
                    date_str,
                    tx.get('account_id', '')[:8],
                    tx.get('transaction_type', '').upper(),
                    f"${float(tx.get('amount', 0)):,.2f}",
                    (tx.get('description', '') or 'N/A')[:30]
                ])
            
            tx_table = RLTable(tx_data, colWidths=[1*inch, 1*inch, 0.7*inch, 1*inch, 2.3*inch])
            tx_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(tx_table)
        
        # Build PDF
        doc.build(story)
        
        console.print(f"[green]PDF statement generated: {pdf_path}[/green]")
        return str(pdf_path)

    async def generate_excel_statement(self, statement_data: StatementData) -> str:
        """Generate Excel statement with multiple worksheets"""
        excel_path = self.output_dir / f"{statement_data.statement_id}.xlsx"
        
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            # Summary worksheet
            summary_df = pd.DataFrame([
                ['Statement ID', statement_data.statement_id],
                ['Customer', statement_data.customer.name],
                ['Period Start', statement_data.period.start_date],
                ['Period End', statement_data.period.end_date],
                ['Generated', statement_data.generated_at],
                ['', ''],
                ['Total Balance', statement_data.summary['accounts']['total_balance']],
                ['Available Balance', statement_data.summary['accounts']['available_balance']],
                ['Transaction Count', statement_data.summary['transactions']['count']],
                ['Total Credits', statement_data.summary['transactions']['total_credits']],
                ['Total Debits', statement_data.summary['transactions']['total_debits']],
                ['Net Change', statement_data.summary['transactions']['net_change']]
            ], columns=['Metric', 'Value'])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Accounts worksheet
            if statement_data.accounts:
                accounts_df = pd.DataFrame(statement_data.accounts)
                accounts_df.to_excel(writer, sheet_name='Accounts', index=False)
            
            # Transactions worksheet
            if statement_data.transactions:
                transactions_df = pd.DataFrame(statement_data.transactions)
                transactions_df.to_excel(writer, sheet_name='Transactions', index=False)
            
            # Payments worksheet
            if statement_data.payments:
                payments_df = pd.DataFrame(statement_data.payments)
                payments_df.to_excel(writer, sheet_name='Payments', index=False)
            
            # Cards worksheet
            if statement_data.cards:
                cards_df = pd.DataFrame(statement_data.cards)
                cards_df.to_excel(writer, sheet_name='Cards', index=False)
            
            # Loans worksheet
            if statement_data.loans:
                loans_df = pd.DataFrame(statement_data.loans)
                loans_df.to_excel(writer, sheet_name='Loans', index=False)
        
        console.print(f"[green]Excel statement generated: {excel_path}[/green]")
        return str(excel_path)

    async def generate_html_statement(self, statement_data: StatementData) -> str:
        """Generate interactive HTML statement with charts"""
        
        # Generate visualizations first
        chart_paths = self.generate_visualizations(statement_data)
        
        # HTML template
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Financial Statement - {{ customer.name }}</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
                .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }
                .summary-card { background-color: #f9f9f9; padding: 15px; border-radius: 5px; border-left: 4px solid #007acc; }
                .chart { text-align: center; margin: 20px 0; }
                .chart img { max-width: 100%; height: auto; }
                table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
                .positive { color: green; }
                .negative { color: red; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Financial Statement</h1>
                <p><strong>Customer:</strong> {{ customer.name }}</p>
                <p><strong>Period:</strong> {{ period.start_date }} to {{ period.end_date }}</p>
                <p><strong>Generated:</strong> {{ generated_at.strftime('%Y-%m-%d %H:%M:%S') }}</p>
            </div>
            
            <h2>Summary</h2>
            <div class="summary">
                <div class="summary-card">
                    <h3>Account Balance</h3>
                    <p><strong>${{ "%.2f"|format(summary.accounts.total_balance) }}</strong></p>
                    <p>Available: ${{ "%.2f"|format(summary.accounts.available_balance) }}</p>
                </div>
                <div class="summary-card">
                    <h3>Transaction Activity</h3>
                    <p>Count: {{ summary.transactions.count }}</p>
                    <p class="positive">Credits: ${{ "%.2f"|format(summary.transactions.total_credits) }}</p>
                    <p class="negative">Debits: ${{ "%.2f"|format(summary.transactions.total_debits) }}</p>
                </div>
                <div class="summary-card">
                    <h3>Payments</h3>
                    <p>Total: {{ summary.payments.count }}</p>
                    <p>Amount: ${{ "%.2f"|format(summary.payments.total_amount) }}</p>
                </div>
            </div>
            
            {% if charts %}
            <h2>Visual Analysis</h2>
            {% for chart_name, chart_path in charts.items() %}
            <div class="chart">
                <h3>{{ chart_name|replace('_', ' ')|title }}</h3>
                <img src="{{ chart_path }}" alt="{{ chart_name }}">
            </div>
            {% endfor %}
            {% endif %}
            
            <h2>Account Details</h2>
            <table>
                <tr>
                    <th>Account ID</th>
                    <th>Type</th>
                    <th>Balance</th>
                    <th>Available</th>
                    <th>Status</th>
                </tr>
                {% for account in accounts %}
                <tr>
                    <td>{{ account.account_id }}</td>
                    <td>{{ account.account_type }}</td>
                    <td>${{ "%.2f"|format(account.current_balance) }}</td>
                    <td>${{ "%.2f"|format(account.available_balance) }}</td>
                    <td>{{ 'Locked' if account.is_locked else 'Active' }}</td>
                </tr>
                {% endfor %}
            </table>
            
            <h2>Recent Transactions</h2>
            <table>
                <tr>
                    <th>Date</th>
                    <th>Account</th>
                    <th>Type</th>
                    <th>Amount</th>
                    <th>Description</th>
                </tr>
                {% for tx in transactions[:20] %}
                <tr>
                    <td>{{ tx.created_at[:10] }}</td>
                    <td>{{ tx.account_id[:8] }}</td>
                    <td>{{ tx.transaction_type.upper() }}</td>
                    <td class="{{ 'positive' if tx.transaction_type == 'credit' else 'negative' }}">${{ "%.2f"|format(tx.amount) }}</td>
                    <td>{{ tx.description or 'N/A' }}</td>
                </tr>
                {% endfor %}
            </table>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_content = template.render(
            customer=statement_data.customer,
            period=statement_data.period,
            summary=statement_data.summary,
            accounts=statement_data.accounts,
            transactions=statement_data.transactions,
            payments=statement_data.payments,
            cards=statement_data.cards,
            loans=statement_data.loans,
            generated_at=statement_data.generated_at,
            charts=chart_paths
        )
        
        html_path = self.output_dir / f"{statement_data.statement_id}.html"
        with open(html_path, 'w') as f:
            f.write(html_content)
        
        console.print(f"[green]HTML statement generated: {html_path}[/green]")
        return str(html_path)

class StatementScheduler:
    """Automated statement generation scheduler"""
    
    def __init__(self):
        self.generator = StatementGenerator()
        self.customer_list = []  # Could be loaded from database
        
    def setup_monthly_statements(self):
        """Schedule monthly statement generation"""
        schedule.every().month.do(self._generate_monthly_statements)
        console.print("[cyan]Monthly statement generation scheduled[/cyan]")
    
    def setup_weekly_summaries(self):
        """Schedule weekly summary reports"""
        schedule.every().week.do(self._generate_weekly_summaries)
        console.print("[cyan]Weekly summary generation scheduled[/cyan]")
    
    async def _generate_monthly_statements(self):
        """Generate monthly statements for all customers"""
        last_month_end = date.today().replace(day=1) - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        
        period = StatementPeriod(
            start_date=last_month_start,
            end_date=last_month_end,
            period_type="monthly",
            description=f"Monthly Statement - {last_month_start.strftime('%B %Y')}"
        )
        
        # Mock customer list - in production, this would come from a database
        customer_ids = ["cust_demo123", "cust_demo456", "cust_demo789"]
        
        for customer_id in customer_ids:
            try:
                await self.generate_customer_statement(customer_id, period, formats=['pdf', 'excel'])
            except Exception as e:
                logger.error(f"Failed to generate monthly statement for {customer_id}: {e}")
    
    async def _generate_weekly_summaries(self):
        """Generate weekly summary reports"""
        week_end = date.today()
        week_start = week_end - timedelta(days=7)
        
        period = StatementPeriod(
            start_date=week_start,
            end_date=week_end,
            period_type="weekly",
            description=f"Weekly Summary - {week_start} to {week_end}"
        )
        
        customer_ids = ["cust_demo123", "cust_demo456", "cust_demo789"]
        
        for customer_id in customer_ids:
            try:
                await self.generate_customer_statement(customer_id, period, formats=['html'])
            except Exception as e:
                logger.error(f"Failed to generate weekly summary for {customer_id}: {e}")
    
    async def generate_customer_statement(self, customer_id: str, period: StatementPeriod, 
                                        formats: List[str] = ['pdf']):
        """Generate statement for a specific customer"""
        try:
            statement_data = await self.generator.collect_statement_data(customer_id, period)
            
            generated_files = []
            for format_type in formats:
                if format_type == 'pdf':
                    file_path = await self.generator.generate_pdf_statement(statement_data)
                elif format_type == 'excel':
                    file_path = await self.generator.generate_excel_statement(statement_data)
                elif format_type == 'html':
                    file_path = await self.generator.generate_html_statement(statement_data)
                else:
                    logger.warning(f"Unknown format: {format_type}")
                    continue
                
                generated_files.append(file_path)
            
            return generated_files
        except Exception as e:
            logger.error(f"Failed to generate statement for {customer_id}: {e}")
            raise
    
    def run_scheduler(self):
        """Run the statement scheduler"""
        console.print("[cyan]Statement scheduler started. Press Ctrl+C to stop.[/cyan]")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            console.print("\n[yellow]Scheduler stopped[/yellow]")

# CLI Application
app = typer.Typer(help="FinTech Statement Aggregator - Comprehensive financial reporting")

@app.command()
def generate(
    customer_id: str,
    start_date: str = typer.Option(..., help="Start date (YYYY-MM-DD)"),
    end_date: str = typer.Option(..., help="End date (YYYY-MM-DD)"), 
    format: str = typer.Option("pdf", help="Output format: pdf, excel, html, all"),
    output_dir: str = typer.Option("statements", help="Output directory")
):
    """Generate statement for a specific customer and period"""
    
    async def run_generation():
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
            
            period = StatementPeriod(
                start_date=start,
                end_date=end,
                period_type="custom",
                description=f"Custom Statement - {start} to {end}"
            )
            
            generator = StatementGenerator()
            generator.output_dir = Path(output_dir)
            generator.output_dir.mkdir(exist_ok=True)
            
            statement_data = await generator.collect_statement_data(customer_id, period)
            
            formats = ['pdf', 'excel', 'html'] if format == 'all' else [format]
            
            for fmt in formats:
                if fmt == 'pdf':
                    await generator.generate_pdf_statement(statement_data)
                elif fmt == 'excel':
                    await generator.generate_excel_statement(statement_data)
                elif fmt == 'html':
                    await generator.generate_html_statement(statement_data)
            
            console.print(f"[green]Statement generation completed for customer {customer_id}[/green]")
            
        except Exception as e:
            console.print(f"[red]Statement generation failed: {e}[/red]")
            raise typer.Exit(1)
    
    asyncio.run(run_generation())

@app.command()
def monthly(
    customer_id: str = typer.Option(None, help="Specific customer ID (optional)"),
    month: int = typer.Option(None, help="Month (1-12, default: last month)"),
    year: int = typer.Option(None, help="Year (default: current year)")
):
    """Generate monthly statements"""
    
    async def run_monthly():
        if month is None:
            # Default to last month
            today = date.today()
            last_month = today.replace(day=1) - timedelta(days=1)
            month = last_month.month
            year = last_month.year if year is None else year
        else:
            year = year or date.today().year
        
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        period = StatementPeriod(
            start_date=start_date,
            end_date=end_date,
            period_type="monthly",
            description=f"Monthly Statement - {calendar.month_name[month]} {year}"
        )
        
        scheduler = StatementScheduler()
        
        if customer_id:
            # Generate for specific customer
            await scheduler.generate_customer_statement(customer_id, period, ['pdf', 'excel', 'html'])
        else:
            # Generate for all customers
            customer_ids = ["cust_demo123", "cust_demo456", "cust_demo789"]  # Mock data
            for cid in customer_ids:
                try:
                    await scheduler.generate_customer_statement(cid, period, ['pdf', 'excel'])
                    console.print(f"[green]Monthly statement completed for {cid}[/green]")
                except Exception as e:
                    console.print(f"[red]Failed for {cid}: {e}[/red]")
    
    asyncio.run(run_monthly())

@app.command()
def schedule():
    """Start automated statement scheduler"""
    scheduler = StatementScheduler()
    scheduler.setup_monthly_statements()
    scheduler.setup_weekly_summaries()
    scheduler.run_scheduler()

@app.command()
def batch(
    config_file: str = typer.Argument(..., help="JSON configuration file with batch settings")
):
    """Run batch statement generation from configuration file"""
    
    async def run_batch():
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            generator = StatementGenerator()
            
            for job in config.get('jobs', []):
                customer_id = job['customer_id']
                start_date = datetime.strptime(job['start_date'], "%Y-%m-%d").date()
                end_date = datetime.strptime(job['end_date'], "%Y-%m-%d").date()
                formats = job.get('formats', ['pdf'])
                
                period = StatementPeriod(
                    start_date=start_date,
                    end_date=end_date,
                    period_type="batch",
                    description=job.get('description', f"Batch Statement - {start_date} to {end_date}")
                )
                
                console.print(f"[yellow]Processing {customer_id}...[/yellow]")
                
                statement_data = await generator.collect_statement_data(customer_id, period)
                
                for fmt in formats:
                    if fmt == 'pdf':
                        await generator.generate_pdf_statement(statement_data)
                    elif fmt == 'excel':
                        await generator.generate_excel_statement(statement_data)
                    elif fmt == 'html':
                        await generator.generate_html_statement(statement_data)
                
                console.print(f"[green]Completed {customer_id}[/green]")
            
            console.print("[green]Batch processing completed[/green]")
            
        except Exception as e:
            console.print(f"[red]Batch processing failed: {e}[/red]")
            raise typer.Exit(1)
    
    asyncio.run(run_batch())

if __name__ == "__main__":
    app()