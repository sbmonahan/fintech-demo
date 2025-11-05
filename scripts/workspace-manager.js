#!/usr/bin/env node
// scripts/workspace-manager.js
// Monorepo workspace management utility

import { execSync } from 'child_process';
import { readFileSync, readdirSync, statSync, existsSync } from 'fs';
import { join } from 'path';

const WORKSPACE_DIRS = ['apis', 'consumers'];

function log(color, message) {
  const colors = {
    green: '\x1b[32m',
    red: '\x1b[31m',
    yellow: '\x1b[33m',
    blue: '\x1b[34m',
    cyan: '\x1b[36m',
    reset: '\x1b[0m'
  };
  console.log(`${colors[color]}${message}${colors.reset}`);
}

function getWorkspaces() {
  const workspaces = [];
  
  for (const dir of WORKSPACE_DIRS) {
    try {
      const items = readdirSync(dir);
      for (const item of items) {
        const itemPath = join(dir, item);
        if (statSync(itemPath).isDirectory()) {
          const packageJsonPath = join(itemPath, 'package.json');
          const requirementsPath = join(itemPath, 'requirements.txt');
          
          let workspaceInfo = {
            name: item,
            path: itemPath,
            type: dir.slice(0, -1), // 'apis' -> 'api', 'consumers' -> 'consumer'
            hasNodeJs: existsSync(packageJsonPath),
            hasPython: existsSync(requirementsPath)
          };
          
          // Try to read package.json if it exists
          if (workspaceInfo.hasNodeJs) {
            try {
              const packageJson = JSON.parse(readFileSync(packageJsonPath, 'utf8'));
              workspaceInfo.name = packageJson.name || item;
              workspaceInfo.packageJson = packageJson;
            } catch (err) {
              log('yellow', `⚠️  ${itemPath} has invalid package.json`);
              workspaceInfo.hasNodeJs = false;
            }
          }
          
          // Only add workspaces that have at least one dependency file
          if (workspaceInfo.hasNodeJs || workspaceInfo.hasPython) {
            workspaces.push(workspaceInfo);
          }
        }
      }
    } catch (err) {
      // Directory doesn't exist
      log('yellow', `⚠️  Directory ${dir} not found`);
    }
  }
  
  return workspaces;
}

function listWorkspaces() {
  log('cyan', '📦 Fintech Demo Workspaces\n');
  
  const workspaces = getWorkspaces();
  
  // Group by type
  const apiWorkspaces = workspaces.filter(w => w.type === 'api');
  const consumerWorkspaces = workspaces.filter(w => w.type === 'consumer');
  
  if (apiWorkspaces.length > 0) {
    log('blue', '🔌 API Services:');
    apiWorkspaces.forEach(workspace => {
      const techStack = [];
      if (workspace.hasNodeJs) techStack.push('Node.js');
      if (workspace.hasPython) techStack.push('Python');
      
      log('green', `  ✅ ${workspace.name} (${workspace.path})`);
      console.log(`     Tech: ${techStack.join(', ')}`);
      if (workspace.packageJson?.description) {
        console.log(`     ${workspace.packageJson.description}`);
      }
    });
    console.log();
  }
  
  if (consumerWorkspaces.length > 0) {
    log('blue', '📱 Consumer Applications:');
    consumerWorkspaces.forEach(workspace => {
      const techStack = [];
      if (workspace.hasNodeJs) techStack.push('Node.js');
      if (workspace.hasPython) techStack.push('Python');
      
      log('green', `  ✅ ${workspace.name} (${workspace.path})`);
      console.log(`     Tech: ${techStack.join(', ')}`);
      if (workspace.packageJson?.description) {
        console.log(`     ${workspace.packageJson.description}`);
      }
    });
    console.log();
  }
  
  log('cyan', `📊 Total: ${workspaces.length} workspaces`);
}

function runWorkspaceCommand(command, workspace = null) {
  try {
    let npmCommand;
    
    if (workspace) {
      npmCommand = `npm ${command} --workspace=${workspace}`;
      log('blue', `Running: ${npmCommand}`);
    } else {
      npmCommand = `npm run ${command} --workspaces --if-present`;
      log('blue', `Running: ${npmCommand} (all workspaces)`);
    }
    
    execSync(npmCommand, { stdio: 'inherit', cwd: process.cwd() });
    log('green', '✅ Command completed successfully');
  } catch (error) {
    log('red', `❌ Command failed: ${error.message}`);
    process.exit(1);
  }
}

function installDeps(workspace = null) {
  try {
    let command;
    
    if (workspace) {
      command = `npm install --workspace=${workspace}`;
      log('blue', `Installing dependencies for: ${workspace}`);
    } else {
      command = 'npm install';
      log('blue', 'Installing dependencies for all workspaces...');
    }
    
    execSync(command, { stdio: 'inherit', cwd: process.cwd() });
    log('green', '✅ Dependencies installed successfully');
  } catch (error) {
    log('red', `❌ Installation failed: ${error.message}`);
    process.exit(1);
  }
}

