/**
 * Payments API - Express.js Implementation
 * Payment processing service for the fintech demo system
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
const PORT = process.env.PAYMENTS_PORT || 7402;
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
const paymentsDB = new Map();
const paymentMethodsDB = new Map();
const paymentSchedulesDB = new Map();
let paymentCounter = 1;
const startupTime = new Date();

// Enums
const PaymentStatus = {
  PENDING: 'pending',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  FAILED: 'failed',
  CANCELLED: 'cancelled',
  REFUNDED: 'refunded'
};

const PaymentType = {
  TRANSFER: 'transfer',
  BILL_PAYMENT: 'bill_payment',
  WIRE_TRANSFER: 'wire_transfer',
  ACH_TRANSFER: 'ach_transfer',
  P2P_TRANSFER: 'p2p_transfer'
};

const PaymentMethodType = {
  BANK_ACCOUNT: 'bank_account',
  DEBIT_CARD: 'debit_card',
  CREDIT_CARD: 'credit_card',
  DIGITAL_WALLET: 'digital_wallet'
};

// Helper functions
function generatePaymentId() {
  return `pay_${Math.random().toString(36).substr(2, 12)}`;
}

function generatePaymentMethodId() {
  return `pm_${Math.random().toString(36).substr(2, 12)}`;
}

function generateScheduleId() {
  return `sched_${Math.random().toString(36).substr(2, 12)}`;
}

function maskAccountNumber(accountNumber) {
  if (!accountNumber) return null;
  return `****${accountNumber.slice(-4)}`;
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

async function createTransaction(paymentId, transactionData) {
  try {
    const transaction = {
      payment_id: paymentId,
      ...transactionData,
      created_at: new Date()
    };

    // Send to transactions API
    await axios.post(
      `${TRANSACTIONS_URL}/transactions`,
      {
        account_id: transactionData.from_account_id,
        transaction_type: 'debit',
        amount: transactionData.amount,
        currency: transactionData.currency,
        description: `Payment: ${transactionData.description}`,
        reference: paymentId
      },
      { 
        headers: { Authorization: 'Bearer demo-token' },
        timeout: 5000
      }
    );

    // If there's a to_account_id, create credit transaction
    if (transactionData.to_account_id) {
      await axios.post(
        `${TRANSACTIONS_URL}/transactions`,
        {
          account_id: transactionData.to_account_id,
          transaction_type: 'credit',
          amount: transactionData.amount,
          currency: transactionData.currency,
          description: `Payment received: ${transactionData.description}`,
          reference: paymentId
        },
        { 
          headers: { Authorization: 'Bearer demo-token' },
          timeout: 5000
        }
      );
    }

    return transaction;
  } catch (error) {
    logger.error(`Failed to create transaction for payment ${paymentId}: ${error.message}`);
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
      total_payments: paymentsDB.size,
      completed_payments: Array.from(paymentsDB.values()).filter(p => p.status === PaymentStatus.COMPLETED).length,
      pending_payments: Array.from(paymentsDB.values()).filter(p => p.status === PaymentStatus.PENDING).length,
      payment_methods: paymentMethodsDB.size,
      scheduled_payments: paymentSchedulesDB.size
    },
    timestamp: new Date()
  });
});

// Create payment
app.post('/api/v1/payments', [
  authenticateToken,
  body('from_account_id').notEmpty().withMessage('From account ID is required'),
  body('amount').isFloat({ min: 0.01 }).withMessage('Amount must be greater than 0'),
  body('currency').matches(/^[A-Z]{3}$/).withMessage('Invalid currency code'),
  body('payment_type').isIn(Object.values(PaymentType)).withMessage('Invalid payment type'),
  body('description').notEmpty().withMessage('Description is required'),
  handleValidationErrors
], async (req, res) => {
  try {
    const {
      from_account_id,
      to_account_id,
      external_account,
      amount,
      currency,
      payment_type,
      description,
      payment_method_id,
      scheduled_date,
      metadata
    } = req.body;

    // Verify source account
    const fromAccount = await verifyAccount(from_account_id);
    if (!fromAccount) {
      return res.status(400).json({
        type: 'https://httpstatuses.com/400',
        title: 'Invalid Account',
        status: 400,
        detail: 'Source account not found or invalid'
      });
    }

    // If internal transfer, verify destination account
    let toAccount = null;
    if (to_account_id) {
      toAccount = await verifyAccount(to_account_id);
      if (!toAccount) {
        return res.status(400).json({
          type: 'https://httpstatuses.com/400',
          title: 'Invalid Account',
          status: 400,
          detail: 'Destination account not found or invalid'
        });
      }
    }

    const paymentId = generatePaymentId();
    const now = new Date();
    
    // Determine processing date
    const processingDate = scheduled_date ? new Date(scheduled_date) : now;
    const isScheduled = processingDate > now;

    const payment = {
      payment_id: paymentId,
      customer_id: fromAccount.customer_id,
      from_account_id,
      to_account_id,
      external_account,
      amount: parseFloat(amount),
      currency,
      payment_type,
      status: isScheduled ? PaymentStatus.PENDING : PaymentStatus.PROCESSING,
      description,
      payment_method_id,
      scheduled_date: processingDate,
      processing_date: isScheduled ? null : now,
      completion_date: null,
      reference_number: `REF_${Math.random().toString(36).substr(2, 8).toUpperCase()}`,
      metadata: metadata || {},
      created_at: now,
      updated_at: now
    };

    paymentsDB.set(paymentId, payment);

    // If not scheduled, process immediately
    if (!isScheduled) {
      await processPayment(paymentId);
    }

    logger.info(`Created ${isScheduled ? 'scheduled ' : ''}payment ${paymentId}`);

    res.status(201).json(payment);
  } catch (error) {
    logger.error(`Error creating payment: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to create payment'
    });
  }
});

// Process payment (internal function exposed for demo)
async function processPayment(paymentId) {
  try {
    const payment = paymentsDB.get(paymentId);
    if (!payment) return false;

    // Simulate processing delay
    await new Promise(resolve => setTimeout(resolve, 100));

    // Create transaction records
    const transaction = await createTransaction(paymentId, {
      from_account_id: payment.from_account_id,
      to_account_id: payment.to_account_id,
      amount: payment.amount,
      currency: payment.currency,
      description: payment.description
    });

    if (!transaction) {
      payment.status = PaymentStatus.FAILED;
      payment.failure_reason = 'Transaction creation failed';
    } else {
      payment.status = PaymentStatus.COMPLETED;
      payment.completion_date = new Date();
      payment.processing_date = payment.processing_date || new Date();
    }

    payment.updated_at = new Date();
    logger.info(`Processed payment ${paymentId}: ${payment.status}`);
    
    return payment.status === PaymentStatus.COMPLETED;
  } catch (error) {
    logger.error(`Error processing payment ${paymentId}: ${error.message}`);
    const payment = paymentsDB.get(paymentId);
    if (payment) {
      payment.status = PaymentStatus.FAILED;
      payment.failure_reason = error.message;
      payment.updated_at = new Date();
    }
    return false;
  }
}

// List payments
app.get('/api/v1/payments', [
  authenticateToken,
  query('limit').optional().isInt({ min: 1, max: 100 }).withMessage('Limit must be between 1 and 100'),
  query('offset').optional().isInt({ min: 0 }).withMessage('Offset must be non-negative'),
  handleValidationErrors
], (req, res) => {
  try {
    const { 
      customer_id, 
      account_id, 
      status, 
      payment_type, 
      from_date, 
      to_date, 
      limit = 20, 
      offset = 0 
    } = req.query;
    
    let filteredPayments = Array.from(paymentsDB.values());

    // Apply filters
    if (customer_id) {
      filteredPayments = filteredPayments.filter(p => p.customer_id === customer_id);
    }
    if (account_id) {
      filteredPayments = filteredPayments.filter(p => 
        p.from_account_id === account_id || p.to_account_id === account_id
      );
    }
    if (status) {
      filteredPayments = filteredPayments.filter(p => p.status === status);
    }
    if (payment_type) {
      filteredPayments = filteredPayments.filter(p => p.payment_type === payment_type);
    }
    if (from_date) {
      const fromDate = new Date(from_date);
      filteredPayments = filteredPayments.filter(p => new Date(p.created_at) >= fromDate);
    }
    if (to_date) {
      const toDate = new Date(to_date);
      filteredPayments = filteredPayments.filter(p => new Date(p.created_at) <= toDate);
    }

    // Sort by creation date (newest first)
    filteredPayments.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

    // Pagination
    const total = filteredPayments.length;
    const paginatedPayments = filteredPayments.slice(offset, offset + parseInt(limit));

    res.json({
      total,
      limit: parseInt(limit),
      offset: parseInt(offset),
      payments: paginatedPayments
    });
  } catch (error) {
    logger.error(`Error listing payments: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to list payments'
    });
  }
});

// Get payment details
app.get('/api/v1/payments/:payment_id', [
  authenticateToken,
  param('payment_id').notEmpty().withMessage('Payment ID is required'),
  handleValidationErrors
], (req, res) => {
  try {
    const { payment_id } = req.params;
    const payment = paymentsDB.get(payment_id);

    if (!payment) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Payment Not Found',
        status: 404,
        detail: 'Payment not found'
      });
    }

    res.json(payment);
  } catch (error) {
    logger.error(`Error getting payment: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to get payment'
    });
  }
});

// Cancel payment
app.post('/api/v1/payments/:payment_id/cancel', [
  authenticateToken,
  param('payment_id').notEmpty().withMessage('Payment ID is required'),
  body('reason').optional().isString(),
  handleValidationErrors
], (req, res) => {
  try {
    const { payment_id } = req.params;
    const { reason } = req.body;
    const payment = paymentsDB.get(payment_id);

    if (!payment) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Payment Not Found',
        status: 404,
        detail: 'Payment not found'
      });
    }

    // Can only cancel pending or processing payments
    if (![PaymentStatus.PENDING, PaymentStatus.PROCESSING].includes(payment.status)) {
      return res.status(400).json({
        type: 'https://httpstatuses.com/400',
        title: 'Invalid Operation',
        status: 400,
        detail: `Cannot cancel payment with status: ${payment.status}`
      });
    }

    payment.status = PaymentStatus.CANCELLED;
    payment.cancellation_reason = reason || 'User requested cancellation';
    payment.cancelled_at = new Date();
    payment.updated_at = new Date();

    logger.info(`Cancelled payment ${payment_id}`);

    res.json(payment);
  } catch (error) {
    logger.error(`Error cancelling payment: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to cancel payment'
    });
  }
});

// Refund payment
app.post('/api/v1/payments/:payment_id/refund', [
  authenticateToken,
  param('payment_id').notEmpty().withMessage('Payment ID is required'),
  body('amount').optional().isFloat({ min: 0.01 }),
  body('reason').notEmpty().withMessage('Refund reason is required'),
  handleValidationErrors
], async (req, res) => {
  try {
    const { payment_id } = req.params;
    const { amount, reason } = req.body;
    const originalPayment = paymentsDB.get(payment_id);

    if (!originalPayment) {
      return res.status(404).json({
        type: 'https://httpstatuses.com/404',
        title: 'Payment Not Found',
        status: 404,
        detail: 'Payment not found'
      });
    }

    // Can only refund completed payments
    if (originalPayment.status !== PaymentStatus.COMPLETED) {
      return res.status(400).json({
        type: 'https://httpstatuses.com/400',
        title: 'Invalid Operation',
        status: 400,
        detail: 'Can only refund completed payments'
      });
    }

    const refundAmount = amount || originalPayment.amount;
    if (refundAmount > originalPayment.amount) {
      return res.status(400).json({
        type: 'https://httpstatuses.com/400',
        title: 'Invalid Amount',
        status: 400,
        detail: 'Refund amount cannot exceed original payment amount'
      });
    }

    // Create refund payment
    const refundId = generatePaymentId();
    const now = new Date();

    const refund = {
      payment_id: refundId,
      customer_id: originalPayment.customer_id,
      from_account_id: originalPayment.to_account_id || null,
      to_account_id: originalPayment.from_account_id,
      amount: refundAmount,
      currency: originalPayment.currency,
      payment_type: 'refund',
      status: PaymentStatus.COMPLETED,
      description: `Refund for payment ${payment_id}: ${reason}`,
      original_payment_id: payment_id,
      processing_date: now,
      completion_date: now,
      reference_number: `REF_${Math.random().toString(36).substr(2, 8).toUpperCase()}`,
      metadata: { refund_reason: reason },
      created_at: now,
      updated_at: now
    };

    paymentsDB.set(refundId, refund);

    // Create refund transaction
    await createTransaction(refundId, {
      from_account_id: refund.from_account_id,
      to_account_id: refund.to_account_id,
      amount: refundAmount,
      currency: refund.currency,
      description: refund.description
    });

    // Update original payment status if fully refunded
    if (refundAmount === originalPayment.amount) {
      originalPayment.status = PaymentStatus.REFUNDED;
      originalPayment.refunded_at = now;
      originalPayment.updated_at = now;
    }

    logger.info(`Created refund ${refundId} for payment ${payment_id}`);

    res.status(201).json(refund);
  } catch (error) {
    logger.error(`Error creating refund: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to create refund'
    });
  }
});

// Add payment method
app.post('/api/v1/payment-methods', [
  authenticateToken,
  body('customer_id').notEmpty().withMessage('Customer ID is required'),
  body('method_type').isIn(Object.values(PaymentMethodType)).withMessage('Invalid payment method type'),
  body('account_number').notEmpty().withMessage('Account number is required'),
  handleValidationErrors
], (req, res) => {
  try {
    const {
      customer_id,
      method_type,
      account_number,
      routing_number,
      card_expiry,
      cardholder_name,
      billing_address,
      is_default
    } = req.body;

    const paymentMethodId = generatePaymentMethodId();
    const now = new Date();

    const paymentMethod = {
      payment_method_id: paymentMethodId,
      customer_id,
      method_type,
      masked_account_number: maskAccountNumber(account_number),
      routing_number: routing_number || null,
      card_expiry: card_expiry || null,
      cardholder_name: cardholder_name || null,
      billing_address: billing_address || null,
      is_active: true,
      is_default: is_default || false,
      created_at: now,
      updated_at: now
    };

    paymentMethodsDB.set(paymentMethodId, paymentMethod);

    logger.info(`Added payment method ${paymentMethodId} for customer ${customer_id}`);

    res.status(201).json(paymentMethod);
  } catch (error) {
    logger.error(`Error adding payment method: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to add payment method'
    });
  }
});

// List payment methods
app.get('/api/v1/payment-methods', [
  authenticateToken,
  query('customer_id').optional().notEmpty(),
  handleValidationErrors
], (req, res) => {
  try {
    const { customer_id, method_type } = req.query;
    
    let filteredMethods = Array.from(paymentMethodsDB.values());

    // Apply filters
    if (customer_id) {
      filteredMethods = filteredMethods.filter(m => m.customer_id === customer_id);
    }
    if (method_type) {
      filteredMethods = filteredMethods.filter(m => m.method_type === method_type);
    }

    // Filter only active methods
    filteredMethods = filteredMethods.filter(m => m.is_active);

    // Sort by creation date (newest first)
    filteredMethods.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

    res.json({
      total: filteredMethods.length,
      payment_methods: filteredMethods
    });
  } catch (error) {
    logger.error(`Error listing payment methods: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to list payment methods'
    });
  }
});

// Process scheduled payments (endpoint for demo/testing)
app.post('/api/v1/scheduled-payments/process', [
  authenticateToken,
  handleValidationErrors
], async (req, res) => {
  try {
    const now = new Date();
    let processedCount = 0;
    let failedCount = 0;

    // Find scheduled payments that are due
    const duePayments = Array.from(paymentsDB.values()).filter(p => 
      p.status === PaymentStatus.PENDING && 
      new Date(p.scheduled_date) <= now
    );

    logger.info(`Processing ${duePayments.length} scheduled payments`);

    for (const payment of duePayments) {
      const success = await processPayment(payment.payment_id);
      if (success) {
        processedCount++;
      } else {
        failedCount++;
      }
    }

    res.json({
      processed: processedCount,
      failed: failedCount,
      total_due: duePayments.length,
      processed_at: now
    });
  } catch (error) {
    logger.error(`Error processing scheduled payments: ${error.message}`);
    res.status(500).json({
      type: 'https://httpstatuses.com/500',
      title: 'Internal Server Error',
      status: 500,
      detail: 'Failed to process scheduled payments'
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
  logger.info('Initializing with demo payment data...');
  
  const demoPayment = {
    payment_id: 'pay_demo123456',
    customer_id: 'cust_demo123',
    from_account_id: 'acc_demo123456',
    to_account_id: null,
    external_account: {
      bank_name: 'Demo Bank',
      account_number: '****5678',
      routing_number: '123456789'
    },
    amount: 500.00,
    currency: 'USD',
    payment_type: PaymentType.BILL_PAYMENT,
    status: PaymentStatus.COMPLETED,
    description: 'Electric bill payment',
    processing_date: new Date(),
    completion_date: new Date(),
    reference_number: 'REF_DEMO123',
    created_at: new Date(),
    updated_at: new Date()
  };
  
  paymentsDB.set(demoPayment.payment_id, demoPayment);

  const demoPaymentMethod = {
    payment_method_id: 'pm_demo123456',
    customer_id: 'cust_demo123',
    method_type: PaymentMethodType.BANK_ACCOUNT,
    masked_account_number: '****5678',
    routing_number: '123456789',
    is_active: true,
    is_default: true,
    created_at: new Date(),
    updated_at: new Date()
  };
  
  paymentMethodsDB.set(demoPaymentMethod.payment_method_id, demoPaymentMethod);
}

// Start server
app.listen(PORT, () => {
  logger.info(`Payments API server running on port ${PORT}`);
  logger.info(`Environment: ${process.env.NODE_ENV || 'development'}`);
  logger.info(`Demo mode: ${process.env.DEMO_MODE === 'true' ? 'enabled' : 'disabled'}`);
});

module.exports = app;