import React, { createContext, useContext, useReducer } from 'react';
import axios from 'axios';

// API Configuration
const API_URLS = {
  ACCOUNTS: process.env.REACT_APP_ACCOUNTS_URL || 'http://localhost:7400/api/v1',
  TRANSACTIONS: process.env.REACT_APP_TRANSACTIONS_URL || 'http://localhost:7401/api/v1',
  PAYMENTS: process.env.REACT_APP_PAYMENTS_URL || 'http://localhost:7402/api/v1',
  CARDS: process.env.REACT_APP_CARDS_URL || 'http://localhost:7403/api/v1',
  LOANS: process.env.REACT_APP_LOANS_URL || 'http://localhost:7404/api/v1'
};

// Demo mode - in production this would use real authentication
const DEMO_TOKEN = 'Bearer demo-token';

// Configure axios defaults
axios.defaults.headers.common['Authorization'] = DEMO_TOKEN;
axios.defaults.timeout = 10000;

// Context
const ApiContext = createContext();

// Reducer for managing API state
const apiReducer = (state, action) => {
  switch (action.type) {
    case 'SET_LOADING':
      return { ...state, loading: { ...state.loading, [action.service]: action.loading } };
    case 'SET_ERROR':
      return { ...state, errors: { ...state.errors, [action.service]: action.error } };
    case 'SET_DATA':
      return { ...state, data: { ...state.data, [action.service]: action.data } };
    case 'CLEAR_ERROR':
      return { ...state, errors: { ...state.errors, [action.service]: null } };
    default:
      return state;
  }
};

// Initial state
const initialState = {
  loading: {},
  errors: {},
  data: {}
};