function installPythonDeps(workspace = null) {
  try {
    if (workspace) {
      // Install for specific workspace
      const workspaces = getWorkspaces();
      const targetWorkspace = workspaces.find(w => w.path === workspace || w.name === workspace);
      
      if (!targetWorkspace) {
        log('red', `❌ Workspace not found: ${workspace}`);
        process.exit(1);
      }
      
      if (!targetWorkspace.hasPython) {
        log('yellow', `⚠️  ${workspace} doesn't have Python dependencies`);
        return;
      }
      
      log('blue', `Installing Python dependencies for: ${targetWorkspace.name}`);
      execSync(`python -m pip install -r ${join(targetWorkspace.path, 'requirements.txt')}`, { 
        stdio: 'inherit', 
        cwd: process.cwd() 
      });
    } else {
      // Install root Python dependencies
      log('blue', 'Installing Python dependencies from root requirements...');
      
      if (existsSync('requirements-apis.txt')) {
        log('blue', 'Installing API dependencies...');
        execSync('python -m pip install -r requirements-apis.txt', { stdio: 'inherit' });
      }
      
      if (existsSync('requirements-consumers.txt')) {
        log('blue', 'Installing consumer dependencies...');
        execSync('python -m pip install -r requirements-consumers.txt', { stdio: 'inherit' });
      }
      
      if (existsSync('requirements-dev.txt')) {
        log('blue', 'Installing development dependencies...');
        execSync('python -m pip install -r requirements-dev.txt', { stdio: 'inherit' });
      }
    }
    
    log('green', '✅ Python dependencies installed successfully');
  } catch (error) {
    log('red', `❌ Python installation failed: ${error.message}`);
    process.exit(1);
  }
}

function showHelp() {
  log('cyan', '🛠️  FinTech Demo Workspace Manager\n');
  
  console.log('Usage: node scripts/workspace-manager.js <command> [workspace]\n');
  
  console.log('Node.js Commands:');
  console.log('  list                    List all workspaces with tech stack info');
  console.log('  install [workspace]     Install Node.js dependencies');
  console.log('  test [workspace]        Run tests');
  console.log('  build [workspace]       Build projects');
  console.log('  start [workspace]       Start projects');
  console.log('  lint [workspace]        Lint code');
  console.log('  clean                   Clean node_modules and reinstall\n');
  
  console.log('Python Commands:');
  console.log('  py-install [workspace]  Install Python dependencies');
  console.log('  py-setup                Setup Python virtual environment');
  console.log('  py-clean                Clean Python cache and virtual environment');
  console.log('  help                    Show this help\n');
  
  console.log('Examples:');
  console.log('  node scripts/workspace-manager.js list');
  console.log('  node scripts/workspace-manager.js install');
  console.log('  node scripts/workspace-manager.js py-install apis/accounts-api');
  console.log('  node scripts/workspace-manager.js test consumers/web-portal-consumer');
}

function cleanAndReinstall() {
  log('yellow', '🧹 Cleaning node_modules and reinstalling...');
  
  try {
    // Remove root node_modules
    log('blue', 'Removing root node_modules...');
    execSync('rimraf node_modules package-lock.json', { stdio: 'inherit' });
    
    // Remove workspace node_modules
    const workspaces = getWorkspaces();
    for (const workspace of workspaces) {
      log('blue', `Cleaning ${workspace.path}...`);
      execSync(`cd ${workspace.path} && rimraf node_modules package-lock.json`, { 
        stdio: 'inherit',
        shell: true 
      });
    }
    
    // Reinstall everything
    log('blue', 'Reinstalling all dependencies...');
    installDeps();
    
    log('green', '✅ Clean and reinstall completed!');
  } catch (error) {
    log('red', `❌ Clean failed: ${error.message}`);
    process.exit(1);
  }
}

function setupPython() {
  try {
    log('blue', '🐍 Setting up Python virtual environment...');
    execSync('powershell -ExecutionPolicy Bypass -File scripts/setup-python.ps1 setup', { 
      stdio: 'inherit', 
      cwd: process.cwd() 
    });
    log('green', '✅ Python environment setup completed');
  } catch (error) {
    log('red', `❌ Python setup failed: ${error.message}`);
    process.exit(1);
  }
}

function cleanPython() {
  try {
    log('blue', '🧹 Cleaning Python environment...');
    execSync('powershell -ExecutionPolicy Bypass -File scripts/setup-python.ps1 clean', { 
      stdio: 'inherit', 
      cwd: process.cwd() 
    });
    log('green', '✅ Python cleanup completed');
  } catch (error) {
    log('red', `❌ Python cleanup failed: ${error.message}`);
    process.exit(1);
  }
}

// Main CLI logic
const [,, command, workspace] = process.argv;

switch (command) {
  case 'list':
    listWorkspaces();
    break;
  
  case 'install':
    installDeps(workspace);
    break;
  
  case 'test':
    runWorkspaceCommand('test', workspace);
    break;
  
  case 'build':
    runWorkspaceCommand('build', workspace);
    break;
  
  case 'start':
    runWorkspaceCommand('start', workspace);
    break;
  
  case 'lint':
    runWorkspaceCommand('lint', workspace);
    break;
  
  case 'clean':
    cleanAndReinstall();
    break;
  
  case 'py-install':
    installPythonDeps(workspace);
    break;
  
  case 'py-setup':
    setupPython();
    break;
  
  case 'py-clean':
    cleanPython();
    break;
  
  case 'help':
  case '--help':
  case '-h':
    showHelp();
    break;
  
  default:
    if (!command) {
      showHelp();
    } else {
      log('red', `❌ Unknown command: ${command}`);
      console.log();
      showHelp();
      process.exit(1);
    }
}