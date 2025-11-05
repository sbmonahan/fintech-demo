#!/usr/bin/env node

/**
 * Operations CLI for FinTech Demo System
 * Command-line interface for managing accounts, transactions, payments, cards, and loans
 */

const { Command } = require('commander');
const chalk = require('chalk');
const Table = require('cli-table3');
const inquirer = require('inquirer');
const ora = require('ora');
const axios = require('axios');
const fs = require('fs').promises;
const path = require('path');
require('dotenv').config();

// Configuration
const API_URLS = {
  accounts: process.env.ACCOUNTS_URL || 'http://localhost:7400/api/v1',
  transactions: process.env.TRANSACTIONS_URL || 'http://localhost:7401/api/v1',
  payments: process.env.PAYMENTS_URL || 'http://localhost:7402/api/v1',
  cards: process.env.CARDS_URL || 'http://localhost:7403/api/v1',
  loans: process.env.LOANS_URL || 'http://localhost:7404/api/v1'
};

const DEMO_TOKEN = process.env.DEMO_TOKEN || 'Bearer demo-token';

// Configure axios defaults
axios.defaults.headers.common['Authorization'] = DEMO_TOKEN;
axios.defaults.timeout = 15000;

// Utility functions
const formatCurrency = (amount) => `$${parseFloat(amount).toLocaleString()}`;
const formatDate = (dateString) => new Date(dateString).toLocaleDateString();
const formatDateTime = (dateString) => new Date(dateString).toLocaleString();

const createSpinner = (text) => ora({
  text,
  spinner: 'dots',
  color: 'cyan'
});

const logSuccess = (message) => console.log(chalk.green('✓'), message);
const logError = (message) => console.log(chalk.red('✗'), message);
const logWarning = (message) => console.log(chalk.yellow('⚠'), message);
const logInfo = (message) => console.log(chalk.blue('ℹ'), message);

// API Client
class FinTechAPIClient {
  constructor() {
    this.baseTimeout = 10000;
  }

  async makeRequest(method, url, data = null) {
    try {
      const config = {
        method,
        url,
        timeout: this.baseTimeout,
        headers: { Authorization: DEMO_TOKEN }
      };
      
      if (data) {
        config.data = data;
      }

      const response = await axios(config);
      return response.data;
    } catch (error) {
      if (error.response) {
        throw new Error(`API Error (${error.response.status}): ${error.response.data?.detail || error.message}`);
      } else if (error.request) {
        throw new Error('Network Error: Unable to connect to API');
      } else {
        throw new Error(`Request Error: ${error.message}`);
      }
    }
  }

  // Health checks
  async checkHealth() {
    const services = Object.keys(API_URLS);
    const healthResults = {};

    for (const service of services) {
      try {
        const healthUrl = API_URLS[service].replace('/api/v1', '/health');
        const result = await this.makeRequest('GET', healthUrl);
        healthResults[service] = { status: 'healthy', data: result };
      } catch (error) {
        healthResults[service] = { status: 'unhealthy', error: error.message };
      }
    }

    return healthResults;
  }

  // Accounts
  async getAccounts(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.makeRequest('GET', `${API_URLS.accounts}/accounts?${query}`);
  }

  async getAccount(accountId) {
    return this.makeRequest('GET', `${API_URLS.accounts}/accounts/${accountId}`);
  }

  async createAccount(data) {
    return this.makeRequest('POST', `${API_URLS.accounts}/accounts`, data);
  }

  async getAccountBalance(accountId) {
    return this.makeRequest('GET', `${API_URLS.accounts}/accounts/${accountId}/balance`);
  }

  async lockAccount(accountId, reason) {
    return this.makeRequest('POST', `${API_URLS.accounts}/accounts/${accountId}/lock`, { reason });
  }

  async unlockAccount(accountId) {
    return this.makeRequest('POST', `${API_URLS.accounts}/accounts/${accountId}/unlock`);
  }

  // Transactions
  async getTransactions(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.makeRequest('GET', `${API_URLS.transactions}/transactions?${query}`);
  }

  async createTransaction(data) {
    return this.makeRequest('POST', `${API_URLS.transactions}/transactions`, data);
  }

  async getAccountTransactions(accountId, params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.makeRequest('GET', `${API_URLS.transactions}/accounts/${accountId}/transactions?${query}`);
  }

  // Payments
  async getPayments(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.makeRequest('GET', `${API_URLS.payments}/payments?${query}`);
  }

  async createPayment(data) {
    return this.makeRequest('POST', `${API_URLS.payments}/payments`, data);
  }

  async cancelPayment(paymentId, reason) {
    return this.makeRequest('POST', `${API_URLS.payments}/payments/${paymentId}/cancel`, { reason });
  }

