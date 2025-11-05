FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN groupadd -r loans-api && useradd -r -g loans-api loans-api

# Change ownership of the app directory
RUN chown -R loans-api:loans-api /app
USER loans-api

# Expose port
EXPOSE 7404

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:7404/health', timeout=2)"

# Start the application
CMD ["python", "main.py"]