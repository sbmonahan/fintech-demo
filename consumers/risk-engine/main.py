#!/usr/bin/env python3
"""
Risk Engine for FinTech Demo System

Real-time risk assessment engine that monitors transactions, accounts, 
and payment patterns to identify fraud, money laundering, and other 
financial crimes. Integrates with all FinTech API services.

Features:
- Real-time transaction monitoring and scoring
- Account behavior analysis
- Fraud pattern detection using ML models
- Risk threshold alerting and reporting
- Regulatory compliance checks
- Batch risk assessment jobs
"""

import asyncio
import logging
import json
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path

import aiohttp
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, TaskID
from rich import print as rprint
from dotenv import load_dotenv
import redis
import schedule
import time
from prometheus_client import Counter, Histogram, Gauge, start_http_server

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('risk_engine.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Rich console
console = Console()

# Prometheus metrics
RISK_SCORES = Histogram('risk_engine_risk_scores', 'Distribution of risk scores')
FRAUD_ALERTS = Counter('risk_engine_fraud_alerts_total', 'Total fraud alerts generated')
PROCESSING_TIME = Histogram('risk_engine_processing_seconds', 'Time spent processing risk assessments')
ACCOUNTS_MONITORED = Gauge('risk_engine_accounts_monitored', 'Number of accounts currently monitored')

@dataclass
class RiskAssessment:
    """Risk assessment result data structure"""
    assessment_id: str
    entity_type: str  # account, transaction, payment, card, loan
    entity_id: str
    risk_score: float  # 0-100 scale
    risk_level: str    # low, medium, high, critical
    factors: List[str]
    confidence: float
    timestamp: datetime
    details: Dict[str, Any]

@dataclass
class AlertRule:
    """Risk alert rule configuration"""
    rule_id: str
    name: str
    description: str
    entity_types: List[str]
    threshold: float
    severity: str
    enabled: bool

class FinTechAPIClient:
    """Async HTTP client for FinTech API services"""
    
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
        self.timeout = aiohttp.ClientTimeout(total=30)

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
        """Make HTTP request to API service"""
        if not self.session:
            raise RuntimeError("API client not initialized. Use within async context manager.")
        
        url = f"{self.base_urls[service]}/{endpoint.lstrip('/')}"
        
        try:
            async with self.session.request(method, url, **kwargs) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"API request failed: {method} {url} -> {response.status}")
                    response.raise_for_status()
        except asyncio.TimeoutError:
            logger.error(f"Request timeout: {method} {url}")
            raise
        except aiohttp.ClientError as e:
            logger.error(f"Client error: {method} {url} -> {e}")
            raise

    # Account methods
    async def get_accounts(self, **params) -> Dict[str, Any]:
        return await self._make_request('GET', 'accounts', '/accounts', params=params)

    async def get_account(self, account_id: str) -> Dict[str, Any]:
        return await self._make_request('GET', 'accounts', f'/accounts/{account_id}')

    async def get_account_balance(self, account_id: str) -> Dict[str, Any]:
        return await self._make_request('GET', 'accounts', f'/accounts/{account_id}/balance')

    # Transaction methods
    async def get_transactions(self, **params) -> Dict[str, Any]:
        return await self._make_request('GET', 'transactions', '/transactions', params=params)

    async def get_account_transactions(self, account_id: str, **params) -> Dict[str, Any]:
        return await self._make_request('GET', 'transactions', f'/accounts/{account_id}/transactions', params=params)

    # Payment methods
    async def get_payments(self, **params) -> Dict[str, Any]:
        return await self._make_request('GET', 'payments', '/payments', params=params)

    # Card methods
    async def get_cards(self, **params) -> Dict[str, Any]:
        return await self._make_request('GET', 'cards', '/cards', params=params)

    # Loan methods
    async def get_loans(self, **params) -> Dict[str, Any]:
        return await self._make_request('GET', 'loans', '/loans', params=params)

