import { useState, useEffect } from 'react';
import { Trash2 } from 'lucide-react';

const Watchlist = ({ onAnalyze }) => {
  const [watchlist, setWatchlist] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchWatchlist = async () => {
    try {
      const response = await fetch('http://localhost:8000/watchlist');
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
      <h2>📌 My Watchlist</h2>
      {watchlist.length === 0 ? (
        <p className="empty-state">No stocks in your watchlist yet. Add one from the search bar!</p>
      ) : (
        <div className="watchlist-grid">
          {watchlist.map((item) => (
            <div key={item.ticker} className="watchlist-item">
              <div className="watchlist-info">
                <h3>{item.ticker}</h3>
                <p className="small-text">Added {new Date(item.added_at).toLocaleDateString()}</p>
              </div>
              <div className="watchlist-actions">
                <button 
                  className="btn-analyze"
                  onClick={() => onAnalyze(item.ticker)}
                >
                  Analyze
                </button>
                <button 
                  className="btn-remove"
                  onClick={() => handleRemove(item.ticker)}
                >
                  <Trash2 size={18} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default Watchlist;