// Provider component
export const ApiProvider = ({ children }) => {
  const [state, dispatch] = useReducer(apiReducer, initialState);

  // Generic API call function
  const makeApiCall = async (service, endpoint, options = {}) => {
    const serviceKey = service.toLowerCase();
    dispatch({ type: 'SET_LOADING', service: serviceKey, loading: true });
    dispatch({ type: 'CLEAR_ERROR', service: serviceKey });

    try {
      const url = `${API_URLS[service]}${endpoint}`;
      const response = await axios({ url, ...options });
      
      dispatch({ type: 'SET_DATA', service: serviceKey, data: response.data });
      return response.data;
    } catch (error) {
      const errorMessage = error.response?.data?.detail || error.message || 'An error occurred';
      dispatch({ type: 'SET_ERROR', service: serviceKey, error: errorMessage });
      throw error;
    } finally {
      dispatch({ type: 'SET_LOADING', service: serviceKey, loading: false });
    }
  };

  // Accounts API
  const accountsApi = {
    getAccounts: (params = {}) => makeApiCall('ACCOUNTS', '/accounts', { method: 'GET', params }),
    getAccount: (accountId) => makeApiCall('ACCOUNTS', `/accounts/${accountId}`, { method: 'GET' }),
    createAccount: (data) => makeApiCall('ACCOUNTS', '/accounts', { method: 'POST', data }),
    updateAccount: (accountId, data) => makeApiCall('ACCOUNTS', `/accounts/${accountId}`, { method: 'PUT', data }),
    getAccountBalance: (accountId) => makeApiCall('ACCOUNTS', `/accounts/${accountId}/balance`, { method: 'GET' }),
    lockAccount: (accountId, reason) => makeApiCall('ACCOUNTS', `/accounts/${accountId}/lock`, { method: 'POST', data: { reason } }),
    unlockAccount: (accountId) => makeApiCall('ACCOUNTS', `/accounts/${accountId}/unlock`, { method: 'POST' })
  };

  // Transactions API
  const transactionsApi = {
    getTransactions: (params = {}) => makeApiCall('TRANSACTIONS', '/transactions', { method: 'GET', params }),
    getTransaction: (transactionId) => makeApiCall('TRANSACTIONS', `/transactions/${transactionId}`, { method: 'GET' }),
    createTransaction: (data) => makeApiCall('TRANSACTIONS', '/transactions', { method: 'POST', data }),
    getAccountTransactions: (accountId, params = {}) => makeApiCall('TRANSACTIONS', `/accounts/${accountId}/transactions`, { method: 'GET', params }),
    calculateBalance: (accountId) => makeApiCall('TRANSACTIONS', `/accounts/${accountId}/balance`, { method: 'GET' })
  };

  // Payments API
  const paymentsApi = {
    getPayments: (params = {}) => makeApiCall('PAYMENTS', '/payments', { method: 'GET', params }),
    getPayment: (paymentId) => makeApiCall('PAYMENTS', `/payments/${paymentId}`, { method: 'GET' }),
    createPayment: (data) => makeApiCall('PAYMENTS', '/payments', { method: 'POST', data }),
    cancelPayment: (paymentId, reason) => makeApiCall('PAYMENTS', `/payments/${paymentId}/cancel`, { method: 'POST', data: { reason } }),
    refundPayment: (paymentId, data) => makeApiCall('PAYMENTS', `/payments/${paymentId}/refund`, { method: 'POST', data }),
    getPaymentMethods: (params = {}) => makeApiCall('PAYMENTS', '/payment-methods', { method: 'GET', params }),
    addPaymentMethod: (data) => makeApiCall('PAYMENTS', '/payment-methods', { method: 'POST', data }),
    processScheduledPayments: () => makeApiCall('PAYMENTS', '/scheduled-payments/process', { method: 'POST' })
  };

  // Cards API
  const cardsApi = {
    getCards: (params = {}) => makeApiCall('CARDS', '/cards', { method: 'GET', params }),
    getCard: (cardId) => makeApiCall('CARDS', `/cards/${cardId}`, { method: 'GET' }),
    issueCard: (data) => makeApiCall('CARDS', '/cards', { method: 'POST', data }),
    lockCard: (cardId, reason) => makeApiCall('CARDS', `/cards/${cardId}/lock`, { method: 'POST', data: { reason } }),
    unlockCard: (cardId) => makeApiCall('CARDS', `/cards/${cardId}/unlock`, { method: 'POST' }),
    authorizeTransaction: (cardId, data) => makeApiCall('CARDS', `/cards/${cardId}/authorize`, { method: 'POST', data }),
    getCardTransactions: (cardId, params = {}) => makeApiCall('CARDS', `/cards/${cardId}/transactions`, { method: 'GET', params })
  };

  // Loans API
  const loansApi = {
    getLoans: (params = {}) => makeApiCall('LOANS', '/loans', { method: 'GET', params }),
    getLoan: (loanId) => makeApiCall('LOANS', `/loans/${loanId}`, { method: 'GET' }),
    submitApplication: (data) => makeApiCall('LOANS', '/loans/applications', { method: 'POST', data }),
    approveLoan: (loanId, data) => makeApiCall('LOANS', `/loans/${loanId}/approve`, { method: 'POST', data }),
    disburseLoan: (loanId, accountId) => makeApiCall('LOANS', `/loans/${loanId}/disburse?account_id=${accountId}`, { method: 'POST' }),
    makePayment: (loanId, data) => makeApiCall('LOANS', `/loans/${loanId}/payments`, { method: 'POST', data }),
    getPaymentSchedule: (loanId) => makeApiCall('LOANS', `/loans/${loanId}/schedule`, { method: 'GET' }),
    getPaymentHistory: (loanId, params = {}) => makeApiCall('LOANS', `/loans/${loanId}/payments`, { method: 'GET', params }),
    requestModification: (loanId, data) => makeApiCall('LOANS', `/loans/${loanId}/modify`, { method: 'POST', data })
  };

  // Health check for all services
  const healthCheck = async () => {
    const services = Object.keys(API_URLS);
    const healthPromises = services.map(async (service) => {
      try {
        const response = await axios.get(`${API_URLS[service].replace('/api/v1', '')}/health`, { timeout: 5000 });
        return { service: service.toLowerCase(), status: 'healthy', data: response.data };
      } catch (error) {
        return { service: service.toLowerCase(), status: 'unhealthy', error: error.message };
      }
    });

    return Promise.all(healthPromises);
  };

  const value = {
    // State
    loading: state.loading,
    errors: state.errors,
    data: state.data,
    
    // APIs
    accountsApi,
    transactionsApi,
    paymentsApi,
    cardsApi,
    loansApi,
    
    // Utils
    healthCheck,
    clearError: (service) => dispatch({ type: 'CLEAR_ERROR', service })
  };

  return <ApiContext.Provider value={value}>{children}</ApiContext.Provider>;
};

// Hook to use the API context
export const useApi = () => {
  const context = useContext(ApiContext);
  if (!context) {
    throw new Error('useApi must be used within an ApiProvider');
  }
  return context;
};