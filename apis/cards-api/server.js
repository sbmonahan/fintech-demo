/**
 * Cards API - Express.js Implementation
 * Card management service for the fintech demo system
 */

const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const { body, validationResult, query, param } = require('express-validator');
const jwt = require('jsonwebtoken');
const axios = require('axios');
require('dotenv').config();

const app = express();
const PORT = process.env.CARDS_PORT || 7403;
const JWT_SECRET = process.env.JWT_SECRET || 'demo-jwt-secret-key';
const ACCOUNTS_URL = process.env.ACCOUNTS_URL || 'http://localhost:7400/api/v1';
const TRANSACTIONS_URL = process.env.TRANSACTIONS_URL || 'http://localhost:7401/api/v1';

// Middleware
app.use(helmet());
app.use(cors({
  origin: process.env.DEMO_MODE === 'true' ? '*' : false
}));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: process.env.RATE_LIMIT_ENABLED === 'false' ? 0 : 100,
  message: 'Too many requests from this IP'
});
app.use(limiter);

// Logging
const logger = {
  info: (msg) => console.log(`[INFO] ${new Date().toISOString()} - ${msg}`),
  warn: (msg) => console.log(`[WARN] ${new Date().toISOString()} - ${msg}`),
  error: (msg) => console.log(`[ERROR] ${new Date().toISOString()} - ${msg}`)
};

// In-memory storage (demo purposes)
const cardsDB = new Map();
const cardTransactionsDB = new Map();
let cardCounter = 1;
const startupTime = new Date();

// Enums
const CardType = {
  DEBIT: 'debit',
  CREDIT: 'credit',
  PREPAID: 'prepaid'
};

const CardStatus = {
  ACTIVE: 'active',
  INACTIVE: 'inactive',
  BLOCKED: 'blocked',
  EXPIRED: 'expired',
  CANCELLED: 'cancelled'
};

const TransactionType = {
  PURCHASE: 'purchase',
  WITHDRAWAL: 'withdrawal',
  REFUND: 'refund'
};

// Helper functions
function generateCardId() {
  return `card_${Math.random().toString(36).substr(2, 12)}`;
}

function generateCardNumber() {
  // Generate a demo card number (not a real one)
  const prefix = '4111'; // Demo Visa prefix
  const middle = Math.random().toString().substr(2, 8);
  const last = '1234'; // Fixed last 4 for demo
  return `${prefix}${middle}${last}`;
}

function maskCardNumber(cardNumber) {
  return `**** **** **** ${cardNumber.slice(-4)}`;
}

// Authentication middleware
function authenticateToken(req, res, next) {
  if (process.env.DEMO_MODE === 'true') {
    req.user = { userId: 'demo_user', permissions: ['*'] };
    return next();
  }

  const authHeader = req.headers['authorization'];
  const token = authHeader && authHeader.split(' ')[1];

  if (!token) {
    return res.status(401).json({
      type: 'https://httpstatuses.com/401',
      title: 'Unauthorized',
      status: 401,
      detail: 'Access token is required'
    });
  }

  try {
    const user = jwt.verify(token, JWT_SECRET);
    req.user = user;
    next();
  } catch (err) {
    return res.status(403).json({
      type: 'https://httpstatuses.com/403',
      title: 'Forbidden',
      status: 403,
      detail: 'Invalid or expired token'
    });
  }
}

// Validation middleware
function handleValidationErrors(req, res, next) {
  const errors = validationResult(req);
  if (!errors.isEmpty()) {
    return res.status(400).json({
      type: 'https://httpstatuses.com/400',
      title: 'Validation Error',
      status: 400,
      detail: 'Request validation failed',
      errors: errors.array()
    });
  }
  next();
}

// External service calls
async function verifyAccount(accountId) {
  try {
    const response = await axios.get(
      `${ACCOUNTS_URL}/accounts/${accountId}`,
      { 
        headers: { Authorization: 'Bearer demo-token' },
        timeout: 5000
      }
    );
    return response.status === 200 ? response.data : null;
  } catch (error) {
    logger.warn(`Failed to verify account ${accountId}: ${error.message}`);
    return null;
  }
}