  // Cards
  async getCards(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.makeRequest('GET', `${API_URLS.cards}/cards?${query}`);
  }

  async issueCard(data) {
    return this.makeRequest('POST', `${API_URLS.cards}/cards`, data);
  }

  async lockCard(cardId, reason) {
    return this.makeRequest('POST', `${API_URLS.cards}/cards/${cardId}/lock`, { reason });
  }

  // Loans
  async getLoans(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.makeRequest('GET', `${API_URLS.loans}/loans?${query}`);
  }

  async submitLoanApplication(data) {
    return this.makeRequest('POST', `${API_URLS.loans}/loans/applications`, data);
  }

  async approveLoan(loanId, data) {
    return this.makeRequest('POST', `${API_URLS.loans}/loans/${loanId}/approve`, data);
  }
}

const client = new FinTechAPIClient();

// Commands
const program = new Command();

program
  .name('fintech-ops')
  .description('Operations CLI for FinTech Demo System')
  .version('1.0.0');

// Health command
program
  .command('health')
  .description('Check health of all services')
  .action(async () => {
    const spinner = createSpinner('Checking service health...');
    spinner.start();

    try {
      const healthResults = await client.checkHealth();
      spinner.stop();

      const table = new Table({
        head: [chalk.cyan('Service'), chalk.cyan('Status'), chalk.cyan('Uptime'), chalk.cyan('Details')],
        colWidths: [15, 12, 12, 40]
      });

      Object.entries(healthResults).forEach(([service, result]) => {
        const status = result.status === 'healthy' 
          ? chalk.green('HEALTHY') 
          : chalk.red('UNHEALTHY');
        
        const uptime = result.data?.uptime 
          ? `${result.data.uptime}s` 
          : 'N/A';
        
        const details = result.status === 'healthy'
          ? `Version: ${result.data?.version || 'Unknown'}`
          : result.error.substring(0, 35) + '...';

        table.push([service.toUpperCase(), status, uptime, details]);
      });

      console.log('\n' + table.toString());

      const healthyServices = Object.values(healthResults).filter(r => r.status === 'healthy').length;
      const totalServices = Object.keys(healthResults).length;
      
      if (healthyServices === totalServices) {
        logSuccess(`All ${totalServices} services are healthy`);
      } else {
        logWarning(`${healthyServices}/${totalServices} services are healthy`);
      }
    } catch (error) {
      spinner.stop();
      logError(`Health check failed: ${error.message}`);
    }
  });

// Accounts commands
const accountsCmd = program.command('accounts').description('Account management commands');

accountsCmd
  .command('list')
  .description('List all accounts')
  .option('-l, --limit <number>', 'Limit number of results', '20')
  .option('-c, --customer <id>', 'Filter by customer ID')
  .action(async (options) => {
    const spinner = createSpinner('Fetching accounts...');
    spinner.start();

    try {
      const params = { limit: options.limit };
      if (options.customer) params.customer_id = options.customer;

      const result = await client.getAccounts(params);
      spinner.stop();

      if (!result.accounts || result.accounts.length === 0) {
        logWarning('No accounts found');
        return;
      }

      const table = new Table({
        head: [chalk.cyan('Account ID'), chalk.cyan('Number'), chalk.cyan('Type'), chalk.cyan('Balance'), chalk.cyan('Status')],
        colWidths: [20, 20, 15, 15, 10]
      });

      result.accounts.forEach(account => {
        const status = account.is_locked ? chalk.red('LOCKED') : chalk.green('ACTIVE');
        table.push([
          account.account_id,
          account.account_number,
          account.account_type,
          formatCurrency(account.balance || 0),
          status
        ]);
      });

      console.log('\n' + table.toString());
      logSuccess(`Found ${result.accounts.length} accounts`);
    } catch (error) {
      spinner.stop();
      logError(`Failed to list accounts: ${error.message}`);
    }
  });

accountsCmd
  .command('create')
  .description('Create a new account interactively')
  .action(async () => {
    try {
      const answers = await inquirer.prompt([
        {
          type: 'input',
          name: 'customer_id',
          message: 'Customer ID:',
          default: 'cust_demo123'
        },
        {
          type: 'list',
          name: 'account_type',
          message: 'Account Type:',
          choices: ['checking', 'savings', 'business', 'investment']
        },
        {
          type: 'input',
          name: 'initial_balance',
          message: 'Initial Balance:',
          default: '0',
          validate: (input) => !isNaN(parseFloat(input))
        },
        {
          type: 'list',
          name: 'currency',
          message: 'Currency:',
          choices: ['USD', 'EUR', 'GBP'],
          default: 'USD'
        }
      ]);

      const spinner = createSpinner('Creating account...');
      spinner.start();

      answers.initial_balance = parseFloat(answers.initial_balance);
      
      const account = await client.createAccount(answers);
      spinner.stop();

      logSuccess(`Account created successfully!`);
      console.log(chalk.cyan('Account ID:'), account.account_id);
      console.log(chalk.cyan('Account Number:'), account.account_number);
      console.log(chalk.cyan('Balance:'), formatCurrency(account.balance));
    } catch (error) {
      logError(`Failed to create account: ${error.message}`);
    }
  });

