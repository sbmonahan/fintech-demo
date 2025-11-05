# Statement Aggregator for FinTech Demo System

A comprehensive financial statement generation service that aggregates data from all FinTech API services to produce detailed statements, reports, and analytics in multiple formats (PDF, Excel, HTML).

## Features

### Core Capabilities
- **Multi-Format Generation**: PDF, Excel, and HTML statement formats
- **Comprehensive Data Aggregation**: Collects data from all FinTech services
- **Interactive Visualizations**: Charts and graphs for financial analysis
- **Automated Scheduling**: Monthly statements and weekly summaries
- **Batch Processing**: Bulk statement generation capabilities
- **Template System**: Customizable statement templates

### Statement Types
- **Account Statements**: Complete account activity and balances
- **Transaction Reports**: Detailed transaction history with analysis
- **Payment Summaries**: Payment processing reports
- **Card Reports**: Credit/debit card activity summaries  
- **Loan Statements**: Loan balances, payments, and amortization schedules
- **Regulatory Reports**: Compliance and audit-ready documentation

### Output Formats
- **PDF**: Professional statements with charts and branding
- **Excel**: Multi-worksheet workbooks with raw data
- **HTML**: Interactive web-based statements with dynamic charts

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
mkdir -p statements templates visualizations
```

## Usage

### Individual Statement Generation

```bash
# Generate PDF statement for specific customer and date range
python main.py generate CUSTOMER_ID --start-date 2024-01-01 --end-date 2024-01-31 --format pdf

# Generate all formats
python main.py generate CUSTOMER_ID --start-date 2024-01-01 --end-date 2024-01-31 --format all

# Custom output directory
python main.py generate CUSTOMER_ID --start-date 2024-01-01 --end-date 2024-01-31 --output-dir /path/to/output
```

### Monthly Statement Generation

```bash
# Generate monthly statements for all customers (previous month)
python main.py monthly

# Generate for specific customer and month
python main.py monthly --customer-id CUSTOMER_ID --month 12 --year 2023

# Generate for specific month (all customers)
python main.py monthly --month 11 --year 2023
```

### Batch Processing

```bash
# Run batch generation from configuration file
python main.py batch config/batch_statements.json
```

### Automated Scheduling

```bash
# Start automated statement scheduler
python main.py schedule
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

# Output Settings
OUTPUT_DIRECTORY=statements
DEFAULT_STATEMENT_FORMAT=pdf
INCLUDE_CHARTS=true
MAX_TRANSACTIONS_PER_STATEMENT=1000

# Scheduling
MONTHLY_STATEMENT_DAY=1    # Generate on 1st of each month
WEEKLY_SUMMARY_DAY=1       # Generate on Monday
```

### Batch Configuration File

```json
{
  "jobs": [
    {
      "customer_id": "cust_demo123",
      "start_date": "2024-01-01",
      "end_date": "2024-01-31",
      "formats": ["pdf", "excel"],
      "description": "January 2024 Monthly Statement"
    },
    {
      "customer_id": "cust_demo456", 
      "start_date": "2024-01-01",
      "end_date": "2024-01-31",
      "formats": ["html"],
      "description": "January 2024 Summary Report"
    }
  ]
}
```

## Statement Components

### Summary Section
- **Account Overview**: Total balances, account counts, account types
- **Transaction Summary**: Credit/debit totals, transaction counts, net change
- **Payment Activity**: Payment counts, amounts, success rates
- **Card Activity**: Card spending, transaction volumes
- **Loan Information**: Outstanding balances, payment history

### Detailed Sections
- **Account Details**: Individual account information with balances
- **Transaction History**: Chronological transaction listing
- **Payment Records**: Payment processing details and status
- **Card Transactions**: Card-specific spending analysis
- **Loan Schedules**: Payment schedules and amortization details

### Visual Analytics
- **Account Balance Distribution**: Pie chart of account balances
- **Transaction Timeline**: Line chart of daily transaction activity
- **Payment Status Distribution**: Bar chart of payment statuses
- **Monthly Spending Trends**: Historical spending analysis
- **Category Breakdowns**: Spending by transaction category

## Data Aggregation

### Multi-Service Integration
```python
# Collects data from all FinTech services
- Accounts Service: Account details, balances
- Transactions Service: Transaction history
- Payments Service: Payment records
- Cards Service: Card information, transactions
- Loans Service: Loan details, payment schedules
```

### Data Processing Pipeline
1. **Data Collection**: Async API calls to all services
2. **Data Validation**: Verify data integrity and completeness
3. **Data Transformation**: Normalize and enrich data
4. **Analysis Calculation**: Compute summaries and metrics
5. **Visualization Generation**: Create charts and graphs
6. **Document Assembly**: Combine data into final formats
7. **Output Generation**: Produce PDF, Excel, HTML files

## Visualization Features

### Chart Types
- **Pie Charts**: Account balance distribution
- **Line Charts**: Transaction timelines and trends
- **Bar Charts**: Payment status distribution
- **Area Charts**: Cumulative balance changes
- **Scatter Plots**: Transaction amount distributions

### Interactive Elements (HTML)
- **Hover Details**: Additional information on chart hover
- **Zoom Controls**: Chart zoom and pan capabilities
- **Data Filters**: Interactive data filtering
- **Export Options**: Chart export to PNG/SVG

## PDF Generation

### Professional Layout
- **Header Section**: Statement title, customer info, period
- **Summary Tables**: Key metrics and totals
- **Detailed Tables**: Transaction and account listings
- **Charts Integration**: Embedded visualizations
- **Page Management**: Proper page breaks and numbering

### Styling Features
- **Corporate Branding**: Customizable colors and logos
- **Table Formatting**: Professional table styles
- **Typography**: Consistent font usage
- **Layout Control**: Responsive table sizing

## Excel Generation

### Multi-Worksheet Structure
- **Summary Sheet**: Key metrics and overview
- **Accounts Sheet**: Account details and balances
- **Transactions Sheet**: Complete transaction history
- **Payments Sheet**: Payment records
- **Cards Sheet**: Card information and transactions
- **Loans Sheet**: Loan details and payment history

### Data Features
- **Formatted Numbers**: Currency and date formatting
- **Conditional Formatting**: Highlighting important data
- **Charts**: Embedded Excel charts
- **Data Validation**: Consistent data types

## HTML Generation

### Interactive Features
- **Responsive Design**: Mobile-friendly layouts
- **Dynamic Charts**: Interactive Plotly visualizations
- **CSS Styling**: Professional appearance
- **Print Optimization**: Print-ready CSS

### Web Technologies
- **HTML5**: Modern HTML structure
- **CSS3**: Advanced styling and layouts
- **JavaScript**: Interactive chart functionality
- **Bootstrap**: Responsive grid system

## Automation & Scheduling

### Scheduled Operations
```python
# Monthly statement generation (1st of each month)
schedule.every().month.do(generate_monthly_statements)