class RiskScoringEngine:
    """Machine learning-based risk scoring engine"""
    
    def __init__(self):
        self.isolation_forest = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        
    def extract_features(self, entity_data: Dict[str, Any], entity_type: str) -> np.ndarray:
        """Extract numerical features for ML model"""
        features = []
        
        if entity_type == 'transaction':
            features.extend([
                float(entity_data.get('amount', 0)),
                self._time_of_day_score(entity_data.get('created_at', '')),
                self._day_of_week_score(entity_data.get('created_at', '')),
                len(entity_data.get('description', '')),
                1.0 if entity_data.get('transaction_type') == 'debit' else 0.0
            ])
        elif entity_type == 'account':
            features.extend([
                float(entity_data.get('balance', 0)),
                self._account_age_score(entity_data.get('created_at', '')),
                len(entity_data.get('account_number', '')),
                1.0 if entity_data.get('is_locked') else 0.0
            ])
        elif entity_type == 'payment':
            features.extend([
                float(entity_data.get('amount', 0)),
                self._time_of_day_score(entity_data.get('created_at', '')),
                len(entity_data.get('description', '')),
                self._payment_type_score(entity_data.get('payment_type'))
            ])
        else:
            # Default feature set for unknown entity types
            features = [0.0] * 5
            
        return np.array(features).reshape(1, -1)
    
    def _time_of_day_score(self, timestamp_str: str) -> float:
        """Score based on time of day (0-1, higher = more suspicious)"""
        try:
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            hour = dt.hour
            # Higher risk during off-hours (22:00-06:00)
            if hour >= 22 or hour <= 6:
                return 1.0
            elif hour >= 18 or hour <= 8:
                return 0.7
            else:
                return 0.3
        except:
            return 0.5
    
    def _day_of_week_score(self, timestamp_str: str) -> float:
        """Score based on day of week (0-1, higher = more suspicious)"""
        try:
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            # Higher risk on weekends
            if dt.weekday() >= 5:  # Saturday, Sunday
                return 0.8
            else:
                return 0.2
        except:
            return 0.5
    
    def _account_age_score(self, timestamp_str: str) -> float:
        """Score based on account age (0-1, higher = newer account)"""
        try:
            dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            age_days = (datetime.now() - dt.replace(tzinfo=None)).days
            # Higher risk for very new accounts
            if age_days < 7:
                return 1.0
            elif age_days < 30:
                return 0.7
            elif age_days < 90:
                return 0.3
            else:
                return 0.1
        except:
            return 0.5
    
    def _payment_type_score(self, payment_type: str) -> float:
        """Score based on payment type"""
        risk_scores = {
            'wire_transfer': 0.8,
            'ach_transfer': 0.4,
            'card_payment': 0.3,
            'direct_deposit': 0.1,
            'check': 0.2
        }
        return risk_scores.get(payment_type, 0.5)
    
    def train_model(self, training_data: List[Dict[str, Any]], entity_types: List[str]):
        """Train the anomaly detection model"""
        logger.info(f"Training risk model with {len(training_data)} samples")
        
        features_list = []
        for data, entity_type in zip(training_data, entity_types):
            features = self.extract_features(data, entity_type)
            features_list.append(features.flatten())
        
        if features_list:
            X = np.array(features_list)
            X_scaled = self.scaler.fit_transform(X)
            self.isolation_forest.fit(X_scaled)
            self.is_trained = True
            logger.info("Risk model training completed")
        else:
            logger.warning("No valid features extracted for training")
    
    def calculate_risk_score(self, entity_data: Dict[str, Any], entity_type: str) -> Tuple[float, float, List[str]]:
        """Calculate risk score for an entity"""
        features = self.extract_features(entity_data, entity_type)
        risk_factors = []
        base_score = 0.0
        confidence = 0.5
        
        if self.is_trained:
            try:
                features_scaled = self.scaler.transform(features)
                anomaly_score = self.isolation_forest.decision_function(features_scaled)[0]
                is_anomaly = self.isolation_forest.predict(features_scaled)[0] == -1
                
                # Convert anomaly score to 0-100 risk score
                base_score = max(0, min(100, (0.5 - anomaly_score) * 100))
                confidence = 0.8
                
                if is_anomaly:
                    risk_factors.append("Anomalous behavior pattern detected")
                    base_score = max(base_score, 60)
            except Exception as e:
                logger.warning(f"ML model prediction failed: {e}")
        
        # Rule-based adjustments
        rule_score, rule_factors = self._apply_business_rules(entity_data, entity_type)
        final_score = min(100, max(base_score, rule_score))
        risk_factors.extend(rule_factors)
        
        RISK_SCORES.observe(final_score)
        return final_score, confidence, risk_factors
    
    def _apply_business_rules(self, entity_data: Dict[str, Any], entity_type: str) -> Tuple[float, List[str]]:
        """Apply business rule-based risk scoring"""
        score = 0.0
        factors = []
        
        if entity_type == 'transaction':
            amount = float(entity_data.get('amount', 0))
            
            # Large transaction rule
            if amount > 10000:
                score = max(score, 80)
                factors.append(f"Large transaction amount: ${amount:,.2f}")
            elif amount > 5000:
                score = max(score, 60)
                factors.append(f"High transaction amount: ${amount:,.2f}")
            
            # Round number rule
            if amount % 1000 == 0 and amount > 1000:
                score = max(score, 50)
                factors.append("Round number transaction")
                
        elif entity_type == 'account':
            balance = float(entity_data.get('balance', 0))
            
            # High balance rule
            if balance > 100000:
                score = max(score, 70)
                factors.append(f"High account balance: ${balance:,.2f}")
            
            # Locked account
            if entity_data.get('is_locked'):
                score = max(score, 90)
                factors.append("Account is locked")
                
        elif entity_type == 'payment':
            amount = float(entity_data.get('amount', 0))
            status = entity_data.get('status')
            
            # Failed payment
            if status == 'failed':
                score = max(score, 40)
                factors.append("Failed payment")
            
            # Large payment
            if amount > 25000:
                score = max(score, 85)
                factors.append(f"Large payment amount: ${amount:,.2f}")
        
        return score, factors

