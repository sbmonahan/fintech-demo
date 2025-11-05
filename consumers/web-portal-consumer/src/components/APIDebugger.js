import React, { useState, useEffect } from 'react';

const APIDebugger = () => {
  const [apiStatus, setApiStatus] = useState({});
  const [accountsData, setAccountsData] = useState(null);
  const [error, setError] = useState(null);

  const API_URLS = {
    ACCOUNTS: 'http://localhost:7400/api/v1',
    TRANSACTIONS: 'http://localhost:7401/api/v1',
    PAYMENTS: 'http://localhost:7402/api/v1',
    CARDS: 'http://localhost:7403/api/v1',
    LOANS: 'http://localhost:7404/api/v1'
  };

  const testAPI = async (name, url) => {
    try {
      const response = await fetch(`${url.replace('/api/v1', '')}/health`, {
        method: 'GET',
        headers: {
          'Authorization': 'Bearer demo-token',
          'Content-Type': 'application/json'
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        return { status: 'healthy', data };
      } else {
        return { status: 'error', error: `HTTP ${response.status}` };
      }
    } catch (err) {
      return { status: 'error', error: err.message };
    }
  };

  const testAccountsData = async () => {
    try {
      const response = await fetch(`${API_URLS.ACCOUNTS}/accounts`, {
        method: 'GET',
        headers: {
          'Authorization': 'Bearer demo-token',
          'Content-Type': 'application/json'
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        setAccountsData(data);
      } else {
        setError(`Failed to fetch accounts: HTTP ${response.status}`);
      }
    } catch (err) {
      setError(`Error fetching accounts: ${err.message}`);
    }
  };

  useEffect(() => {
    const testAllAPIs = async () => {
      const results = {};
      for (const [name, url] of Object.entries(API_URLS)) {
        results[name] = await testAPI(name, url);
      }
      setApiStatus(results);
      
      // Test accounts data
      await testAccountsData();
    };

    testAllAPIs();
  }, []);

  return (
    <div style={{ padding: '20px', fontFamily: 'Arial, sans-serif' }}>
      <h1>🔧 API Debug Panel</h1>
      
      <div style={{ marginBottom: '30px' }}>
        <h2>API Health Status</h2>
        {Object.entries(apiStatus).map(([name, result]) => (
          <div key={name} style={{ 
            margin: '10px 0', 
            padding: '10px', 
            backgroundColor: result.status === 'healthy' ? '#d4edda' : '#f8d7da',
            border: `1px solid ${result.status === 'healthy' ? '#c3e6cb' : '#f5c6cb'}`,
            borderRadius: '4px'
          }}>
            <strong>{name}:</strong> 
            {result.status === 'healthy' ? (
              <span style={{ color: 'green' }}>
                ✅ Healthy (uptime: {result.data?.uptime}s)
              </span>
            ) : (
              <span style={{ color: 'red' }}>
                ❌ Error: {result.error}
              </span>
            )}
          </div>
        ))}
      </div>

      <div style={{ marginBottom: '30px' }}>
        <h2>Sample Data Test</h2>
        {error && (
          <div style={{ 
            padding: '10px', 
            backgroundColor: '#f8d7da', 
            border: '1px solid #f5c6cb',
            borderRadius: '4px',
            color: 'red'
          }}>
            {error}
          </div>
        )}
        
        {accountsData && (
          <div style={{ 
            padding: '10px', 
            backgroundColor: '#d4edda', 
            border: '1px solid #c3e6cb',
            borderRadius: '4px'
          }}>
            <h3>Accounts Data (showing {accountsData.total} accounts)</h3>
            <pre style={{ fontSize: '12px', overflow: 'auto', maxHeight: '300px' }}>
              {JSON.stringify(accountsData, null, 2)}
            </pre>
          </div>
        )}
      </div>

      <div>
        <button 
          onClick={() => window.location.reload()} 
          style={{
            padding: '10px 20px',
            backgroundColor: '#007bff',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer'
          }}
        >
          🔄 Refresh Tests
        </button>
      </div>
    </div>
  );
};

export default APIDebugger;