async function createTransaction(cardId, transactionData) {
  try {
    const card = cardsDB.get(cardId);
    if (!card) return null;

    const transaction = {
      transaction_id: `txn_${Math.random().toString(36).substr(2, 12)}`,
      card_id: cardId,
      account_id: card.account_id,
      ...transactionData,
      created_at: new Date(),
      status: 'completed'
    };

    // Store in local transactions
    if (!cardTransactionsDB.has(cardId)) {
      cardTransactionsDB.set(cardId, []);
    }
    cardTransactionsDB.get(cardId).push(transaction);

    // Also send to transactions API
    await axios.post(
      `${TRANSACTIONS_URL}/transactions`,
      {
        account_id: card.account_id,
        transaction_type: transactionData.transaction_type === 'purchase' ? 'debit' : 'credit',
        amount: transactionData.amount,
        currency: transactionData.currency,
        description: `Card transaction: ${transactionData.merchant_name}`,
        reference: transaction.transaction_id
      },
      { 
        headers: { Authorization: 'Bearer demo-token' },
        timeout: 5000
      }
    );

    return transaction;
  } catch (error) {
    logger.error(`Failed to create transaction: ${error.message}`);
    return null;
  }
}

// Routes

// Health check
app.get('/health', (req, res) => {
  const uptime = Math.floor((new Date() - startupTime) / 1000);
  
  res.json({
    status: 'healthy',
    version: '1.0.0',
    uptime,
    stats: {
      total_cards: cardsDB.size,
      active_cards: Array.from(cardsDB.values()).filter(c => c.status === CardStatus.ACTIVE).length,
      total_transactions: Array.from(cardTransactionsDB.values()).flat().length
    },
    timestamp: new Date()
  });
});

// Issue a new card
app.post('/api/v1/cards', [
  authenticateToken,
  body('account_id').notEmpty().withMessage('Account ID is required'),
  body('card_type').isIn(Object.values(CardType)).withMessage('Invalid card type'),
  body('cardholder_name').notEmpty().withMessage('Cardholder name is required'),
  handleValidationErrors
], async (req, res) => {
  try {
    const { account_id, card_type, cardholder_name, shipping_address } = req.body;

    // Verify account exists
    const account = await verifyAccount(account_id);
    if (!account) {
      return res.status(400).json({
        type: 'https://httpstatuses.com/400',
        title: 'Invalid Account',
        status: 400,
        detail: 'Account not found or invalid'
      });
    }

    const cardId = generateCardId();
    const cardNumber = generateCardNumber();
    const now = new Date();
    const expiryDate = new Date();
    expiryDate.setFullYear(expiryDate.getFullYear() + 4);

    const card = {
      card_id: cardId,
      account_id,
      customer_id: account.customer_id,
      card_number: maskCardNumber(cardNumber),
      full_card_number: cardNumber, // Store for demo - never do this in production!
      card_type,
      status: CardStatus.ACTIVE,
      cardholder_name,
      expiry_month: expiryDate.getMonth() + 1,
      expiry_year: expiryDate.getFullYear(),
      is_locked: false,
      daily_limit: card_type === CardType.CREDIT ? 5000 : 1000,
      monthly_limit: card_type === CardType.CREDIT ? 50000 : 10000,
      transaction_limit: card_type === CardType.CREDIT ? 2000 : 500,
      atm_daily_limit: 500,
      shipping_address,
      created_at: now,
      updated_at: now
    };

    cardsDB.set(cardId, card);
    logger.info(`Issued new ${card_type} card ${cardId} for account ${account_id}`);

    // Remove sensitive data before sending response
    const response = { ...card };
    delete response.full_card_number;

    res.status(201).json(response);
  } catch (error) {
    logger.error(`Error issuing card: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to issue card'
    });
  }
});

// List cards
app.get('/api/v1/cards', [
  authenticateToken,
  query('limit').optional().isInt({ min: 1, max: 100 }).withMessage('Limit must be between 1 and 100'),
  query('offset').optional().isInt({ min: 0 }).withMessage('Offset must be non-negative'),
  handleValidationErrors
], (req, res) => {
  try {
    const { customer_id, account_id, status, limit = 20, offset = 0 } = req.query;
    
    let filteredCards = Array.from(cardsDB.values());

    // Apply filters
    if (customer_id) {
      filteredCards = filteredCards.filter(c => c.customer_id === customer_id);
    }
    if (account_id) {
      filteredCards = filteredCards.filter(c => c.account_id === account_id);
    }
    if (status) {
      filteredCards = filteredCards.filter(c => c.status === status);
    }

    // Sort by creation date (newest first)
    filteredCards.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

    // Pagination
    const total = filteredCards.length;
    const paginatedCards = filteredCards.slice(offset, offset + parseInt(limit));

    // Remove sensitive data
    const cards = paginatedCards.map(card => {
      const { full_card_number, ...safeCard } = card;
      return safeCard;
    });

    res.json({
      total,
      limit: parseInt(limit),
      offset: parseInt(offset),
      cards
    });
  } catch (error) {
    logger.error(`Error listing cards: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to list cards'
    });
  }
});

