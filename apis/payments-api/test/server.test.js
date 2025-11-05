const request = require('supertest');
const app = require('./server');

describe('Payments API', () => {
  let testPayment;

  beforeAll(() => {
    // Set demo mode for testing
    process.env.DEMO_MODE = 'true';
    process.env.ENABLE_MOCK_DATA = 'true';
  });

  describe('Health Check', () => {
    test('GET /health should return service status', async () => {
      const response = await request(app)
        .get('/health')
        .expect(200);

      expect(response.body).toHaveProperty('status', 'healthy');
      expect(response.body).toHaveProperty('version');
      expect(response.body).toHaveProperty('uptime');
      expect(response.body).toHaveProperty('stats');
    });
  });

  describe('Payment Processing', () => {
    test('POST /api/v1/payments should create a new payment', async () => {
      const paymentData = {
        from_account_id: 'acc_demo123456',
        amount: 100.00,
        currency: 'USD',
        payment_type: 'transfer',
        description: 'Test payment',
        external_account: {
          bank_name: 'Test Bank',
          account_number: 'test123456',
          routing_number: '123456789'
        }
      };

      const response = await request(app)
        .post('/api/v1/payments')
        .send(paymentData)
        .expect(201);

      expect(response.body).toHaveProperty('payment_id');
      expect(response.body.amount).toBe(100.00);
      expect(response.body.currency).toBe('USD');
      expect(response.body.payment_type).toBe('transfer');
      expect(response.body).toHaveProperty('status');
      
      testPayment = response.body;
    });

    test('GET /api/v1/payments should list payments', async () => {
      const response = await request(app)
        .get('/api/v1/payments')
        .expect(200);

      expect(response.body).toHaveProperty('total');
      expect(response.body).toHaveProperty('payments');
      expect(Array.isArray(response.body.payments)).toBe(true);
    });

    test('GET /api/v1/payments/:payment_id should return payment details', async () => {
      const response = await request(app)
        .get(`/api/v1/payments/${testPayment.payment_id}`)
        .expect(200);

      expect(response.body.payment_id).toBe(testPayment.payment_id);
      expect(response.body.amount).toBe(testPayment.amount);
    });

    test('POST /api/v1/payments/:payment_id/cancel should cancel pending payment', async () => {
      // Create a scheduled payment first
      const scheduledPaymentData = {
        from_account_id: 'acc_demo123456',
        amount: 50.00,
        currency: 'USD',
        payment_type: 'transfer',
        description: 'Scheduled test payment',
        scheduled_date: new Date(Date.now() + 24 * 60 * 60 * 1000) // Tomorrow
      };

      const createResponse = await request(app)
        .post('/api/v1/payments')
        .send(scheduledPaymentData)
        .expect(201);

      const cancelData = {
        reason: 'User requested cancellation'
      };

      const response = await request(app)
        .post(`/api/v1/payments/${createResponse.body.payment_id}/cancel`)
        .send(cancelData)
        .expect(200);

      expect(response.body.status).toBe('cancelled');
      expect(response.body.cancellation_reason).toBe('User requested cancellation');
    });
  });

  describe('Payment Methods', () => {
    test('POST /api/v1/payment-methods should add payment method', async () => {
      const methodData = {
        customer_id: 'cust_demo123',
        method_type: 'bank_account',
        account_number: '123456789',
        routing_number: '987654321',
        is_default: true
      };

      const response = await request(app)
        .post('/api/v1/payment-methods')
        .send(methodData)
        .expect(201);

      expect(response.body).toHaveProperty('payment_method_id');
      expect(response.body.method_type).toBe('bank_account');
      expect(response.body.masked_account_number).toBe('****6789');
      expect(response.body.is_default).toBe(true);
    });

    test('GET /api/v1/payment-methods should list payment methods', async () => {
      const response = await request(app)
        .get('/api/v1/payment-methods?customer_id=cust_demo123')
        .expect(200);

      expect(response.body).toHaveProperty('total');
      expect(response.body).toHaveProperty('payment_methods');
      expect(Array.isArray(response.body.payment_methods)).toBe(true);
    });
  });

  describe('Refunds', () => {
    test('POST /api/v1/payments/:payment_id/refund should create refund for completed payment', async () => {
      // First, we need a completed payment - let's use the demo payment
      const refundData = {
        amount: 250.00,
        reason: 'Customer requested refund'
      };

      const response = await request(app)
        .post('/api/v1/payments/pay_demo123456/refund')
        .send(refundData)
        .expect(201);

      expect(response.body).toHaveProperty('payment_id');
      expect(response.body.amount).toBe(250.00);
      expect(response.body.payment_type).toBe('refund');
      expect(response.body.status).toBe('completed');
      expect(response.body.original_payment_id).toBe('pay_demo123456');
    });
  });

  describe('Scheduled Payments', () => {
    test('POST /api/v1/scheduled-payments/process should process due payments', async () => {
      const response = await request(app)
        .post('/api/v1/scheduled-payments/process')
        .expect(200);

      expect(response.body).toHaveProperty('processed');
      expect(response.body).toHaveProperty('failed');
      expect(response.body).toHaveProperty('total_due');
      expect(response.body).toHaveProperty('processed_at');
    });
  });

  describe('Error Handling', () => {
    test('GET /api/v1/payments/nonexistent should return 404', async () => {
      const response = await request(app)
        .get('/api/v1/payments/nonexistent')
        .expect(404);

      expect(response.body.status).toBe(404);
      expect(response.body.title).toBe('Payment Not Found');
    });

    test('POST /api/v1/payments with invalid data should return 400', async () => {
      const invalidData = {
        // Missing required fields
        amount: -10 // Invalid amount
      };

      const response = await request(app)
        .post('/api/v1/payments')
        .send(invalidData)
        .expect(400);

      expect(response.body.status).toBe(400);
      expect(response.body.title).toBe('Validation Error');
    });

    test('GET /nonexistent-route should return 404', async () => {
      const response = await request(app)
        .get('/nonexistent-route')
        .expect(404);

      expect(response.body.status).toBe(404);
      expect(response.body.title).toBe('Not Found');
    });
  });
});

// Cleanup after tests
afterAll(() => {
  // Reset environment
  delete process.env.DEMO_MODE;
  delete process.env.ENABLE_MOCK_DATA;
});