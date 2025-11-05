import React, { useState, useEffect } from 'react';
import { useApi } from '../context/ApiContext';

const Cards = () => {
  const { cardsApi, accountsApi, loading, errors } = useApi();
  const [cards, setCards] = useState([]);
  const [accounts, setAccounts] = useState([]);

  useEffect(() => {
    fetchCards();
    fetchAccounts();
  }, []);

  const fetchCards = async () => {
    try {
      const response = await cardsApi.getCards({ limit: 50 });
      setCards(response.cards || []);
    } catch (error) {
      console.error('Failed to fetch cards:', error);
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

  if (loading.cards) {
    return <div className="loading">Loading cards...</div>;
  }

  return (
    <div>
      <h1>Cards Management</h1>

      {errors.cards && (
        <div className="error">
          Error loading cards: {errors.cards}
        </div>
      )}

      {cards.length === 0 ? (
        <div className="card">
          <p>No cards found.</p>
        </div>
      ) : (
        cards.map((card) => (
          <div key={card.card_id} className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
              <h3>{card.card_number}</h3>
              <span className={`status-badge ${card.is_locked ? 'status-failed' : 'status-active'}`}>
                {card.is_locked ? 'Locked' : 'Active'}
              </span>
            </div>
            
            <div className="grid grid-3">
              <div>
                <strong>Cardholder:</strong> {card.cardholder_name}
              </div>
              <div>
                <strong>Type:</strong> {card.card_type}
              </div>
              <div>
                <strong>Expires:</strong> {card.expiry_month}/{card.expiry_year}
              </div>
            </div>

            <div style={{ marginTop: '15px' }}>
              {card.is_locked ? (
                <button 
                  className="btn btn-success" 
                  onClick={() => cardsApi.unlockCard(card.card_id)}
                >
                  Unlock Card
                </button>
              ) : (
                <button 
                  className="btn btn-danger" 
                  onClick={() => cardsApi.lockCard(card.card_id, 'User requested lock')}
                >
                  Lock Card
                </button>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  );
};

export default Cards;