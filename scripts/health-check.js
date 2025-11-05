#!/usr/bin/env node
// scripts/health-check.js
// Comprehensive health check for all FinTech Demo services

import { spawn } from 'child_process';
import { promisify } from 'util';

const execAsync = promisify(spawn);

// Service configuration
const SERVICES = [
  { name: 'accounts-api', port: 7400 },
  { name: 'transactions-api', port: 7401 },
  { name: 'payments-api', port: 7402 },
  { name: 'cards-api', port: 7403 },
  { name: 'loans-api', port: 7404 }
];

const BASE_URL = process.env.BASE_URL || 'http://localhost';
const TIMEOUT = parseInt(process.env.HEALTH_CHECK_TIMEOUT || '5000');

// Colors for console output
const colors = {
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  cyan: '\x1b[36m',
  reset: '\x1b[0m'
};

function log(color, message) {
  console.log(`${colors[color]}${message}${colors.reset}`);
}

async function checkHealth(service) {
  const url = `${BASE_URL}:${service.port}/health`;
  
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), TIMEOUT);
    
    const response = await fetch(url, {
      signal: controller.signal,
      headers: { 'User-Agent': 'FinTech-Demo-Health-Check' }
    });
    
    clearTimeout(timeoutId);
    
    if (response.ok) {
      const data = await response.json();
      return {
        service: service.name,
        status: 'healthy',
        responseTime: response.headers.get('x-response-time') || 'N/A',
        details: data
      };
    } else {
      return {
        service: service.name,
        status: 'unhealthy',
        error: `HTTP ${response.status}: ${response.statusText}`
      };
    }
  } catch (error) {
    return {
      service: service.name,
      status: 'error',
      error: error.message
    };
  }
}

async function checkDockerServices() {
  try {
    const result = await execAsync('docker', ['compose', 'ps', '--format', 'json'], { 
      encoding: 'utf8',
      shell: true 
    });
    
    const containers = result.stdout
      .split('\n')
      .filter(line => line.trim())
      .map(line => JSON.parse(line));
    
    return containers.map(container => ({
      name: container.Service,
      state: container.State,
      status: container.Status,
      ports: container.Publishers?.map(p => `${p.PublishedPort}:${p.TargetPort}`) || []
    }));
  } catch (error) {
    log('yellow', `⚠️  Could not get Docker container status: ${error.message}`);
    return [];
  }
}

async function main() {
  log('cyan', '🏥 FinTech Demo - Health Check');
  log('cyan', '================================\n');
  
  // Check Docker containers
  log('blue', '📦 Docker Container Status:');
  const containers = await checkDockerServices();
  if (containers.length > 0) {
    containers.forEach(container => {
      const statusColor = container.state === 'running' ? 'green' : 'red';
      log(statusColor, `  ${container.state === 'running' ? '✅' : '❌'} ${container.name}: ${container.state}`);
      if (container.ports.length > 0) {
        console.log(`     Ports: ${container.ports.join(', ')}`);
      }
    });
  } else {
    log('yellow', '  No containers found or Docker not accessible');
  }
  
  console.log();
  
  // Check API health endpoints
  log('blue', '🔍 API Health Check:');
  const healthChecks = await Promise.all(
    SERVICES.map(service => checkHealth(service))
  );
  
  let healthyCount = 0;
  healthChecks.forEach(result => {
    if (result.status === 'healthy') {
      healthyCount++;
      log('green', `  ✅ ${result.service}: ${result.status}`);
      if (result.details?.uptime) {
        console.log(`     Uptime: ${result.details.uptime}s`);
      }
    } else {
      log('red', `  ❌ ${result.service}: ${result.status}`);
      if (result.error) {
        console.log(`     Error: ${result.error}`);
      }
    }
  });
  
  // Summary
  console.log();
  log('cyan', '📊 Summary:');
  const totalServices = SERVICES.length;
  const healthPercentage = Math.round((healthyCount / totalServices) * 100);
  
  if (healthyCount === totalServices) {
    log('green', `  🎉 All ${totalServices} services are healthy!`);
  } else {
    log('yellow', `  ⚠️  ${healthyCount}/${totalServices} services healthy (${healthPercentage}%)`);
  }
  
  console.log();
  
  // Exit with appropriate code
  process.exit(healthyCount === totalServices ? 0 : 1);
}

// Handle errors gracefully
process.on('unhandledRejection', (error) => {
  log('red', `❌ Unhandled error: ${error.message}`);
  process.exit(1);
});

// Run the health check
main().catch(error => {
  log('red', `❌ Health check failed: ${error.message}`);
  process.exit(1);
});