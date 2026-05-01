import React from 'react';
import Chart from './Chart';
import { Activity, BarChart2, BookOpen, MessageCircle, ShieldAlert, Target } from 'lucide-react';

const signalColor = (value) => {
  if (value?.includes('Bullish')) return 'var(--success-color)';
  if (value?.includes('Bearish')) return 'var(--danger-color)';
  return 'var(--text-primary)';
};

const snapshotNumber = (value, suffix = '') => (typeof value === 'number' ? `${value}${suffix}` : 'N/A');

const Dashboard = ({ data, onAnalyzeTicker }) => {
  const {
    ticker,
    recommendation,
    reasoning,
    graphical_description,
    technical,
    fundamental,
    sentiment,
    institutional,
    price_data,
    snapshot,
    confidence,
    risk_level,
    score,
    selected_period,
    headlines,
  } = data || {};

  const [watchlistMessage, setWatchlistMessage] = React.useState('');
  const [portfolioMessage, setPortfolioMessage] = React.useState('');
  const [portfolioForm, setPortfolioForm] = React.useState({ quantity: '', avg_cost: '' });

  if (!data) return null;

  const badgeClass =
    recommendation === 'BUY' ? 'rec-buy' : recommendation === 'SELL' ? 'rec-sell' : 'rec-hold';

  const factorCards = [
    {
      label: 'Technical',
      icon: Activity,
      signal: technical?.overall_signal || 'Neutral',
      details: technical?.indicators ? Object.entries(technical.indicators) : [],
    },
    {
      label: 'Fundamental',
      icon: BookOpen,
      signal: fundamental?.overall_signal || 'Neutral',
      details: fundamental?.metrics ? Object.entries(fundamental.metrics) : [],
    },
    {
      label: 'Sentiment',
      icon: MessageCircle,
      signal: sentiment?.overall_signal || 'Neutral',
      details: [
        [
          'News Score',
          {
            value: sentiment?.score ?? 'N/A',
            explanation: sentiment?.explanation || 'No sentiment explanation available.',
          },
        ],
      ],
    },
    {
      label: 'Institutional',
      icon: BarChart2,
      signal: institutional?.overall_signal || 'Neutral',
      details: [
        [
          'Ownership View',
          {
            value: institutional?.overall_signal || 'Neutral',
            explanation: institutional?.explanation || 'No institutional explanation available.',
          },
        ],
      ],
    },
  ];

  const addToWatchlist = async () => {
    setWatchlistMessage('');
    try {
      const response = await fetch('http://localhost:8000/watchlist/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker }),
      });
      const payload = await response.json();
      setWatchlistMessage(response.ok ? `${ticker} added to watchlist.` : (payload.detail || 'Could not add to watchlist.'));
    } catch {
      setWatchlistMessage('Could not add to watchlist.');
    }
  };

  const addToPortfolio = async () => {
    setPortfolioMessage('');
    if (!portfolioForm.quantity || !portfolioForm.avg_cost) {
      setPortfolioMessage('Enter quantity and average cost first.');
      return;
    }

    try {
      const response = await fetch('http://localhost:8000/portfolio/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ticker,
          quantity: Number(portfolioForm.quantity),
          avg_cost: Number(portfolioForm.avg_cost),
        }),
      });
      const payload = await response.json();
      setPortfolioMessage(response.ok ? `${ticker} saved to portfolio.` : (payload.detail || 'Could not save position.'));
    } catch {
      setPortfolioMessage('Could not save position.');
    }
  };

  return (
    <div className="dashboard-grid">
      <div className="summary-col">
        <div className="glass-panel">
          <h2>{ticker} Analysis</h2>
          <div className={`rec-badge ${badgeClass} mb-4`} style={{ marginBottom: '1.5rem' }}>
            {recommendation}
          </div>

          <div className="meta-grid">
            <div className="glass-panel meta-card">
              <Target size={18} />
              <span className="signal-label">Confidence</span>
              <strong>{confidence}%</strong>
            </div>
            <div className="glass-panel meta-card">
              <ShieldAlert size={18} />
              <span className="signal-label">Risk</span>
              <strong>{risk_level || snapshot?.risk_level || 'Medium'}</strong>
            </div>
            <div className="glass-panel meta-card">
              <BarChart2 size={18} />
              <span className="signal-label">Period</span>
              <strong>{selected_period?.toUpperCase()}</strong>
            </div>
            <div className="glass-panel meta-card">
              <Target size={18} />
              <span className="signal-label">Score</span>
              <strong>{typeof score === 'number' ? score.toFixed(2) : 'N/A'}</strong>
            </div>
          </div>

          <h3 style={{ marginBottom: '0.5rem', color: 'var(--accent-color)', fontSize: '1.2rem' }}>Reasoning</h3>
          <div className="reasoning-text">
            <p>{reasoning}</p>
          </div>
        </div>

        <div className="glass-panel">
          <h3 style={{ marginBottom: '1rem', color: 'var(--accent-color)' }}>Signals Overview</h3>
          <div className="signals-grid">
            {factorCards.map(({ label, icon: Icon, signal }) => (
              <div key={label} className="signal-item">
                <Icon size={24} color="var(--text-secondary)" style={{ marginBottom: '0.5rem' }} />
                <span className="signal-label">{label}</span>
                <span className="signal-value" style={{ color: signalColor(signal) }}>
                  {signal}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="chart-col">
        <div className="snapshot-grid">
          <div className="glass-panel snapshot-card">
            <span className="signal-label">Last Close</span>
            <strong>{snapshotNumber(snapshot?.last_close)}</strong>
          </div>
          <div className="glass-panel snapshot-card">
            <span className="signal-label">Day Change</span>
            <strong style={{ color: snapshot?.day_change >= 0 ? 'var(--success-color)' : 'var(--danger-color)' }}>
              {snapshotNumber(snapshot?.day_change)} ({snapshotNumber(snapshot?.day_change_pct, '%')})
            </strong>
          </div>
          <div className="glass-panel snapshot-card">
            <span className="signal-label">Period Range</span>
            <strong>
              {snapshotNumber(snapshot?.period_low)} - {snapshotNumber(snapshot?.period_high)}
            </strong>
          </div>
          <div className="glass-panel snapshot-card">
            <span className="signal-label">Volatility</span>
            <strong>{snapshotNumber(snapshot?.annualized_volatility_pct, '%')}</strong>
          </div>
          <div className="glass-panel snapshot-card">
            <span className="signal-label">Sector</span>
            <strong>{snapshot?.sector || 'Unknown'}</strong>
          </div>
        </div>

        <div className="glass-panel" style={{ height: '600px', display: 'flex', flexDirection: 'column' }}>
          <h3 style={{ marginBottom: '1rem', color: 'var(--accent-color)' }}>Graphical Representation</h3>
          <p style={{ marginBottom: '1rem', color: 'var(--text-secondary)' }}>{graphical_description}</p>
          <div className="chart-container" style={{ flexGrow: 1, minHeight: '400px' }}>
            <Chart data={price_data} />
          </div>
        </div>

        <div className="factor-detail-grid">
          <div className="glass-panel factor-detail-card">
            <div className="factor-detail-header">
              <h3>Quick Actions</h3>
              <span className="factor-signal-pill">Manage</span>
            </div>
            <div className="quick-action-group">
              <button type="button" className="action-chip" onClick={addToWatchlist}>
                Add To Watchlist
              </button>
              <button type="button" className="action-chip" onClick={() => onAnalyzeTicker?.(ticker)}>
                Refresh Analysis
              </button>
            </div>
            <div className="portfolio-inline-form">
              <input
                type="number"
                placeholder="Quantity"
                value={portfolioForm.quantity}
                onChange={(e) => setPortfolioForm((current) => ({ ...current, quantity: e.target.value }))}
              />
              <input
                type="number"
                placeholder="Avg cost"
                value={portfolioForm.avg_cost}
                onChange={(e) => setPortfolioForm((current) => ({ ...current, avg_cost: e.target.value }))}
              />
              <button type="button" className="action-chip action-chip-primary" onClick={addToPortfolio}>
                Save Position
              </button>
            </div>
            {(watchlistMessage || portfolioMessage) && (
              <div className="inline-feedback">
                {watchlistMessage && <p>{watchlistMessage}</p>}
                {portfolioMessage && <p>{portfolioMessage}</p>}
              </div>
            )}
          </div>

          {factorCards.map(({ label, signal, details }) => (
            <div key={label} className="glass-panel factor-detail-card">
              <div className="factor-detail-header">
                <h3>{label} Details</h3>
                <span className="factor-signal-pill" style={{ color: signalColor(signal) }}>
                  {signal}
                </span>
              </div>
              <div className="factor-detail-list">
                {details.slice(0, 4).map(([key, item]) => (
                  <div key={key} className="factor-detail-item">
                    <div className="factor-detail-row">
                      <span className="signal-label">{key}</span>
                      <strong>{item?.value}</strong>
                    </div>
                    <p>{item?.explanation}</p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>

        {headlines?.length > 0 && (
          <div className="glass-panel">
            <h3 style={{ marginBottom: '1rem', color: 'var(--accent-color)' }}>Recent Headlines</h3>
            <div className="headline-list">
              {headlines.map((headline, index) => (
                <a
                  key={`${headline.title}-${index}`}
                  className="headline-item"
                  href={headline.url || '#'}
                  target="_blank"
                  rel="noreferrer"
                >
                  <strong>{headline.title}</strong>
                  <span>{headline.source || 'Market source'}</span>
                </a>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