// Get card details
app.get('/api/v1/cards/:card_id', [
  authenticateToken,
  param('card_id').notEmpty().withMessage('Card ID is required'),
  handleValidationErrors
], (req, res) => {
  try {
    const { card_id } = req.params;
    const card = cardsDB.get(card_id);

    if (!card) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Card Not Found',
        status: 404,
        detail: 'Card not found'
      });
    }

    // Remove sensitive data
    const { full_card_number, ...safeCard } = card;
    res.json(safeCard);
  } catch (error) {
    logger.error(`Error getting card: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to get card'
    });
  }
});

// Lock card
app.post('/api/v1/cards/:card_id/lock', [
  authenticateToken,
  param('card_id').notEmpty().withMessage('Card ID is required'),
  body('reason').notEmpty().withMessage('Reason is required'),
  handleValidationErrors
], (req, res) => {
  try {
    const { card_id } = req.params;
    const { reason } = req.body;
    const card = cardsDB.get(card_id);

    if (!card) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Card Not Found',
        status: 404,
        detail: 'Card not found'
      });
    }

    card.is_locked = true;
    card.lock_reason = reason;
    card.locked_at = new Date();
    card.updated_at = new Date();

    logger.info(`Locked card ${card_id}: ${reason}`);

    const { full_card_number, ...safeCard } = card;
    res.json(safeCard);
  } catch (error) {
    logger.error(`Error locking card: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to lock card'
    });
  }
});

