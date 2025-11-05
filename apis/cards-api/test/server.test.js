const request = require('supertest');
const app = require('./server');

describe('Cards API', () => {
  let testCard;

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

  describe('Card Management', () => {
    test('POST /api/v1/cards should issue a new card', async () => {
      const cardData = {
        account_id: 'acc_demo123456',
        card_type: 'debit',
        cardholder_name: 'Test User',
        shipping_address: {
          street: '123 Test St',
          city: 'Test City',
          state: 'TS',
          zip: '12345',
          country: 'US'
        }
      };

      const response = await request(app)
        .post('/api/v1/cards')
        .send(cardData)
        .expect(201);

      expect(response.body).toHaveProperty('card_id');
      expect(response.body).toHaveProperty('card_number');
      expect(response.body.card_type).toBe('debit');
      expect(response.body.cardholder_name).toBe('Test User');
      expect(response.body.status).toBe('active');
      
      testCard = response.body;
    });

    test('GET /api/v1/cards should list cards', async () => {
      const response = await request(app)
        .get('/api/v1/cards')
        .expect(200);

      expect(response.body).toHaveProperty('total');
      expect(response.body).toHaveProperty('cards');
      expect(Array.isArray(response.body.cards)).toBe(true);
    });

    test('GET /api/v1/cards/:card_id should return card details', async () => {
      const response = await request(app)
        .get(`/api/v1/cards/${testCard.card_id}`)
        .expect(200);

      expect(response.body.card_id).toBe(testCard.card_id);
      expect(response.body).toHaveProperty('card_number');
      expect(response.body).not.toHaveProperty('full_card_number');
    });

    test('POST /api/v1/cards/:card_id/lock should lock card', async () => {
      const lockData = {
        reason: 'Security concern'
      };

      const response = await request(app)
        .post(`/api/v1/cards/${testCard.card_id}/lock`)
        .send(lockData)
        .expect(200);

      expect(response.body.is_locked).toBe(true);
      expect(response.body.lock_reason).toBe('Security concern');
    });

    test('POST /api/v1/cards/:card_id/unlock should unlock card', async () => {
      const response = await request(app)
        .post(`/api/v1/cards/${testCard.card_id}/unlock`)
        .expect(200);

      expect(response.body.is_locked).toBe(false);
      expect(response.body.lock_reason).toBeNull();
    });
  });

  describe('Transaction Authorization', () => {
    test('POST /api/v1/cards/:card_id/authorize should authorize valid transaction', async () => {
      const transactionData = {
        amount: 50.00,
        currency: 'USD',
        merchant_name: 'Test Merchant',
        merchant_category: 'GROCERY',
        transaction_type: 'purchase'
      };

      const response = await request(app)
        .post(`/api/v1/cards/${testCard.card_id}/authorize`)
        .send(transactionData)
        .expect(200);

      expect(response.body.authorized).toBe(true);
      expect(response.body).toHaveProperty('authorization_code');
      expect(response.body).toHaveProperty('transaction_id');
      expect(response.body.decline_reason).toBeNull();
    });

    test('POST /api/v1/cards/:card_id/authorize should decline transaction exceeding limit', async () => {
      const transactionData = {
        amount: 10000.00, // Exceeds transaction limit
        currency: 'USD',
        merchant_name: 'Test Merchant',
        transaction_type: 'purchase'
      };

      const response = await request(app)
        .post(`/api/v1/cards/${testCard.card_id}/authorize`)
        .send(transactionData)
        .expect(402);

      expect(response.body.authorized).toBe(false);
      expect(response.body.decline_reason).toBe('Amount exceeds transaction limit');
    });

    test('GET /api/v1/cards/:card_id/transactions should return card transactions', async () => {
      const response = await request(app)
        .get(`/api/v1/cards/${testCard.card_id}/transactions`)
        .expect(200);

      expect(response.body).toHaveProperty('total');
      expect(response.body).toHaveProperty('transactions');
      expect(Array.isArray(response.body.transactions)).toBe(true);
    });
  });

  describe('Error Handling', () => {
    test('GET /api/v1/cards/nonexistent should return 404', async () => {
      const response = await request(app)
        .get('/api/v1/cards/nonexistent')
        .expect(404);

      expect(response.body.status).toBe(404);
      expect(response.body.title).toBe('Card Not Found');
    });

    test('POST /api/v1/cards with invalid data should return 400', async () => {
      const invalidData = {
        // Missing required fields
        card_type: 'invalid_type'
      };

      const response = await request(app)
        .post('/api/v1/cards')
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