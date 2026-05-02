import React from 'react';
import Chart from './Chart';
import { API_BASE_URL } from '../config';
import { Activity, BarChart2, BookOpen, MessageCircle, ShieldAlert, Target } from 'lucide-react';

const signalColor = (value) => {
  if (value?.includes('Bullish')) return 'var(--success-color)';
  if (value?.includes('Bearish')) return 'var(--danger-color)';
  return 'var(--text-primary)';
};

const snapshotNumber = (value, suffix = '') => (typeof value === 'number' ? `${value}${suffix}` : 'N/A');
const rangeNumber = (low, high) =>
  typeof low === 'number' && typeof high === 'number' ? `${low} - ${high}` : 'N/A';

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
    forecast,
    suggestion_tile,
  } = data || {};
  const tradePlan = forecast?.trade_plan || {};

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
      const response = await fetch(`${API_BASE_URL}/watchlist/add`, {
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
        <div className="glass-panel suggestion-tile">
          <div className="suggestion-tile-header">
            <div>
              <span className="signal-label">Stock Suggestion</span>
              <h2>{ticker}</h2>
            </div>
            <div className={`rec-badge ${badgeClass}`}>
              {suggestion_tile?.action || recommendation}
            </div>
          </div>

          <div className="suggestion-tile-grid">
            <div>
              <span className="signal-label">Sector</span>
              <strong>{suggestion_tile?.sector || snapshot?.sector || 'Unknown'}</strong>
            </div>
            <div>
              <span className="signal-label">Last Close</span>
              <strong>{snapshotNumber(suggestion_tile?.last_close ?? snapshot?.last_close)}</strong>
            </div>
            <div>
              <span className="signal-label">Entry Zone</span>
              <strong>{rangeNumber(suggestion_tile?.entry_low ?? tradePlan.entry_low, suggestion_tile?.entry_high ?? tradePlan.entry_high)}</strong>
            </div>
            <div>
              <span className="signal-label">Stop Loss</span>
              <strong>{snapshotNumber(suggestion_tile?.stop_loss ?? forecast?.stop_loss)}</strong>
            </div>
            <div>
              <span className="signal-label">Target 1</span>
              <strong>{snapshotNumber(suggestion_tile?.target_1 ?? tradePlan.target_1)}</strong>
            </div>
            <div>
              <span className="signal-label">Target 2</span>
              <strong>{snapshotNumber(suggestion_tile?.target_2 ?? tradePlan.target_2 ?? forecast?.target_price)}</strong>
            </div>
            <div>
              <span className="signal-label">Risk Reward</span>
              <strong>{typeof (suggestion_tile?.risk_reward ?? tradePlan.risk_reward) === 'number' ? `1:${suggestion_tile?.risk_reward ?? tradePlan.risk_reward}` : 'N/A'}</strong>
            </div>
            <div>
              <span className="signal-label">Expected Move</span>
              <strong style={{ color: (suggestion_tile?.expected_return_pct ?? 0) >= 0 ? 'var(--success-color)' : 'var(--danger-color)' }}>
                {snapshotNumber(suggestion_tile?.expected_return_pct ?? forecast?.expected_return_pct, '%')}
              </strong>
            </div>
            <div>
              <span className="signal-label">Forecast</span>
              <strong>{suggestion_tile?.forecast_direction || forecast?.direction || 'Sideways'}</strong>
            </div>
            <div>
              <span className="signal-label">Horizon</span>
              <strong>{suggestion_tile?.horizon || forecast?.horizon || '10-20 trading days'}</strong>
            </div>
          </div>

          <p className="suggestion-reason">{suggestion_tile?.reason || reasoning}</p>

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
          {forecast && (
            <div className="glass-panel factor-detail-card">
              <div className="factor-detail-header">
                <h3>Trading Plan</h3>
                <span className="factor-signal-pill">{tradePlan.plan_type || forecast.confidence}</span>
              </div>
              <div className="factor-detail-list">
                <div className="factor-detail-item">
                  <div className="factor-detail-row">
                    <span className="signal-label">Entry Zone</span>
                    <strong>{rangeNumber(tradePlan.entry_low, tradePlan.entry_high)}</strong>
                  </div>
                  <p>Preferred price zone before acting on the current signal.</p>
                </div>
                <div className="factor-detail-item">
                  <div className="factor-detail-row">
                    <span className="signal-label">Targets</span>
                    <strong>{snapshotNumber(tradePlan.target_1)} / {snapshotNumber(tradePlan.target_2)}</strong>
                  </div>
                  <p>Target 1 is the partial-booking level; Target 2 is the stretch forecast.</p>
                </div>
                <div className="factor-detail-item">
                  <div className="factor-detail-row">
                    <span className="signal-label">Risk Reward</span>
                    <strong>{typeof tradePlan.risk_reward === 'number' ? `1:${tradePlan.risk_reward}` : 'N/A'}</strong>
                  </div>
                  <p>{tradePlan.summary || 'Risk reward is unavailable for the current setup.'}</p>
                </div>
                <div className="factor-detail-item">
                  <div className="factor-detail-row">
                    <span className="signal-label">Support</span>
                    <strong>{snapshotNumber(forecast.support)}</strong>
                  </div>
                  <p>Nearest recent demand zone from the last 30 trading sessions.</p>
                </div>
                <div className="factor-detail-item">
                  <div className="factor-detail-row">
                    <span className="signal-label">Resistance</span>
                    <strong>{snapshotNumber(forecast.resistance)}</strong>
                  </div>
                  <p>Nearest recent supply zone from the last 30 trading sessions.</p>
                </div>
                <div className="factor-detail-item">
                  <div className="factor-detail-row">
                    <span className="signal-label">Summary</span>
                    <strong>{forecast.direction}</strong>
                  </div>
                  <p>{forecast.summary}</p>
                </div>
              </div>
            </div>
          )}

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
                {details.map(([key, item]) => (
                  <div key={key} className="factor-detail-item">
                    <div className="factor-detail-row">
                      <span className="indicator-name">
                        {item?.symbol && <span className="indicator-symbol">{item.symbol}</span>}
                        <span>
                          <span className="signal-label">{key}</span>
                          {item?.group && <span className="indicator-group">{item.group}</span>}
                        </span>
                      </span>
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
