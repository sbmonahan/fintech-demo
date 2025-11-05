import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import { useApi } from '../context/ApiContext';

const AccountsContainer = styled.div`
  display: flex;
  flex-direction: column;
  gap: 20px;
`;

const AccountCard = styled.div`
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  border-left: 4px solid ${props => props.locked ? '#e74c3c' : '#27ae60'};
`;

const AccountHeader = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
`;

const AccountNumber = styled.h3`
  margin: 0;
  color: #2c3e50;
`;

const Balance = styled.div`
  font-size: 1.5rem;
  font-weight: bold;
  color: ${props => props.negative ? '#e74c3c' : '#27ae60'};
`;

const AccountInfo = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
  margin-bottom: 15px;
`;

const InfoItem = styled.div`
  display: flex;
  flex-direction: column;
  gap: 5px;
`;

const InfoLabel = styled.span`
  font-size: 0.8rem;
  color: #7f8c8d;
  text-transform: uppercase;
  letter-spacing: 0.5px;
`;

const InfoValue = styled.span`
  font-weight: 500;
  color: #2c3e50;
`;

const ActionsContainer = styled.div`
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
`;

const Modal = styled.div`
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
`;

const ModalContent = styled.div`
  background: white;
  padding: 30px;
  border-radius: 8px;
  width: 100%;
  max-width: 500px;
  max-height: 80vh;
  overflow-y: auto;
`;

const FormRow = styled.div`
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
`;

