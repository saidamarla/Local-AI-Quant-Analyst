import { useMemo, useState, useEffect } from 'react';
import { Clock, Filter } from 'lucide-react';
import { API_BASE_URL } from '../config';

const AnalysisHistory = ({ onAnalyze }) => {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterTicker, setFilterTicker] = useState('');

  const fetchHistory = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/history?limit=100`);
      const data = await response.json();
      setHistory(data.history || []);
    } catch (error) {
      console.error('Error fetching history:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const filteredHistory = useMemo(() => {
    if (!filterTicker) return history;
    const normalized = filterTicker.toUpperCase();
    return history.filter((entry) => entry.ticker.includes(normalized));
  }, [filterTicker, history]);

  const getRecommendationColor = (rec) => {
    if (rec === 'BUY') return 'rec-buy';
    if (rec === 'SELL') return 'rec-sell';
    return 'rec-hold';
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  if (loading) return <div className="glass-panel">Loading analysis history...</div>;

  return (
    <div className="glass-panel history-container">
      <h2>⏱️ Analysis History</h2>
      
      <div className="history-filter">
        <Filter size={18} />
        <input 
          type="text" 
          placeholder="Filter by ticker..."
          value={filterTicker}
          onChange={(e) => setFilterTicker(e.target.value)}
          className="filter-input"
        />
      </div>

      {filteredHistory.length === 0 ? (
        <p className="empty-state">No analysis history yet. Analyze a stock to get started!</p>
      ) : (
        <div className="history-list">
          {filteredHistory.map((item, idx) => (
            <div key={idx} className="history-item">
              <div className="history-left">
                <h3>{item.ticker}</h3>
                <p className="history-date">
                  <Clock size={14} />
                  {formatDate(item.analyzed_at)}
                </p>
              </div>
              <div className="history-right">
                <div className={`rec-badge ${getRecommendationColor(item.recommendation)}`}>
                  {item.recommendation}
                </div>
                <div className="history-score">
                  <span className="score-label">Score:</span>
                  <span className="score-value">{item.score.toFixed(2)}</span>
                </div>
                <button 
                  className="btn-reanalyze"
                  onClick={() => onAnalyze(item.ticker)}
                >
                  Reanalyze
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default AnalysisHistory;