accountsCmd
  .command('balance <accountId>')
  .description('Get account balance details')
  .action(async (accountId) => {
    const spinner = createSpinner('Fetching balance...');
    spinner.start();

    try {
      const balance = await client.getAccountBalance(accountId);
      spinner.stop();

      console.log('\n' + chalk.bold('Account Balance Details'));
      console.log('─'.repeat(40));
      console.log(chalk.cyan('Current Balance:'), formatCurrency(balance.current_balance));
      console.log(chalk.cyan('Available Balance:'), formatCurrency(balance.available_balance));
      console.log(chalk.cyan('Pending Credits:'), formatCurrency(balance.pending_credits));
      console.log(chalk.cyan('Pending Debits:'), formatCurrency(balance.pending_debits));
      console.log(chalk.cyan('Last Updated:'), formatDateTime(balance.last_updated));
    } catch (error) {
      spinner.stop();
      logError(`Failed to fetch balance: ${error.message}`);
    }
  });

// Transactions commands
const transactionsCmd = program.command('transactions').description('Transaction management commands');

transactionsCmd
  .command('list')
  .description('List transactions')
  .option('-a, --account <id>', 'Filter by account ID')
  .option('-l, --limit <number>', 'Limit number of results', '10')
  .option('-t, --type <type>', 'Filter by transaction type (credit/debit)')
  .action(async (options) => {
    const spinner = createSpinner('Fetching transactions...');
    spinner.start();

    try {
      const params = { limit: options.limit };
      if (options.account) params.account_id = options.account;
      if (options.type) params.transaction_type = options.type;

      const result = await client.getTransactions(params);
      spinner.stop();

      if (!result.transactions || result.transactions.length === 0) {
        logWarning('No transactions found');
        return;
      }

      const table = new Table({
        head: [chalk.cyan('Transaction ID'), chalk.cyan('Account'), chalk.cyan('Type'), chalk.cyan('Amount'), chalk.cyan('Date')],
        colWidths: [25, 20, 8, 12, 12]
      });

      result.transactions.forEach(tx => {
        const type = tx.transaction_type === 'credit' ? chalk.green('CR') : chalk.red('DR');
        const amount = tx.transaction_type === 'credit' 
          ? chalk.green(formatCurrency(tx.amount))
          : chalk.red(formatCurrency(tx.amount));
        
        table.push([
          tx.transaction_id,
          tx.account_id,
          type,
          amount,
          formatDate(tx.created_at)
        ]);
      });

      console.log('\n' + table.toString());
      logSuccess(`Found ${result.transactions.length} transactions`);
    } catch (error) {
      spinner.stop();
      logError(`Failed to list transactions: ${error.message}`);
    }
  });

transactionsCmd
  .command('create')
  .description('Create a new transaction')
  .action(async () => {
    try {
      const answers = await inquirer.prompt([
        {
          type: 'input',
          name: 'account_id',
          message: 'Account ID:'
        },
        {
          type: 'list',
          name: 'transaction_type',
          message: 'Transaction Type:',
          choices: ['credit', 'debit']
        },
        {
          type: 'input',
          name: 'amount',
          message: 'Amount:',
          validate: (input) => !isNaN(parseFloat(input)) && parseFloat(input) > 0
        },
        {
          type: 'input',
          name: 'description',
          message: 'Description:'
        }
      ]);

      const spinner = createSpinner('Creating transaction...');
      spinner.start();

      answers.amount = parseFloat(answers.amount);
      answers.currency = 'USD';
      
      const transaction = await client.createTransaction(answers);
      spinner.stop();

      logSuccess('Transaction created successfully!');
      console.log(chalk.cyan('Transaction ID:'), transaction.transaction_id);
      console.log(chalk.cyan('Amount:'), formatCurrency(transaction.amount));
      console.log(chalk.cyan('Status:'), transaction.status);
    } catch (error) {
      logError(`Failed to create transaction: ${error.message}`);
    }
  });

// Payments commands
const paymentsCmd = program.command('payments').description('Payment management commands');