const Accounts = () => {
  const { accountsApi, loading, errors } = useApi();
  const [accounts, setAccounts] = useState([]);
  const [selectedAccount, setSelectedAccount] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showBalanceModal, setShowBalanceModal] = useState(false);
  const [formData, setFormData] = useState({
    customer_id: 'cust_demo123',
    account_type: 'checking',
    initial_balance: 0,
    currency: 'USD'
  });
  const [balanceData, setBalanceData] = useState(null);

  useEffect(() => {
    fetchAccounts();
  }, []);

  const fetchAccounts = async () => {
    try {
      const response = await accountsApi.getAccounts({ limit: 50 });
      setAccounts(response.accounts || []);
    } catch (error) {
      console.error('Failed to fetch accounts:', error);
    }
  };

  const handleCreateAccount = async (e) => {
    e.preventDefault();
    try {
      await accountsApi.createAccount(formData);
      setShowCreateModal(false);
      setFormData({
        customer_id: 'cust_demo123',
        account_type: 'checking',
        initial_balance: 0,
        currency: 'USD'
      });
      fetchAccounts();
    } catch (error) {
      console.error('Failed to create account:', error);
    }
  };

  const handleLockAccount = async (accountId, reason) => {
    try {
      await accountsApi.lockAccount(accountId, reason || 'Manual lock');
      fetchAccounts();
    } catch (error) {
      console.error('Failed to lock account:', error);
    }
  };

  const handleUnlockAccount = async (accountId) => {
    try {
      await accountsApi.unlockAccount(accountId);
      fetchAccounts();
    } catch (error) {
      console.error('Failed to unlock account:', error);
    }
  };

  const showAccountBalance = async (account) => {
    try {
      const balance = await accountsApi.getAccountBalance(account.account_id);
      setBalanceData({ ...balance, account });
      setShowBalanceModal(true);
    } catch (error) {
      console.error('Failed to get account balance:', error);
    }
  };

  if (loading.accounts) {
    return <div className="loading">Loading accounts...</div>;
  }

  return (
    <AccountsContainer>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <h1>Accounts Management</h1>
        <button className="btn" onClick={() => setShowCreateModal(true)}>
          Create New Account
        </button>
      </div>

      {errors.accounts && (
        <div className="error">
          Error loading accounts: {errors.accounts}
        </div>
      )}

      {accounts.length === 0 ? (
        <div className="card">
          <p>No accounts found. Create your first account to get started.</p>
        </div>
      ) : (
        accounts.map((account) => (
          <AccountCard key={account.account_id} locked={account.is_locked}>
            <AccountHeader>
              <AccountNumber>{account.account_number}</AccountNumber>
              <Balance negative={account.balance < 0}>
                ${account.balance?.toLocaleString() || '0.00'}
              </Balance>
            </AccountHeader>
            
            <AccountInfo>
              <InfoItem>
                <InfoLabel>Account ID</InfoLabel>
                <InfoValue>{account.account_id}</InfoValue>
              </InfoItem>
              <InfoItem>
                <InfoLabel>Type</InfoLabel>
                <InfoValue>{account.account_type}</InfoValue>
              </InfoItem>
              <InfoItem>
                <InfoLabel>Status</InfoLabel>
                <InfoValue>
                  <span className={`status-badge ${account.is_locked ? 'status-failed' : 'status-active'}`}>
                    {account.is_locked ? 'Locked' : 'Active'}
                  </span>
                </InfoValue>
              </InfoItem>
              <InfoItem>
                <InfoLabel>Customer</InfoLabel>
                <InfoValue>{account.customer_id}</InfoValue>
              </InfoItem>
              <InfoItem>
                <InfoLabel>Created</InfoLabel>
                <InfoValue>{new Date(account.created_at).toLocaleDateString()}</InfoValue>
              </InfoItem>
              <InfoItem>
                <InfoLabel>Currency</InfoLabel>
                <InfoValue>{account.currency}</InfoValue>
              </InfoItem>
            </AccountInfo>

            <ActionsContainer>
              <button 
                className="btn btn-secondary" 
                onClick={() => showAccountBalance(account)}
              >
                View Balance Details
              </button>
              {account.is_locked ? (
                <button 
                  className="btn btn-success" 
                  onClick={() => handleUnlockAccount(account.account_id)}
                >
                  Unlock Account
                </button>
              ) : (
                <button 
                  className="btn btn-danger" 
                  onClick={() => handleLockAccount(account.account_id)}
                >
                  Lock Account
                </button>
              )}
            </ActionsContainer>
          </AccountCard>
        ))
      )}

      {/* Create Account Modal */}
      {showCreateModal && (
        <Modal onClick={() => setShowCreateModal(false)}>
          <ModalContent onClick={(e) => e.stopPropagation()}>
            <h2>Create New Account</h2>
            <form onSubmit={handleCreateAccount}>
              <div className="form-group">
                <label>Customer ID</label>
                <input
                  type="text"
                  className="form-control"
                  value={formData.customer_id}
                  onChange={(e) => setFormData({ ...formData, customer_id: e.target.value })}
                  required
                />
              </div>
              
              <FormRow>
                <div className="form-group">
                  <label>Account Type</label>
                  <select
                    className="form-control"
                    value={formData.account_type}
                    onChange={(e) => setFormData({ ...formData, account_type: e.target.value })}
                  >
                    <option value="checking">Checking</option>
                    <option value="savings">Savings</option>
                    <option value="business">Business</option>
                    <option value="investment">Investment</option>
                  </select>
                </div>
                
                <div className="form-group">
                  <label>Currency</label>
                  <select
                    className="form-control"
                    value={formData.currency}
                    onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
                  >
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                  </select>
                </div>
              </FormRow>
              
              <div className="form-group">
                <label>Initial Balance</label>
                <input
                  type="number"
                  step="0.01"
                  className="form-control"
                  value={formData.initial_balance}
                  onChange={(e) => setFormData({ ...formData, initial_balance: parseFloat(e.target.value) })}
                />
              </div>
              
              <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '20px' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn">
                  Create Account
                </button>
              </div>
            </form>
          </ModalContent>
        </Modal>
      )}

      {/* Balance Details Modal */}
      {showBalanceModal && balanceData && (
        <Modal onClick={() => setShowBalanceModal(false)}>
          <ModalContent onClick={(e) => e.stopPropagation()}>
            <h2>Balance Details</h2>
            <div className="card">
              <h3>{balanceData.account.account_number}</h3>
              <div style={{ fontSize: '1.5rem', marginBottom: '20px' }}>
                Current Balance: <strong>${balanceData.current_balance?.toLocaleString()}</strong>
              </div>
              
              <div className="grid grid-2">
                <InfoItem>
                  <InfoLabel>Available Balance</InfoLabel>
                  <InfoValue>${balanceData.available_balance?.toLocaleString()}</InfoValue>
                </InfoItem>
                <InfoItem>
                  <InfoLabel>Pending Credits</InfoLabel>
                  <InfoValue>${balanceData.pending_credits?.toLocaleString()}</InfoValue>
                </InfoItem>
                <InfoItem>
                  <InfoLabel>Pending Debits</InfoLabel>
                  <InfoValue>${balanceData.pending_debits?.toLocaleString()}</InfoValue>
                </InfoItem>
                <InfoItem>
                  <InfoLabel>Last Updated</InfoLabel>
                  <InfoValue>{new Date(balanceData.last_updated).toLocaleString()}</InfoValue>
                </InfoItem>
              </div>
            </div>
            
            <div style={{ textAlign: 'center', marginTop: '20px' }}>
              <button className="btn" onClick={() => setShowBalanceModal(false)}>
                Close
              </button>
            </div>
          </ModalContent>
        </Modal>
      )}
    </AccountsContainer>
  );
};

export default Accounts;