# Weekly summary reports (every Monday)
schedule.every().week.do(generate_weekly_summaries)

# Custom scheduling intervals
schedule.every(15).minutes.do(cleanup_temp_files)
```

### Notification System
- **Generation Alerts**: Success/failure notifications
- **Error Handling**: Comprehensive error reporting
- **Status Monitoring**: Job status tracking
- **Retry Logic**: Automatic retry for failed operations

## Performance Optimization

### Async Processing
- **Concurrent API Calls**: Parallel data collection
- **Connection Pooling**: Efficient HTTP connections
- **Batch Processing**: Optimized bulk operations
- **Memory Management**: Efficient data handling

### Caching Strategies
- **Chart Caching**: Reuse generated visualizations
- **Data Caching**: Cache frequently accessed data
- **Template Caching**: Compile templates once
- **File System Optimization**: Efficient file I/O

## Error Handling

### Robust Error Management
- **API Timeout Handling**: Graceful timeout recovery
- **Data Validation**: Input data verification
- **File System Errors**: Storage error handling
- **Memory Limits**: Memory usage monitoring

### Logging & Monitoring
- **Structured Logging**: Detailed operation logs
- **Error Tracking**: Comprehensive error reporting
- **Performance Metrics**: Generation time tracking
- **Resource Usage**: Memory and CPU monitoring

## Development

### Testing
```bash
# Run unit tests
pytest tests/

# Integration tests
pytest tests/integration/

# Performance tests
pytest tests/performance/

# Generate test coverage
pytest --cov=main tests/
```

### Code Quality
```bash
# Lint code
flake8 main.py

# Type checking
mypy main.py

# Format code
black main.py

# Import sorting
isort main.py
```

## Deployment

### Docker Deployment
```dockerfile
FROM python:3.11-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py", "schedule"]
```

### Production Configuration
```yaml
# docker-compose.yml
services:
  statement-aggregator:
    build: .
    environment:
      - ACCOUNTS_URL=http://accounts:7400/api/v1
      - OUTPUT_DIRECTORY=/app/statements
    volumes:
      - ./statements:/app/statements
      - ./templates:/app/templates
    depends_on:
      - accounts-api
      - transactions-api
```

## Security

### Data Protection
- **Secure API Communication**: HTTPS/TLS encryption
- **Authentication**: Token-based API authentication
- **Input Validation**: Comprehensive data validation
- **File Permissions**: Secure file system access

### Privacy Compliance
- **Data Minimization**: Only collect required data
- **Retention Policies**: Configurable data retention
- **Access Controls**: Role-based access patterns
- **Audit Trails**: Complete operation logging

## Integration Examples

### Web Portal Integration
```javascript
// Generate statement from web interface
const response = await fetch('/api/statements/generate', {
    method: 'POST',
    headers: { 'Authorization': 'Bearer token' },
    body: JSON.stringify({
        customer_id: 'cust_123',
        start_date: '2024-01-01',
        end_date: '2024-01-31',
        format: 'pdf'
    })
});
```

### API Integration
```python
# Programmatic statement generation
from statement_aggregator import StatementGenerator

generator = StatementGenerator()
statement_data = await generator.collect_statement_data(
    customer_id='cust_123',
    period=StatementPeriod(start_date=date(2024,1,1), end_date=date(2024,1,31))
)
pdf_path = await generator.generate_pdf_statement(statement_data)
```

## Troubleshooting

### Common Issues
- **API Timeouts**: Increase timeout values in configuration
- **Memory Errors**: Reduce batch sizes or increase system memory
- **Chart Generation Fails**: Check matplotlib/plotly dependencies
- **PDF Generation Errors**: Verify ReportLab installation

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python main.py generate CUSTOMER_ID --start-date 2024-01-01 --end-date 2024-01-31
```

This statement aggregator provides comprehensive financial reporting capabilities for the FinTech demo system, producing professional-quality statements in multiple formats while integrating seamlessly with all API services.