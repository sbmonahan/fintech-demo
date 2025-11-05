# Risk Engine for FinTech Demo System

An intelligent risk assessment and fraud detection engine that monitors financial transactions, accounts, and operations in real-time. Uses machine learning and business rules to identify suspicious patterns and generate risk scores.

## Features

### Core Capabilities
- **Real-time Risk Scoring**: ML-powered risk assessment for all entities
- **Anomaly Detection**: Isolation Forest algorithm for pattern recognition
- **Fraud Detection**: Multi-layered fraud detection with business rules
- **Alert System**: Configurable risk thresholds and alert rules
- **Continuous Monitoring**: Real-time transaction monitoring
- **Compliance Reporting**: Comprehensive risk assessment reports

### Machine Learning
- **Isolation Forest**: Unsupervised anomaly detection
- **Feature Engineering**: Automated feature extraction from financial data
- **Model Training**: Continuous learning from historical data
- **Confidence Scoring**: Assessment confidence metrics

### Integration
- **Multi-Service**: Integrates with all FinTech API services
- **Redis Caching**: High-performance result caching
- **Prometheus Metrics**: Monitoring and observability
- **Alert Storage**: Persistent alert history

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
```

## Usage

### Initialize the Model
```bash
# Train the ML model with historical data
python main.py init-model --training-samples 1000
```

### Risk Assessment
```bash
# Assess risk for specific entities
python main.py assess TRANSACTION_ID --entity-type transaction
python main.py assess ACCOUNT_ID --entity-type account
python main.py assess PAYMENT_ID --entity-type payment
```

### Real-time Monitoring
```bash
# Start continuous transaction monitoring
python main.py monitor --interval 60
```

### Reporting
```bash
# Generate comprehensive risk report
python main.py report --output risk_report.json
```

### Metrics Server
```bash
# Start Prometheus metrics endpoint
python main.py metrics --port 8000
```

## Risk Scoring

### Score Range
- **0-39**: Low Risk (Green)
- **40-69**: Medium Risk (Yellow)  
- **70-84**: High Risk (Orange)
- **85-100**: Critical Risk (Red)

### Scoring Factors

#### Transaction Risk Factors
- **Amount Thresholds**: Large transactions (>$10k = 80 points, >$5k = 60 points)
- **Timing Patterns**: Off-hours transactions (22:00-06:00 = high risk)
- **Round Numbers**: Exact thousands indicate potential structuring
- **Transaction Type**: Debits carry higher risk than credits
- **Description Analysis**: Length and content analysis

#### Account Risk Factors
- **Balance Anomalies**: Unusually high balances (>$100k = 70 points)
- **Account Age**: New accounts (<7 days = high risk)
- **Lock Status**: Locked accounts = 90 points
- **Activity Patterns**: Frequency and timing analysis

#### Payment Risk Factors
- **Payment Type**: Wire transfers = highest risk, ACH = medium
- **Amount Analysis**: Large payments (>$25k = 85 points)
- **Failure Patterns**: Failed payments indicate risk
- **Recipient Analysis**: Cross-reference with known entities

### Machine Learning Features

#### Feature Engineering
```python
# Automatically extracted features
- Transaction amount (normalized)
- Time of day score (0-1)
- Day of week score (0-1)
- Description length
- Account age score
- Payment type risk score
```

#### Anomaly Detection
```python
# Isolation Forest model parameters
contamination=0.1      # 10% expected anomalies
n_estimators=100       # Forest size
random_state=42        # Reproducible results
```

## Configuration

### Environment Variables
```bash
# API Services
ACCOUNTS_URL=http://localhost:7400/api/v1
TRANSACTIONS_URL=http://localhost:7401/api/v1
PAYMENTS_URL=http://localhost:7402/api/v1
CARDS_URL=http://localhost:7403/api/v1
LOANS_URL=http://localhost:7404/api/v1

# Authentication
DEMO_TOKEN=Bearer demo-token-12345

# Redis (Optional)
REDIS_URL=redis://localhost:6379

# Thresholds
RISK_THRESHOLD_HIGH=70
RISK_THRESHOLD_CRITICAL=85
```

### Alert Rules
```python
# Default alert rules
{
    "high_risk_transaction": {
        "threshold": 70.0,
        "severity": "high",
        "entity_types": ["transaction"]
    },
    "critical_risk_account": {
        "threshold": 85.0,
        "severity": "critical", 
        "entity_types": ["account"]
    },
    "suspicious_payment": {
        "threshold": 75.0,
        "severity": "high",
        "entity_types": ["payment"]
    }
}
```

## API Integration

### Service Communication
```python
# Async HTTP client with retry logic
class FinTechAPIClient:
    - Connection pooling
    - Timeout handling
    - Error recovery
    - Authentication management