class RiskEngineCore:
    """Core risk engine orchestration"""
    
    def __init__(self):
        self.api_client = FinTechAPIClient()
        self.scoring_engine = RiskScoringEngine()
        self.redis_client = None
        self.alert_rules = self._load_alert_rules()
        self.assessments_cache = {}
        
        # Initialize Redis if available
        try:
            redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
            self.redis_client = redis.from_url(redis_url)
            self.redis_client.ping()
            logger.info("Connected to Redis cache")
        except Exception as e:
            logger.warning(f"Redis not available: {e}")
    
    def _load_alert_rules(self) -> List[AlertRule]:
        """Load risk alert rules"""
        return [
            AlertRule(
                rule_id="high_risk_transaction",
                name="High Risk Transaction",
                description="Transaction with risk score > 70",
                entity_types=["transaction"],
                threshold=70.0,
                severity="high",
                enabled=True
            ),
            AlertRule(
                rule_id="critical_risk_account",
                name="Critical Risk Account",
                description="Account with risk score > 85",
                entity_types=["account"],
                threshold=85.0,
                severity="critical",
                enabled=True
            ),
            AlertRule(
                rule_id="suspicious_payment",
                name="Suspicious Payment",
                description="Payment with risk score > 75",
                entity_types=["payment"],
                threshold=75.0,
                severity="high",
                enabled=True
            )
        ]
    
    async def initialize_model(self, training_samples: int = 1000):
        """Initialize and train the ML model with historical data"""
        console.print("[yellow]Initializing risk scoring model...[/yellow]")
        
        async with self.api_client:
            # Collect training data from all services
            training_data = []
            entity_types = []
            
            with Progress() as progress:
                task = progress.add_task("[cyan]Collecting training data...", total=training_samples)
                
                # Get transactions for training
                try:
                    tx_result = await self.api_client.get_transactions(limit=training_samples // 2)
                    for tx in tx_result.get('transactions', []):
                        training_data.append(tx)
                        entity_types.append('transaction')
                        progress.update(task, advance=1)
                except Exception as e:
                    logger.warning(f"Failed to get transactions for training: {e}")
                
                # Get accounts for training
                try:
                    acc_result = await self.api_client.get_accounts(limit=training_samples // 4)
                    for acc in acc_result.get('accounts', []):
                        training_data.append(acc)
                        entity_types.append('account')
                        progress.update(task, advance=1)
                except Exception as e:
                    logger.warning(f"Failed to get accounts for training: {e}")
                
                # Get payments for training
                try:
                    pay_result = await self.api_client.get_payments(limit=training_samples // 4)
                    for pay in pay_result.get('payments', []):
                        training_data.append(pay)
                        entity_types.append('payment')
                        progress.update(task, advance=1)
                except Exception as e:
                    logger.warning(f"Failed to get payments for training: {e}")
        
        if training_data:
            self.scoring_engine.train_model(training_data, entity_types)
            console.print(f"[green]Model trained with {len(training_data)} samples[/green]")
        else:
            console.print("[red]No training data available[/red]")
    
    async def assess_entity_risk(self, entity_id: str, entity_type: str) -> RiskAssessment:
        """Assess risk for a specific entity"""
        assessment_id = f"{entity_type}_{entity_id}_{int(datetime.now().timestamp())}"
        
        # Check cache first
        cache_key = f"risk_assessment_{entity_type}_{entity_id}"
        if self.redis_client:
            try:
                cached = self.redis_client.get(cache_key)
                if cached:
                    cached_data = json.loads(cached)
                    # Return cached result if less than 1 hour old
                    cache_time = datetime.fromisoformat(cached_data['timestamp'])
                    if datetime.now() - cache_time < timedelta(hours=1):
                        return RiskAssessment(**cached_data)
            except Exception as e:
                logger.warning(f"Cache read error: {e}")
        
        async with self.api_client:
            try:
                # Fetch entity data
                entity_data = await self._fetch_entity_data(entity_id, entity_type)
                
                if not entity_data:
                    raise ValueError(f"Entity {entity_id} not found")
                
                # Calculate risk score
                with PROCESSING_TIME.time():
                    risk_score, confidence, factors = self.scoring_engine.calculate_risk_score(
                        entity_data, entity_type
                    )
                
                # Determine risk level
                if risk_score >= 85:
                    risk_level = "critical"
                elif risk_score >= 70:
                    risk_level = "high"
                elif risk_score >= 40:
                    risk_level = "medium"
                else:
                    risk_level = "low"
                
                # Create assessment
                assessment = RiskAssessment(
                    assessment_id=assessment_id,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    risk_score=risk_score,
                    risk_level=risk_level,
                    factors=factors,
                    confidence=confidence,
                    timestamp=datetime.now(),
                    details=entity_data
                )
                
                # Cache result
                if self.redis_client:
                    try:
                        assessment_dict = asdict(assessment)
                        assessment_dict['timestamp'] = assessment.timestamp.isoformat()
                        self.redis_client.setex(
                            cache_key, 
                            3600,  # 1 hour TTL
                            json.dumps(assessment_dict)
                        )
                    except Exception as e:
                        logger.warning(f"Cache write error: {e}")
                
                # Check alert rules
                await self._check_alert_rules(assessment)
                
                return assessment
                
            except Exception as e:
                logger.error(f"Risk assessment failed for {entity_type} {entity_id}: {e}")
                # Return default low-risk assessment on error
                return RiskAssessment(
                    assessment_id=assessment_id,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    risk_score=0.0,
                    risk_level="low",
                    factors=["Assessment failed"],
                    confidence=0.0,
                    timestamp=datetime.now(),
                    details={}
                )
    
    async def _fetch_entity_data(self, entity_id: str, entity_type: str) -> Dict[str, Any]:
        """Fetch entity data from appropriate service"""
        if entity_type == 'account':
            return await self.api_client.get_account(entity_id)
        elif entity_type == 'transaction':
            result = await self.api_client.get_transactions(transaction_id=entity_id, limit=1)
            transactions = result.get('transactions', [])
            return transactions[0] if transactions else None
        elif entity_type == 'payment':
            result = await self.api_client.get_payments(payment_id=entity_id, limit=1)
            payments = result.get('payments', [])
            return payments[0] if payments else None
        elif entity_type == 'card':
            result = await self.api_client.get_cards(card_id=entity_id, limit=1)
            cards = result.get('cards', [])
            return cards[0] if cards else None
        elif entity_type == 'loan':
            result = await self.api_client.get_loans(loan_id=entity_id, limit=1)
            loans = result.get('loans', [])
            return loans[0] if loans else None
        else:
            raise ValueError(f"Unknown entity type: {entity_type}")
    
    async def _check_alert_rules(self, assessment: RiskAssessment):
        """Check if assessment triggers any alert rules"""
        for rule in self.alert_rules:
            if (rule.enabled and 
                assessment.entity_type in rule.entity_types and 
                assessment.risk_score >= rule.threshold):
                
                await self._generate_alert(assessment, rule)
                FRAUD_ALERTS.inc()
    
    async def _generate_alert(self, assessment: RiskAssessment, rule: AlertRule):
        """Generate and log risk alert"""
        alert = {
            'alert_id': f"alert_{int(datetime.now().timestamp())}",
            'rule_id': rule.rule_id,
            'rule_name': rule.name,
            'severity': rule.severity,
            'assessment_id': assessment.assessment_id,
            'entity_type': assessment.entity_type,
            'entity_id': assessment.entity_id,
            'risk_score': assessment.risk_score,
            'risk_level': assessment.risk_level,
            'factors': assessment.factors,
            'timestamp': datetime.now().isoformat()
        }
        
        # Log alert
        logger.warning(f"RISK ALERT: {rule.name} - {assessment.entity_type} {assessment.entity_id} "
                      f"(Score: {assessment.risk_score:.1f})")
        
        # Store alert in Redis
        if self.redis_client:
            try:
                self.redis_client.lpush('risk_alerts', json.dumps(alert))
                self.redis_client.ltrim('risk_alerts', 0, 999)  # Keep last 1000 alerts
            except Exception as e:
                logger.warning(f"Failed to store alert: {e}")
    
    async def monitor_transactions(self, interval_seconds: int = 60):
        """Continuously monitor new transactions"""
        console.print(f"[cyan]Starting transaction monitoring (interval: {interval_seconds}s)[/cyan]")
        
        last_check = datetime.now() - timedelta(minutes=5)
        
        while True:
            try:
                async with self.api_client:
                    # Get recent transactions
                    result = await self.api_client.get_transactions(
                        limit=100,
                        created_after=last_check.isoformat()
                    )
                    
                    transactions = result.get('transactions', [])
                    if transactions:
                        console.print(f"[yellow]Processing {len(transactions)} new transactions[/yellow]")
                        
                        for tx in transactions:
                            try:
                                assessment = await self.assess_entity_risk(
                                    tx['transaction_id'], 'transaction'
                                )
                                
                                if assessment.risk_level in ['high', 'critical']:
                                    console.print(
                                        f"[red]HIGH RISK TRANSACTION: {tx['transaction_id']} "
                                        f"(Score: {assessment.risk_score:.1f})[/red]"
                                    )
                            except Exception as e:
                                logger.error(f"Failed to assess transaction {tx.get('transaction_id')}: {e}")
                        
                        ACCOUNTS_MONITORED.set(len(set(tx.get('account_id') for tx in transactions)))
                
                last_check = datetime.now()
                await asyncio.sleep(interval_seconds)
                
            except Exception as e:
                logger.error(f"Transaction monitoring error: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def generate_risk_report(self, output_file: Optional[str] = None) -> Dict[str, Any]:
        """Generate comprehensive risk assessment report"""
        console.print("[yellow]Generating risk assessment report...[/yellow]")
        
        report_data = {
            'report_id': f"risk_report_{int(datetime.now().timestamp())}",
            'generated_at': datetime.now().isoformat(),
            'summary': {},
            'high_risk_entities': [],
            'recent_alerts': [],
            'statistics': {}
        }
        
        async with self.api_client:
            # Assess accounts
            account_assessments = []
            try:
                acc_result = await self.api_client.get_accounts(limit=50)
                for account in acc_result.get('accounts', []):
                    assessment = await self.assess_entity_risk(
                        account['account_id'], 'account'
                    )
                    account_assessments.append(assessment)
            except Exception as e:
                logger.warning(f"Failed to assess accounts: {e}")
            
            # Assess recent transactions
            tx_assessments = []
            try:
                tx_result = await self.api_client.get_transactions(limit=100)
                for tx in tx_result.get('transactions', []):
                    assessment = await self.assess_entity_risk(
                        tx['transaction_id'], 'transaction'
                    )
                    tx_assessments.append(assessment)
            except Exception as e:
                logger.warning(f"Failed to assess transactions: {e}")
            
            # Assess payments
            payment_assessments = []
            try:
                pay_result = await self.api_client.get_payments(limit=50)
                for payment in pay_result.get('payments', []):
                    assessment = await self.assess_entity_risk(
                        payment['payment_id'], 'payment'
                    )
                    payment_assessments.append(assessment)
            except Exception as e:
                logger.warning(f"Failed to assess payments: {e}")
        
        # Compile results
        all_assessments = account_assessments + tx_assessments + payment_assessments
        
        # Summary statistics
        risk_levels = [a.risk_level for a in all_assessments]
        report_data['summary'] = {
            'total_entities_assessed': len(all_assessments),
            'low_risk': risk_levels.count('low'),
            'medium_risk': risk_levels.count('medium'),
            'high_risk': risk_levels.count('high'),
            'critical_risk': risk_levels.count('critical')
        }
        
        # High risk entities
        high_risk = [a for a in all_assessments if a.risk_level in ['high', 'critical']]
        high_risk.sort(key=lambda x: x.risk_score, reverse=True)
        
        report_data['high_risk_entities'] = [
            {
                'entity_type': a.entity_type,
                'entity_id': a.entity_id,
                'risk_score': a.risk_score,
                'risk_level': a.risk_level,
                'factors': a.factors[:3]  # Top 3 factors
            }
            for a in high_risk[:20]  # Top 20 high-risk entities
        ]
        
        # Recent alerts from Redis
        if self.redis_client:
            try:
                alert_strings = self.redis_client.lrange('risk_alerts', 0, 9)
                report_data['recent_alerts'] = [
                    json.loads(alert_str) for alert_str in alert_strings
                ]
            except Exception as e:
                logger.warning(f"Failed to get recent alerts: {e}")
        
        # Statistics
        if all_assessments:
            scores = [a.risk_score for a in all_assessments]
            report_data['statistics'] = {
                'mean_risk_score': np.mean(scores),
                'median_risk_score': np.median(scores),
                'std_risk_score': np.std(scores),
                'min_risk_score': np.min(scores),
                'max_risk_score': np.max(scores)
            }
        
        # Save report
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            console.print(f"[green]Report saved to {output_file}[/green]")
        
        return report_data

# CLI Application
app = typer.Typer(help="FinTech Risk Engine - Real-time fraud detection and risk assessment")
risk_engine = RiskEngineCore()

@app.command()
def init_model(training_samples: int = 1000):
    """Initialize and train the risk scoring model"""
    asyncio.run(risk_engine.initialize_model(training_samples))

@app.command()
def assess(
    entity_id: str,
    entity_type: str = typer.Option(..., help="Entity type: account, transaction, payment, card, loan")
):
    """Assess risk for a specific entity"""
    async def run_assessment():
        try:
            assessment = await risk_engine.assess_entity_risk(entity_id, entity_type)
            
            console.print(f"\n[bold]Risk Assessment Results[/bold]")
            console.print(f"Entity: {entity_type.upper()} {entity_id}")
            console.print(f"Risk Score: [red]{assessment.risk_score:.1f}/100[/red]")
            console.print(f"Risk Level: [{assessment.risk_level.upper()}]{assessment.risk_level.upper()}[/{assessment.risk_level.upper()}]")
            console.print(f"Confidence: {assessment.confidence:.2f}")
            
            if assessment.factors:
                console.print("\n[bold]Risk Factors:[/bold]")
                for factor in assessment.factors:
                    console.print(f"• {factor}")
            
            return assessment
        except Exception as e:
            console.print(f"[red]Assessment failed: {e}[/red]")
            raise typer.Exit(1)
    
    asyncio.run(run_assessment())

@app.command()
def monitor(interval: int = 60):
    """Start real-time transaction monitoring"""
    asyncio.run(risk_engine.monitor_transactions(interval))

@app.command()
def report(output: str = "risk_report.json"):
    """Generate comprehensive risk assessment report"""
    async def run_report():
        report = await risk_engine.generate_risk_report(output)
        
        console.print("\n[bold]Risk Assessment Report Summary[/bold]")
        
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Risk Level")
        table.add_column("Count")
        table.add_column("Percentage")
        
        total = report['summary']['total_entities_assessed']
        for level in ['low', 'medium', 'high', 'critical']:
            count = report['summary'][f'{level}_risk']
            percentage = (count / total * 100) if total > 0 else 0
            color = 'green' if level == 'low' else 'yellow' if level == 'medium' else 'red'
            table.add_row(
                f"[{color}]{level.upper()}[/{color}]",
                str(count),
                f"{percentage:.1f}%"
            )
        
        console.print(table)
        
        if report['high_risk_entities']:
            console.print(f"\n[bold red]Top High-Risk Entities:[/bold red]")
            for entity in report['high_risk_entities'][:5]:
                console.print(f"• {entity['entity_type']} {entity['entity_id']}: "
                            f"{entity['risk_score']:.1f} ({entity['risk_level']})")
    
    asyncio.run(run_report())

@app.command()
def metrics(port: int = 8000):
    """Start Prometheus metrics server"""
    start_http_server(port)
    console.print(f"[green]Metrics server started on port {port}[/green]")
    console.print("Metrics available at http://localhost:8000/metrics")
    
    # Keep the server running
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Metrics server stopped[/yellow]")

if __name__ == "__main__":
    app()