import React, { useState, useEffect } from 'react';
import { useApi } from '../context/ApiContext';

const Loans = () => {
  const { loansApi, loading, errors } = useApi();
  const [loans, setLoans] = useState([]);

  useEffect(() => {
    fetchLoans();
  }, []);

  const fetchLoans = async () => {
    try {
      const response = await loansApi.getLoans({ limit: 50 });
      setLoans(response.loans || []);
    } catch (error) {
      console.error('Failed to fetch loans:', error);
    }
  };

  if (loading.loans) {
    return <div className="loading">Loading loans...</div>;
  }

  return (
    <div>
      <h1>Loans Management</h1>

      {errors.loans && (
        <div className="error">
          Error loading loans: {errors.loans}
        </div>
      )}

      {loans.length === 0 ? (
        <div className="card">
          <p>No loans found.</p>
        </div>
      ) : (
        loans.map((loan) => (
          <div key={loan.loan_id} className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
              <h3>Loan {loan.loan_id}</h3>
              <span className={`status-badge status-${loan.status}`}>
                {loan.status}
              </span>
            </div>
            
            <div className="grid grid-3">
              <div>
                <strong>Type:</strong> {loan.loan_type}
              </div>
              <div>
                <strong>Amount:</strong> ${loan.requested_amount?.toLocaleString() || loan.approved_amount?.toLocaleString()}
              </div>
              <div>
                <strong>Term:</strong> {loan.term_months || loan.approved_term_months} months
              </div>
            </div>

            <p><strong>Purpose:</strong> {loan.purpose}</p>

            {loan.status === 'active' && loan.monthly_payment && (
              <div style={{ marginTop: '15px', padding: '15px', background: '#f8f9fa', borderRadius: '4px' }}>
                <strong>Monthly Payment:</strong> ${loan.monthly_payment.toLocaleString()}
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
};

export default Loans;