// Unlock card
app.post('/api/v1/cards/:card_id/unlock', [
  authenticateToken,
  param('card_id').notEmpty().withMessage('Card ID is required'),
  handleValidationErrors
], (req, res) => {
  try {
    const { card_id } = req.params;
    const card = cardsDB.get(card_id);

    if (!card) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Card Not Found',
        status: 404,
        detail: 'Card not found'
      });
    }

    card.is_locked = false;
    card.lock_reason = null;
    card.locked_at = null;
    card.updated_at = new Date();

    logger.info(`Unlocked card ${card_id}`);

    const { full_card_number, ...safeCard } = card;
    res.json(safeCard);
  } catch (error) {
    logger.error(`Error unlocking card: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to unlock card'
    });
  }
});

// Authorize transaction
app.post('/api/v1/cards/:card_id/authorize', [
  authenticateToken,
  param('card_id').notEmpty().withMessage('Card ID is required'),
  body('amount').isFloat({ min: 0.01 }).withMessage('Amount must be greater than 0'),
  body('currency').matches(/^[A-Z]{3}$/).withMessage('Invalid currency code'),
  body('merchant_name').notEmpty().withMessage('Merchant name is required'),
  body('transaction_type').isIn(Object.values(TransactionType)).withMessage('Invalid transaction type'),
  handleValidationErrors
], async (req, res) => {
  try {
    const { card_id } = req.params;
    const { amount, currency, merchant_name, merchant_category, transaction_type } = req.body;
    
    const card = cardsDB.get(card_id);

    if (!card) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Card Not Found',
        status: 404,
        detail: 'Card not found'
      });
    }

    // Check if card is active and not locked
    if (card.status !== CardStatus.ACTIVE || card.is_locked) {
      return res.status(402).json({
        authorized: false,
        decline_reason: 'Card is inactive or locked',
        transaction_id: null,
        authorization_code: null
      });
    }

    // Check limits (simplified)
    if (amount > card.transaction_limit) {
      return res.status(402).json({
        authorized: false,
        decline_reason: 'Amount exceeds transaction limit',
        transaction_id: null,
        authorization_code: null
      });
    }

    // Create transaction
    const transaction = await createTransaction(card_id, {
      amount,
      currency,
      merchant_name,
      merchant_category: merchant_category || 'GENERAL',
      transaction_type
    });

    if (!transaction) {
      return res.status(500).json({
        authorized: false,
        decline_reason: 'Transaction processing failed',
        transaction_id: null,
        authorization_code: null
      });
    }

    logger.info(`Authorized transaction ${transaction.transaction_id} for card ${card_id}`);

    res.json({
      authorized: true,
      authorization_code: `AUTH_${Math.random().toString(36).substr(2, 8).toUpperCase()}`,
      transaction_id: transaction.transaction_id,
      decline_reason: null
    });
  } catch (error) {
    logger.error(`Error authorizing transaction: ${error.message}`);
    res.status(500).json({
      authorized: false,
      decline_reason: 'System error',
      transaction_id: null,
      authorization_code: null
    });
  }
});

// Get card transactions
app.get('/api/v1/cards/:card_id/transactions', [
  authenticateToken,
  param('card_id').notEmpty().withMessage('Card ID is required'),
  handleValidationErrors
], (req, res) => {
  try {
    const { card_id } = req.params;
    const { limit = 20, offset = 0 } = req.query;

    if (!cardsDB.has(card_id)) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Card Not Found',
        status: 404,
        detail: 'Card not found'
      });
    }

    const transactions = cardTransactionsDB.get(card_id) || [];
    
    // Sort by creation date (newest first)
    transactions.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

    // Pagination
    const total = transactions.length;
    const paginatedTransactions = transactions.slice(offset, offset + parseInt(limit));

    res.json({
      total,
      limit: parseInt(limit),
      offset: parseInt(offset),
      transactions: paginatedTransactions
    });
  } catch (error) {
    logger.error(`Error getting card transactions: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to get transactions'
    });
  }
});

// Error handling middleware
app.use((err, req, res, next) => {
  logger.error(`Unhandled error: ${err.message}`);
  res.status(500).json({
    type: 'https://httpstatuses.com/500',
    title: 'Internal Server Error',
    status: 500,
    detail: 'An unexpected error occurred'
  });
});

// 404 handler
app.use('*', (req, res) => {
  res.status(404).json({
    type: 'https://httpstatuses.com/404',
    title: 'Not Found',
    status: 404,
    detail: `Route ${req.originalUrl} not found`
  });
});

// Initialize demo data
if (process.env.ENABLE_MOCK_DATA === 'true') {
  logger.info('Initializing with demo card data...');
  
  const demoCard = {
    card_id: 'card_demo123456',
    account_id: 'acc_demo123456',
    customer_id: 'cust_demo123',
    card_number: '**** **** **** 1234',
    full_card_number: '4111111111111234',
    card_type: CardType.DEBIT,
    status: CardStatus.ACTIVE,
    cardholder_name: 'Demo User',
    expiry_month: 12,
    expiry_year: 2028,
    is_locked: false,
    daily_limit: 1000,
    monthly_limit: 10000,
    transaction_limit: 500,
    atm_daily_limit: 500,
    created_at: new Date(),
    updated_at: new Date()
  };
  
  cardsDB.set(demoCard.card_id, demoCard);
}

// Start server
app.listen(PORT, () => {
  logger.info(`Cards API server running on port ${PORT}`);
  logger.info(`Environment: ${process.env.NODE_ENV || 'development'}`);
  logger.info(`Demo mode: ${process.env.DEMO_MODE === 'true' ? 'enabled' : 'disabled'}`);
});

module.exports = app;