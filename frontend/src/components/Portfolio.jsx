import { useState, useEffect } from 'react';
import { Trash2, Edit2 } from 'lucide-react';

const Portfolio = () => {
  const [portfolio, setPortfolio] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editingTicker, setEditingTicker] = useState(null);
  const [formData, setFormData] = useState({ quantity: '', avg_cost: '' });

  const fetchPortfolio = async () => {
    try {
      const response = await fetch('http://localhost:8000/portfolio');
      const data = await response.json();
      setPortfolio(data.portfolio || []);
    } catch (error) {
      console.error('Error fetching portfolio:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPortfolio();
  }, []);

  const handleRemove = async (ticker) => {
    try {
      await fetch(`http://localhost:8000/portfolio/remove/${ticker}`, { method: 'DELETE' });
      fetchPortfolio();
    } catch (error) {
      console.error('Error removing from portfolio:', error);
    }
  };

  const handleUpdate = async (ticker) => {
    if (!formData.quantity || !formData.avg_cost) return;
    try {
      await fetch('http://localhost:8000/portfolio/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ticker,
          quantity: parseFloat(formData.quantity),
          avg_cost: parseFloat(formData.avg_cost)
        })
      });
      setEditingTicker(null);
      fetchPortfolio();
    } catch (error) {
      console.error('Error updating portfolio:', error);
    }
  };

  const calculateTotal = (quantity, avgCost) => (quantity * avgCost).toFixed(2);

  if (loading) return <div className="glass-panel">Loading portfolio...</div>;

  const totalInvested = portfolio.reduce((sum, item) => sum + (item.quantity * item.avg_cost), 0);

  return (
    <div className="glass-panel portfolio-container">
      <h2>💼 My Portfolio</h2>
      {portfolio.length === 0 ? (
        <p className="empty-state">Your portfolio is empty. Start adding stocks!</p>
      ) : (
        <>
          <div className="portfolio-summary">
            <h3>Total Invested: ₹{totalInvested.toFixed(2)}</h3>
          </div>
          <div className="portfolio-table">
            <table>
              <thead>
                <tr>
                  <th>Ticker</th>
                  <th>Quantity</th>
                  <th>Avg Cost</th>
                  <th>Total Value</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {portfolio.map((item) => (
                  <tr key={item.ticker}>
                    <td className="ticker-cell">{item.ticker}</td>
                    <td>
                      {editingTicker === item.ticker ? (
                        <input 
                          type="number" 
                          value={formData.quantity}
                          onChange={(e) => setFormData({...formData, quantity: e.target.value})}
                          placeholder="Qty"
                        />
                      ) : item.quantity}
                    </td>
                    <td>
                      {editingTicker === item.ticker ? (
                        <input 
                          type="number" 
                          value={formData.avg_cost}
                          onChange={(e) => setFormData({...formData, avg_cost: e.target.value})}
                          placeholder="Cost"
                        />
                      ) : `₹${item.avg_cost.toFixed(2)}`}
                    </td>
                    <td>₹{calculateTotal(item.quantity, item.avg_cost)}</td>
                    <td className="actions-cell">
                      {editingTicker === item.ticker ? (
                        <>
                          <button className="btn-save" onClick={() => handleUpdate(item.ticker)}>Save</button>
                          <button className="btn-cancel" onClick={() => setEditingTicker(null)}>Cancel</button>
                        </>
                      ) : (
                        <>
                          <button className="btn-edit" onClick={() => {
                            setEditingTicker(item.ticker);
                            setFormData({ quantity: item.quantity, avg_cost: item.avg_cost });
                          }}>
                            <Edit2 size={16} />
                          </button>
                          <button className="btn-remove" onClick={() => handleRemove(item.ticker)}>
                            <Trash2 size={16} />
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};

export default Portfolio;