```

### Data Flow
1. **Entity Detection**: Monitor API endpoints for new entities
2. **Data Extraction**: Fetch entity details and related data
3. **Feature Engineering**: Extract numerical features for ML
4. **Risk Calculation**: Apply ML model + business rules
5. **Alert Generation**: Check thresholds and generate alerts
6. **Caching**: Store results for performance
7. **Reporting**: Aggregate results for analysis

## Monitoring & Observability

### Prometheus Metrics
```bash
# Available metrics at http://localhost:8000/metrics
risk_engine_risk_scores          # Risk score distribution
risk_engine_fraud_alerts_total   # Alert counter
risk_engine_processing_seconds   # Processing time
risk_engine_accounts_monitored   # Active monitoring gauge
```

### Logging
```python
# Structured logging with levels
INFO:  Normal operations
WARN:  Non-critical issues  
ERROR: Processing failures
DEBUG: Detailed tracing (dev only)
```

### Health Checks
```python
# Monitor service availability
await client.check_health()  # All services
```

## Performance

### Caching Strategy
- **Redis**: 1-hour TTL for risk assessments
- **Memory**: Feature extraction results
- **Database**: Historical alert storage

### Scalability
- **Async Processing**: Non-blocking I/O operations
- **Connection Pooling**: Efficient HTTP client reuse
- **Batch Processing**: Bulk risk assessment capabilities
- **Load Balancing**: Multi-instance deployment ready

## Security

### Data Protection
- **Token Authentication**: Secure API access
- **Input Validation**: Comprehensive data validation
- **Error Handling**: Secure error responses
- **Audit Trail**: Complete operation logging

### Privacy Compliance
- **Data Minimization**: Only required data processing
- **Retention Policies**: Configurable data retention
- **Access Controls**: Role-based access patterns
- **Encryption**: Secure data transmission

## Development

### Testing
```bash
# Run unit tests
pytest tests/

# Integration tests
pytest tests/integration/

# Performance tests
pytest tests/performance/
```

### Model Development
```bash
# Experiment with new models
python experiments/new_model.py

# Evaluate model performance
python evaluation/model_metrics.py

# Feature importance analysis
python analysis/feature_analysis.py
```

## Deployment

### Docker Deployment
```dockerfile
FROM python:3.11-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py", "monitor"]
```

### Production Configuration
```yaml
# docker-compose.yml
services:
  risk-engine:
    build: .
    environment:
      - REDIS_URL=redis://redis:6379
      - ACCOUNTS_URL=http://accounts:7400/api/v1
    depends_on:
      - redis
      - accounts-api
```

## Business Rules

### Transaction Rules
1. **Large Amount Rule**: Transactions >$10k = High Risk
2. **Round Number Rule**: Exact $1k multiples = Medium Risk  
3. **Off-Hours Rule**: Transactions 22:00-06:00 = High Risk
4. **Weekend Rule**: Weekend transactions = Medium Risk
5. **Velocity Rule**: High frequency = High Risk

### Account Rules
1. **New Account Rule**: <7 days old = High Risk
2. **High Balance Rule**: >$100k = High Risk
3. **Locked Account Rule**: Locked = Critical Risk
4. **Dormant Account Rule**: No activity >90 days = Medium Risk

### Payment Rules
1. **Wire Transfer Rule**: Wire transfers = High Risk
2. **Failed Payment Rule**: Failed status = Medium Risk
3. **Large Payment Rule**: >$25k = Critical Risk
4. **Cross-Border Rule**: International payments = High Risk

## Integration Examples

### Web Portal Integration
```javascript
// Check transaction risk before processing
const riskScore = await riskEngine.assessRisk(transactionId, 'transaction');
if (riskScore.risk_level === 'critical') {
    return 'Transaction blocked - manual review required';
}
```

### Batch Processing Integration
```python
# Bulk risk assessment for reconciliation
async def assess_batch_transactions(transaction_ids):
    assessments = []
    for tx_id in transaction_ids:
        assessment = await risk_engine.assess_entity_risk(tx_id, 'transaction')
        assessments.append(assessment)
    return assessments
```

This risk engine provides comprehensive fraud detection and risk assessment capabilities for the FinTech demo system, integrating seamlessly with all API services while providing real-time monitoring and detailed reporting.