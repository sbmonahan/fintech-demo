import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { useApi } from '../context/ApiContext';

const DashboardContainer = styled.div`
  display: flex;
  flex-direction: column;
  gap: 20px;
`;

const StatsGrid = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
`;

const StatCard = styled.div`
  background: white;
  padding: 25px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  text-align: center;
`;

const StatValue = styled.div`
  font-size: 2rem;
  font-weight: bold;
  color: #2c3e50;
  margin-bottom: 5px;
`;

const StatLabel = styled.div`
  color: #7f8c8d;
  font-size: 0.9rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
`;

const ChartContainer = styled.div`
  background: white;
  padding: 25px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  margin-bottom: 20px;
`;

const ChartTitle = styled.h3`
  margin: 0 0 20px 0;
  color: #2c3e50;
`;

const ServiceStatus = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
`;

const ServiceCard = styled.div`
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  border-left: 4px solid ${props => props.healthy ? '#27ae60' : '#e74c3c'};
`;

const ServiceName = styled.div`
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 5px;
  text-transform: uppercase;
`;

const ServiceStatusText = styled.div`
  color: ${props => props.healthy ? '#27ae60' : '#e74c3c'};
  font-size: 0.9rem;
  font-weight: 500;
`;

const COLORS = ['#3498db', '#e74c3c', '#f39c12', '#27ae60', '#9b59b6'];

const Dashboard = () => {
  const { accountsApi, transactionsApi, paymentsApi, cardsApi, loansApi, healthCheck, loading, errors } = useApi();
  const [dashboardData, setDashboardData] = useState({
    accounts: [],
    transactions: [],
    payments: [],
    cards: [],
    loans: [],
    healthStatus: []
  });

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        // Fetch data from all services
        const [accounts, transactions, payments, cards, loans, health] = await Promise.allSettled([
          accountsApi.getAccounts({ limit: 100 }),
          transactionsApi.getTransactions({ limit: 100 }),
          paymentsApi.getPayments({ limit: 100 }),
          cardsApi.getCards({ limit: 100 }),
          loansApi.getLoans({ limit: 100 }),
          healthCheck()
        ]);

        setDashboardData({
          accounts: accounts.status === 'fulfilled' ? accounts.value.accounts || [] : [],
          transactions: transactions.status === 'fulfilled' ? transactions.value.transactions || [] : [],
          payments: payments.status === 'fulfilled' ? payments.value.payments || [] : [],
          cards: cards.status === 'fulfilled' ? cards.value.cards || [] : [],
          loans: loans.status === 'fulfilled' ? loans.value.loans || [] : [],
          healthStatus: health.status === 'fulfilled' ? health.value : []
        });
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      }
    };

    fetchDashboardData();
  }, [accountsApi, transactionsApi, paymentsApi, cardsApi, loansApi, healthCheck]);

  // Calculate statistics
  const totalAccounts = dashboardData.accounts.length;
  const totalTransactions = dashboardData.transactions.length;
  const totalPayments = dashboardData.payments.length;
  const totalCards = dashboardData.cards.length;
  const totalLoans = dashboardData.loans.length;

  const totalAccountBalance = dashboardData.accounts.reduce((sum, account) => sum + (account.balance || 0), 0);

  // Prepare chart data
  const transactionChartData = dashboardData.transactions
    .slice(-7)
    .map((transaction, index) => ({
      name: `Day ${index + 1}`,
      amount: transaction.amount
    }));

  const accountTypeData = dashboardData.accounts.reduce((acc, account) => {
    const type = account.account_type || 'checking';
    acc[type] = (acc[type] || 0) + 1;
    return acc;
  }, {});

  const pieData = Object.entries(accountTypeData).map(([type, count]) => ({
    name: type.charAt(0).toUpperCase() + type.slice(1),
    value: count
  }));

  if (loading.accounts || loading.transactions || loading.payments || loading.cards || loading.loans) {
    return <div className="loading">Loading dashboard data...</div>;
  }

  return (
    <DashboardContainer>
      <h1>Dashboard Overview</h1>
      
      {/* Statistics Cards */}
      <StatsGrid>
        <StatCard>
          <StatValue>{totalAccounts}</StatValue>
          <StatLabel>Total Accounts</StatLabel>
        </StatCard>
        <StatCard>
          <StatValue>${totalAccountBalance.toLocaleString()}</StatValue>
          <StatLabel>Total Balance</StatLabel>
        </StatCard>
        <StatCard>
          <StatValue>{totalTransactions}</StatValue>
          <StatLabel>Transactions</StatLabel>
        </StatCard>
        <StatCard>
          <StatValue>{totalPayments}</StatValue>
          <StatLabel>Payments</StatLabel>
        </StatCard>
        <StatCard>
          <StatValue>{totalCards}</StatValue>
          <StatLabel>Active Cards</StatLabel>
        </StatCard>
        <StatCard>
          <StatValue>{totalLoans}</StatValue>
          <StatLabel>Loans</StatLabel>
        </StatCard>
      </StatsGrid>

      {/* Charts */}
      <div className="grid grid-2">
        <ChartContainer>
          <ChartTitle>Recent Transaction Amounts</ChartTitle>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={transactionChartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip formatter={(value) => [`$${value}`, 'Amount']} />
              <Bar dataKey="amount" fill="#3498db" />
            </BarChart>
          </ResponsiveContainer>
        </ChartContainer>

        <ChartContainer>
          <ChartTitle>Account Types Distribution</ChartTitle>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </ChartContainer>
      </div>

      {/* Service Health Status */}
      <ChartContainer>
        <ChartTitle>Service Health Status</ChartTitle>
        <ServiceStatus>
          {dashboardData.healthStatus.map((service) => (
            <ServiceCard key={service.service} healthy={service.status === 'healthy'}>
              <ServiceName>{service.service}</ServiceName>
              <ServiceStatusText healthy={service.status === 'healthy'}>
                {service.status === 'healthy' ? 'Online' : 'Offline'}
              </ServiceStatusText>
              {service.data?.uptime && (
                <div style={{ fontSize: '0.8rem', color: '#7f8c8d', marginTop: '5px' }}>
                  Uptime: {service.data.uptime}s
                </div>
              )}
            </ServiceCard>
          ))}
        </ServiceStatus>
      </ChartContainer>
    </DashboardContainer>
  );
};

export default Dashboard;