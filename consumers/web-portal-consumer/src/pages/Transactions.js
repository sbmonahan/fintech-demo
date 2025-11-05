import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import { useApi } from '../context/ApiContext';

const TransactionsContainer = styled.div`
  display: flex;
  flex-direction: column;
  gap: 20px;
`;

const FilterContainer = styled.div`
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
  align-items: end;
`;

const TransactionCard = styled.div`
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  border-left: 4px solid ${props => props.type === 'credit' ? '#27ae60' : '#e74c3c'};
`;

const TransactionHeader = styled.div`
  display: flex;
  justify-content: between;
  align-items: center;
  margin-bottom: 10px;
`;

const Amount = styled.div`
  font-size: 1.3rem;
  font-weight: bold;
  color: ${props => props.type === 'credit' ? '#27ae60' : '#e74c3c'};
`;

const TransactionDetails = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  margin-top: 15px;
`;

const DetailItem = styled.div`
  display: flex;
  flex-direction: column;
  gap: 3px;
`;

const DetailLabel = styled.span`
  font-size: 0.8rem;
  color: #7f8c8d;
  text-transform: uppercase;
`;

const DetailValue = styled.span`
  font-weight: 500;
  color: #2c3e50;
`;

const Transactions = () => {
  const { transactionsApi, accountsApi, loading, errors } = useApi();
  const [transactions, setTransactions] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [filters, setFilters] = useState({
    account_id: '',
    transaction_type: '',
    from_date: '',
    to_date: '',
    limit: 20
  });
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [formData, setFormData] = useState({
    account_id: '',
    transaction_type: 'credit',
    amount: '',
    currency: 'USD',
    description: '',
    reference: ''
  });

  useEffect(() => {
    fetchTransactions();
    fetchAccounts();
  }, []);

  useEffect(() => {
    fetchTransactions();
  }, [filters]);

  const fetchTransactions = async () => {
    try {
      const cleanFilters = Object.fromEntries(
        Object.entries(filters).filter(([_, value]) => value !== '')
      );
      const response = await transactionsApi.getTransactions(cleanFilters);
      setTransactions(response.transactions || []);
    } catch (error) {
      console.error('Failed to fetch transactions:', error);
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

  const handleCreateTransaction = async (e) => {
    e.preventDefault();
    try {
      await transactionsApi.createTransaction({
        ...formData,
        amount: parseFloat(formData.amount)
      });
      setShowCreateModal(false);
      setFormData({
        account_id: '',
        transaction_type: 'credit',
        amount: '',
        currency: 'USD',
        description: '',
        reference: ''
      });
      fetchTransactions();
    } catch (error) {
      console.error('Failed to create transaction:', error);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString() + ' ' + new Date(dateString).toLocaleTimeString();
  };

  if (loading.transactions) {
    return <div className="loading">Loading transactions...</div>;
  }

  return (
    <TransactionsContainer>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <h1>Transactions</h1>
        <button className="btn" onClick={() => setShowCreateModal(true)}>
          Create Transaction
        </button>
      </div>

      {/* Filters */}
      <FilterContainer>
        <div className="form-group">
          <label>Account</label>
          <select
            className="form-control"
            value={filters.account_id}
            onChange={(e) => setFilters({ ...filters, account_id: e.target.value })}
          >
            <option value="">All Accounts</option>
            {accounts.map(account => (
              <option key={account.account_id} value={account.account_id}>
                {account.account_number} ({account.account_type})
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label>Type</label>
          <select
            className="form-control"
            value={filters.transaction_type}
            onChange={(e) => setFilters({ ...filters, transaction_type: e.target.value })}
          >
            <option value="">All Types</option>
            <option value="credit">Credit</option>
            <option value="debit">Debit</option>
          </select>
        </div>

        <div className="form-group">
          <label>From Date</label>
          <input
            type="date"
            className="form-control"
            value={filters.from_date}
            onChange={(e) => setFilters({ ...filters, from_date: e.target.value })}
          />
        </div>

        <div className="form-group">
          <label>To Date</label>
          <input
            type="date"
            className="form-control"
            value={filters.to_date}
            onChange={(e) => setFilters({ ...filters, to_date: e.target.value })}
          />
        </div>

        <div className="form-group">
          <button className="btn btn-secondary" onClick={() => setFilters({
            account_id: '',
            transaction_type: '',
            from_date: '',
            to_date: '',
            limit: 20
          })}>
            Clear Filters
          </button>
        </div>
      </FilterContainer>

      {errors.transactions && (
        <div className="error">
          Error loading transactions: {errors.transactions}
        </div>
      )}

      {/* Transaction List */}
      {transactions.length === 0 ? (
        <div className="card">
          <p>No transactions found.</p>
        </div>
      ) : (
        transactions.map((transaction) => (
          <TransactionCard key={transaction.transaction_id} type={transaction.transaction_type}>
            <TransactionHeader>
              <div>
                <h3 style={{ margin: 0, color: '#2c3e50' }}>
                  Transaction {transaction.transaction_id}
                </h3>
                <div style={{ color: '#7f8c8d', fontSize: '0.9rem', marginTop: '5px' }}>
                  {formatDate(transaction.created_at)}
                </div>
              </div>
              <Amount type={transaction.transaction_type}>
                {transaction.transaction_type === 'credit' ? '+' : '-'}
                ${transaction.amount.toLocaleString()}
              </Amount>
            </TransactionHeader>

            <div style={{ marginBottom: '15px', fontSize: '1rem' }}>
              {transaction.description}
            </div>

            <TransactionDetails>
              <DetailItem>
                <DetailLabel>Account ID</DetailLabel>
                <DetailValue>{transaction.account_id}</DetailValue>
              </DetailItem>
              <DetailItem>
                <DetailLabel>Type</DetailLabel>
                <DetailValue>
                  <span className={`status-badge ${transaction.transaction_type === 'credit' ? 'status-completed' : 'status-failed'}`}>
                    {transaction.transaction_type}
                  </span>
                </DetailValue>
              </DetailItem>
              <DetailItem>
                <DetailLabel>Status</DetailLabel>
                <DetailValue>
                  <span className={`status-badge status-${transaction.status}`}>
                    {transaction.status}
                  </span>
                </DetailValue>
              </DetailItem>
              <DetailItem>
                <DetailLabel>Currency</DetailLabel>
                <DetailValue>{transaction.currency}</DetailValue>
              </DetailItem>
              {transaction.reference && (
                <DetailItem>
                  <DetailLabel>Reference</DetailLabel>
                  <DetailValue>{transaction.reference}</DetailValue>
                </DetailItem>
              )}
              {transaction.category && (
                <DetailItem>
                  <DetailLabel>Category</DetailLabel>
                  <DetailValue>{transaction.category}</DetailValue>
                </DetailItem>
              )}
            </TransactionDetails>
          </TransactionCard>
        ))
      )}

      {/* Create Transaction Modal */}
      {showCreateModal && (
        <div className="modal" onClick={() => setShowCreateModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <h2>Create New Transaction</h2>
            <form onSubmit={handleCreateTransaction}>
              <div className="form-group">
                <label>Account</label>
                <select
                  className="form-control"
                  value={formData.account_id}
                  onChange={(e) => setFormData({ ...formData, account_id: e.target.value })}
                  required
                >
                  <option value="">Select Account</option>
                  {accounts.map(account => (
                    <option key={account.account_id} value={account.account_id}>
                      {account.account_number} ({account.account_type})
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-2">
                <div className="form-group">
                  <label>Transaction Type</label>
                  <select
                    className="form-control"
                    value={formData.transaction_type}
                    onChange={(e) => setFormData({ ...formData, transaction_type: e.target.value })}
                  >
                    <option value="credit">Credit</option>
                    <option value="debit">Debit</option>
                  </select>
                </div>

                <div className="form-group">
                  <label>Amount</label>
                  <input
                    type="number"
                    step="0.01"
                    className="form-control"
                    value={formData.amount}
                    onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Description</label>
                <input
                  type="text"
                  className="form-control"
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  required
                />
              </div>

              <div className="form-group">
                <label>Reference (Optional)</label>
                <input
                  type="text"
                  className="form-control"
                  value={formData.reference}
                  onChange={(e) => setFormData({ ...formData, reference: e.target.value })}
                />
              </div>

              <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '20px' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn">
                  Create Transaction
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </TransactionsContainer>
  );
};

export default Transactions;