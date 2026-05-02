import { useState, useEffect } from 'react';
import { Trash2, Edit2 } from 'lucide-react';
import { API_BASE_URL } from '../config';

const Portfolio = () => {
  const [portfolio, setPortfolio] = useState([]);
  const [valuation, setValuation] = useState({});
  const [loading, setLoading] = useState(true);
  const [editingTicker, setEditingTicker] = useState(null);
  const [formData, setFormData] = useState({ quantity: '', avg_cost: '' });

  const fetchPortfolio = async () => {
    try {
      const [portRes, valRes] = await Promise.all([
        fetch(`${API_BASE_URL}/portfolio`),
        fetch(`${API_BASE_URL}/portfolio/valuation`)
      ]);
      const portData = await portRes.json();
      const valData = await valRes.json();
      
      setPortfolio(portData.portfolio || []);
      const valMap = {};
      valData.valuation?.forEach(v => { valMap[v.ticker] = v; });
      setValuation(valMap);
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
  const currentTotal = Object.values(valuation).reduce((sum, v) => {
    const item = portfolio.find(p => p.ticker === v.ticker);
    return sum + (item ? item.quantity * v.current_price : 0);
  }, 0);
  const totalPnL = currentTotal - totalInvested;
  const totalPnLPct = totalInvested > 0 ? (totalPnL / totalInvested) * 100 : 0;

  return (
    <div className="glass-panel portfolio-container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h2 style={{ margin: 0 }}>💼 My Portfolio</h2>
        <div style={{ textAlign: 'right' }}>
          <div className="signal-label">Total P&L</div>
          <strong style={{ fontSize: '1.2rem', color: totalPnL >= 0 ? 'var(--success-color)' : 'var(--danger-color)' }}>
            ₹{totalPnL.toFixed(2)} ({totalPnLPct.toFixed(2)}%)
          </strong>
        </div>
      </div>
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
                  <th>Current Price</th>
                  <th>P&L</th>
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
                    <td>{valuation[item.ticker] ? `₹${valuation[item.ticker].current_price.toFixed(2)}` : 'Loading...'}</td>
                    <td style={{ color: (valuation[item.ticker]?.pnl >= 0) ? 'var(--success-color)' : 'var(--danger-color)' }}>
                      {valuation[item.ticker] ? (
                        <>
                          <div>₹{valuation[item.ticker].pnl.toFixed(2)}</div>
                          <div style={{ fontSize: '0.75rem' }}>{valuation[item.ticker].pnl_pct}%</div>
                        </>
                      ) : '-'}
                    </td>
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