paymentsCmd
  .command('list')
  .description('List payments')
  .option('-l, --limit <number>', 'Limit number of results', '10')
  .option('-s, --status <status>', 'Filter by payment status')
  .action(async (options) => {
    const spinner = createSpinner('Fetching payments...');
    spinner.start();

    try {
      const params = { limit: options.limit };
      if (options.status) params.status = options.status;

      const result = await client.getPayments(params);
      spinner.stop();

      if (!result.payments || result.payments.length === 0) {
        logWarning('No payments found');
        return;
      }

      const table = new Table({
        head: [chalk.cyan('Payment ID'), chalk.cyan('Amount'), chalk.cyan('Type'), chalk.cyan('Status'), chalk.cyan('Date')],
        colWidths: [25, 12, 15, 12, 12]
      });

      result.payments.forEach(payment => {
        const status = payment.status === 'completed' ? chalk.green(payment.status) :
                      payment.status === 'failed' ? chalk.red(payment.status) :
                      chalk.yellow(payment.status);

        table.push([
          payment.payment_id,
          formatCurrency(payment.amount),
          payment.payment_type,
          status,
          formatDate(payment.created_at)
        ]);
      });

      console.log('\n' + table.toString());
      logSuccess(`Found ${result.payments.length} payments`);
    } catch (error) {
      spinner.stop();
      logError(`Failed to list payments: ${error.message}`);
    }
  });

// Export/import commands
program
  .command('export <type>')
  .description('Export data to JSON file')
  .option('-o, --output <file>', 'Output file path')
  .option('-l, --limit <number>', 'Limit number of records', '1000')
  .action(async (type, options) => {
    const validTypes = ['accounts', 'transactions', 'payments', 'cards', 'loans'];
    if (!validTypes.includes(type)) {
      logError(`Invalid type. Valid types: ${validTypes.join(', ')}`);
      return;
    }

    const spinner = createSpinner(`Exporting ${type}...`);
    spinner.start();

    try {
      let data;
      const params = { limit: options.limit };

      switch (type) {
        case 'accounts':
          data = await client.getAccounts(params);
          break;
        case 'transactions':
          data = await client.getTransactions(params);
          break;
        case 'payments':
          data = await client.getPayments(params);
          break;
        case 'cards':
          data = await client.getCards(params);
          break;
        case 'loans':
          data = await client.getLoans(params);
          break;
      }

      const outputFile = options.output || `${type}_export_${Date.now()}.json`;
      await fs.writeFile(outputFile, JSON.stringify(data, null, 2));
      
      spinner.stop();
      logSuccess(`Exported ${Object.values(data)[0]?.length || 0} ${type} to ${outputFile}`);
    } catch (error) {
      spinner.stop();
      logError(`Export failed: ${error.message}`);
    }
  });

// Batch operations
program
  .command('batch-lock-accounts')
  .description('Lock multiple accounts based on criteria')
  .option('-c, --customer <id>', 'Customer ID filter')
  .option('-r, --reason <reason>', 'Lock reason', 'Batch lock operation')
  .action(async (options) => {
    try {
      const confirm = await inquirer.prompt([{
        type: 'confirm',
        name: 'proceed',
        message: 'Are you sure you want to lock accounts? This action cannot be undone.',
        default: false
      }]);

      if (!confirm.proceed) {
        logInfo('Operation cancelled');
        return;
      }

      const spinner = createSpinner('Fetching accounts to lock...');
      spinner.start();

      const params = {};
      if (options.customer) params.customer_id = options.customer;

      const result = await client.getAccounts(params);
      const accounts = result.accounts.filter(acc => !acc.is_locked);

      if (accounts.length === 0) {
        spinner.stop();
        logWarning('No unlocked accounts found matching criteria');
        return;
      }

      spinner.text = `Locking ${accounts.length} accounts...`;

      let locked = 0;
      let failed = 0;

      for (const account of accounts) {
        try {
          await client.lockAccount(account.account_id, options.reason);
          locked++;
        } catch (error) {
          failed++;
          console.error(`Failed to lock ${account.account_id}: ${error.message}`);
        }
      }

      spinner.stop();
      logSuccess(`Locked ${locked} accounts`);
      if (failed > 0) {
        logWarning(`Failed to lock ${failed} accounts`);
      }
    } catch (error) {
      logError(`Batch lock failed: ${error.message}`);
    }
  });

// Handle unknown commands
program
  .command('*', { noHelp: true })
  .action(() => {
    logError('Unknown command. Use --help to see available commands.');
  });

// Error handling
process.on('unhandledRejection', (reason, promise) => {
  logError(`Unhandled Rejection at: ${promise} reason: ${reason}`);
});

process.on('uncaughtException', (error) => {
  logError(`Uncaught Exception: ${error.message}`);
  process.exit(1);
});

// Parse command line arguments
if (require.main === module) {
  program.parse(process.argv);
  
  // Show help if no command provided
  if (!process.argv.slice(2).length) {
    program.outputHelp();
  }
}