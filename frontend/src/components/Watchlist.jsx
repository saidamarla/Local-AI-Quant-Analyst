import { useState, useEffect } from 'react';
import { Trash2, Eye, TrendingUp } from 'lucide-react';
import { API_BASE_URL } from '../config';

const Watchlist = ({ onAnalyze }) => {
  const [watchlist, setWatchlist] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchWatchlist = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/watchlist`);
      const data = await response.json();
      setWatchlist(data.watchlist || []);
    } catch (error) {
      console.error('Error fetching watchlist:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWatchlist();
  }, []);

  const handleRemove = async (ticker) => {
    try {
      await fetch(`http://localhost:8000/watchlist/remove/${ticker}`, { method: 'DELETE' });
      fetchWatchlist();
    } catch (error) {
      console.error('Error removing from watchlist:', error);
    }
  };

  if (loading) return <div className="glass-panel">Loading watchlist...</div>;

  return (
    <div className="glass-panel watchlist-container">
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '1.5rem' }}>
        <TrendingUp className="accent-text" />
        <h2 style={{ margin: 0 }}>My Watchlist</h2>
      </div>
      {watchlist.length === 0 ? (
        <p className="empty-state">No stocks in your watchlist yet.</p>
      ) : (
        <div className="portfolio-table">
          <table>
            <thead>
              <tr>
                <th>Ticker</th>
                <th>Added At</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {watchlist.map((item) => (
                <tr key={item.ticker}>
                  <td className="ticker-cell" style={{ color: 'var(--accent-color)', fontWeight: 'bold' }}>{item.ticker}</td>
                  <td>{new Date(item.added_at).toLocaleDateString()}</td>
                  <td className="actions-cell">
                    <button 
                      className="btn-edit" 
                      onClick={() => onAnalyze(item.ticker)}
                      title="Analyze Now"
                    >
                      <Eye size={16} />
                    </button>
                    <button className="btn-remove" onClick={() => handleRemove(item.ticker)}>
                      <Trash2 size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default Watchlist;