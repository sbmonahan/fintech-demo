import React, { useState, useEffect } from 'react';
import { useApi } from '../context/ApiContext';

const Payments = () => {
  const { paymentsApi, accountsApi, loading, errors } = useApi();
  const [payments, setPayments] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [showCreateModal, setShowCreateModal] = useState(false);

  useEffect(() => {
    fetchPayments();
    fetchAccounts();
  }, []);

  const fetchPayments = async () => {
    try {
      const response = await paymentsApi.getPayments({ limit: 50 });
      setPayments(response.payments || []);
    } catch (error) {
      console.error('Failed to fetch payments:', error);
    }
  };

  const fetchAccounts = async () => {
    try {
      const response = await accountsApi.getAccounts({ limit: 100 });
      setAccounts(response.accounts || []);
    } catch (error) {
      console.error('Failed to fetch accounts:', error);
    }
  };

  if (loading.payments) {
    return <div className="loading">Loading payments...</div>;
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <h1>Payments</h1>
        <button className="btn" onClick={() => setShowCreateModal(true)}>
          Create Payment
        </button>
      </div>

      {errors.payments && (
        <div className="error">
          Error loading payments: {errors.payments}
        </div>
      )}

      {payments.length === 0 ? (
        <div className="card">
          <p>No payments found.</p>
        </div>
      ) : (
        payments.map((payment) => (
          <div key={payment.payment_id} className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
              <h3>{payment.payment_id}</h3>
              <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#2c3e50' }}>
                ${payment.amount.toLocaleString()}
              </div>
            </div>
            
            <p>{payment.description}</p>
            
            <div className="grid grid-3">
              <div>
                <strong>Type:</strong> {payment.payment_type}
              </div>
              <div>
                <strong>Status:</strong>{' '}
                <span className={`status-badge status-${payment.status}`}>
                  {payment.status}
                </span>
              </div>
              <div>
                <strong>Created:</strong> {new Date(payment.created_at).toLocaleDateString()}
              </div>
            </div>

            {payment.status === 'pending' && (
              <div style={{ marginTop: '15px' }}>
                <button 
                  className="btn btn-danger" 
                  onClick={() => paymentsApi.cancelPayment(payment.payment_id, 'User requested cancellation')}
                >
                  Cancel Payment
                </button>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
};

export default Payments;