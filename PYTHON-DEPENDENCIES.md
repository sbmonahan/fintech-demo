# Python Dependencies Management

This document explains the consolidated Python dependency structure for the FinTech Demo monorepo.

## 📁 Structure

```
fintech-demo/
├── requirements.txt              # Shared dependencies across all Python services
├── requirements-dev.txt          # Development tools (testing, linting, etc.)
├── requirements-apis.txt         # API-specific dependencies (FastAPI, uvicorn, etc.)
├── requirements-consumers.txt    # Consumer-specific dependencies (data processing, etc.)
├── requirements-frozen.txt       # Generated file with exact versions (after pip freeze)
├── venv/                        # Virtual environment (created by setup script)
├── scripts/
│   └── setup-python.ps1        # Python environment management script
└── apis/consumers/
    └── service-name/
        └── requirements.txt     # References root requirements files
```

## 🚀 Quick Start

### 1. Initial Setup
```powershell
# Create virtual environment and install base dependencies
.\scripts\setup-python.ps1 setup
.\scripts\setup-python.ps1 install

# Activate virtual environment
.\venv\Scripts\Activate.ps1
```

### 2. Development Setup
```powershell
# Install development tools
.\scripts\setup-python.ps1 install-dev

# For API development
.\scripts\setup-python.ps1 install-apis

# For consumer development
.\scripts\setup-python.ps1 install-consumers
```

### 3. Using the Workspace Manager
```bash
# List all workspaces (shows Python/Node.js tech stack)
node scripts/workspace-manager.js list

# Install Python dependencies for specific service
node scripts/workspace-manager.js py-install apis/accounts-api

# Setup Python environment
node scripts/workspace-manager.js py-setup
```

## 📦 Dependency Files Explained

### `requirements.txt` (Shared Base)
Contains dependencies used across all Python services:
- `python-dotenv` - Environment configuration
- `pydantic` - Data validation
- `pandas`, `numpy` - Data processing
- `pytest` - Testing framework
- `pact-python` - Contract testing

### `requirements-apis.txt`
API-specific dependencies that include the base requirements:
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `PyJWT` - Authentication tokens
- `stripe` - Payment processing

### `requirements-consumers.txt`
Consumer application dependencies:
- `scikit-learn` - Machine learning
- `matplotlib`, `seaborn` - Data visualization
- `redis`, `prometheus-client` - Infrastructure
- `reportlab` - PDF generation

### `requirements-dev.txt`
Development and testing tools:
- `black`, `flake8` - Code formatting and linting
- `pytest-cov` - Test coverage
- `mypy` - Type checking
- `bandit` - Security analysis

## 🛠️ Management Commands

### PowerShell Script (`scripts/setup-python.ps1`)
```powershell
.\scripts\setup-python.ps1 setup           # Create virtual environment
.\scripts\setup-python.ps1 install         # Install base dependencies
.\scripts\setup-python.ps1 install-dev     # Install dev dependencies
.\scripts\setup-python.ps1 install-apis    # Install API dependencies
.\scripts\setup-python.ps1 install-consumers # Install consumer dependencies
.\scripts\setup-python.ps1 clean -Force    # Clean everything
.\scripts\setup-python.ps1 freeze          # Generate requirements-frozen.txt
```

### Node.js Workspace Manager
```bash
node scripts/workspace-manager.js py-setup    # Setup Python environment
node scripts/workspace-manager.js py-install  # Install Python deps
node scripts/workspace-manager.js py-clean    # Clean Python environment
```

## 🔄 Workflow

### Adding New Dependencies

1. **Shared dependency** (used by multiple services):
   ```bash
   # Add to requirements.txt
   echo "new-package==1.0.0" >> requirements.txt
   ```

2. **API-specific dependency**:
   ```bash
   # Add to requirements-apis.txt
   echo "api-specific-package==2.0.0" >> requirements-apis.txt
   ```

3. **Consumer-specific dependency**:
   ```bash
   # Add to requirements-consumers.txt
   echo "consumer-package==3.0.0" >> requirements-consumers.txt
   ```

4. **Reinstall dependencies**:
   ```bash
   .\scripts\setup-python.ps1 install-apis
   # or
   node scripts/workspace-manager.js py-install
   ```

### Service-Specific Requirements

Each service's `requirements.txt` now references the root files:

```txt
# API dependencies - use consolidated requirements
-r ../../requirements-apis.txt
```

This ensures:
- ✅ Consistent versions across services
- ✅ Single source of truth for dependencies
- ✅ Easy maintenance and updates
- ✅ Reduced duplication

## 🐍 Virtual Environment Usage

After setup, always activate the virtual environment:

```powershell
# Activate
.\venv\Scripts\Activate.ps1

# Your prompt should show (venv)
(venv) PS C:\Users\john.monahan\gits\fintech-demo>

# Install packages as needed
pip install package-name

# Deactivate when done
deactivate
```

## 🧹 Maintenance

### Update Dependencies
```powershell
# Generate frozen requirements with exact versions
.\scripts\setup-python.ps1 freeze

# Review requirements-frozen.txt for version conflicts
# Update main requirements files as needed
```

### Clean Installation
```powershell
# Remove everything and start fresh
.\scripts\setup-python.ps1 clean -Force
.\scripts\setup-python.ps1 setup
.\scripts\setup-python.ps1 install-dev
```

## 🚨 Migration Notes

The old individual `requirements.txt` files have been updated to reference the consolidated structure. No changes needed to existing code - the dependency resolution works the same way.

### Before (7 separate files):
- `apis/accounts-api/requirements.txt`
- `apis/loans-api/requirements.txt`
- `apis/payments-api/requirements.txt`
- `apis/transactions-api/requirements.txt`
- `consumers/reconciliation-batch/requirements.txt`
- `consumers/risk-engine/requirements.txt`
- `consumers/statement-aggregator/requirements.txt`

### After (Consolidated):
- Root-level consolidated requirements
- Service files reference root dependencies
- Single virtual environment for all services
- Unified management scripts