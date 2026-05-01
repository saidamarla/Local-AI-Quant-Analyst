import React from 'react';
import Chart from './Chart';
import { Activity, BookOpen, MessageCircle, BarChart2 } from 'lucide-react';

const Dashboard = ({ data }) => {
  if (!data) return null;

  const {
    ticker,
    recommendation,
    reasoning,
    graphical_description,
    technical,
    fundamental,
    sentiment,
    institutional,
    price_data
  } = data;

  // Determine badge class
  const badgeClass = 
    recommendation === 'BUY' ? 'rec-buy' : 
    recommendation === 'SELL' ? 'rec-sell' : 'rec-hold';

  return (
    <div className="dashboard-grid">
      {/* Column 1: Recommendation & Reasoning */}
      <div className="summary-col">
        <div className="glass-panel">
          <h2>{ticker} Analysis</h2>
          <div className={`rec-badge ${badgeClass} mb-4`} style={{ marginBottom: '1.5rem' }}>
            {recommendation}
          </div>
          
          <h3 style={{ marginBottom: '0.5rem', color: 'var(--accent-color)', fontSize: '1.2rem' }}>Reasoning</h3>
          <div className="reasoning-text">
            <p>{reasoning}</p>
          </div>
        </div>

        <div className="glass-panel">
          <h3 style={{ marginBottom: '1rem', color: 'var(--accent-color)' }}>Signals Overview</h3>
          <div className="signals-grid">
            <div className="signal-item">
              <Activity size={24} color="var(--text-secondary)" style={{ marginBottom: '0.5rem' }}/>
              <span className="signal-label">Technical</span>
              <span className={`signal-value ${technical?.overall_signal?.includes('Bullish') ? 'text-green-400' : technical?.overall_signal?.includes('Bearish') ? 'text-red-400' : ''}`} style={{ color: technical?.overall_signal?.includes('Bullish') ? 'var(--success-color)' : technical?.overall_signal?.includes('Bearish') ? 'var(--danger-color)' : 'var(--text-primary)' }}>
                {technical?.overall_signal || 'Neutral'}
              </span>
            </div>
            <div className="signal-item">
              <BookOpen size={24} color="var(--text-secondary)" style={{ marginBottom: '0.5rem' }}/>
              <span className="signal-label">Fundamental</span>
              <span className={`signal-value`} style={{ color: fundamental?.overall_signal?.includes('Bullish') ? 'var(--success-color)' : fundamental?.overall_signal?.includes('Bearish') ? 'var(--danger-color)' : 'var(--text-primary)' }}>
                {fundamental?.overall_signal || 'Neutral'}
              </span>
            </div>
            <div className="signal-item">
              <MessageCircle size={24} color="var(--text-secondary)" style={{ marginBottom: '0.5rem' }}/>
              <span className="signal-label">Sentiment</span>
              <span className={`signal-value`} style={{ color: sentiment?.overall_signal?.includes('Bullish') ? 'var(--success-color)' : sentiment?.overall_signal?.includes('Bearish') ? 'var(--danger-color)' : 'var(--text-primary)' }}>
                {sentiment?.overall_signal || 'Neutral'}
              </span>
            </div>
            <div className="signal-item">
              <BarChart2 size={24} color="var(--text-secondary)" style={{ marginBottom: '0.5rem' }}/>
              <span className="signal-label">Institutional</span>
              <span className={`signal-value`} style={{ color: institutional?.overall_signal?.includes('Bullish') ? 'var(--success-color)' : institutional?.overall_signal?.includes('Bearish') ? 'var(--danger-color)' : 'var(--text-primary)' }}>
                {institutional?.overall_signal || 'Neutral'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Column 2: Chart & Details */}
      <div className="chart-col">
        <div className="glass-panel" style={{ height: 'fit-content', display: 'flex', flexDirection: 'column', marginBottom: '2rem' }}>
          <h3 style={{ marginBottom: '1rem', color: 'var(--accent-color)' }}>Key Fundamentals</h3>
          <div className="signals-grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))' }}>
            {Object.entries(fundamental.metrics).map(([key, data]) => (
              <div key={key} className="signal-item" title={data.explanation}>
                <span className="signal-label" style={{ fontSize: '0.75rem' }}>{key}</span>
                <span className="signal-value" style={{ fontSize: '1rem' }}>{data.value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel" style={{ height: '600px', display: 'flex', flexDirection: 'column' }}>
          <h3 style={{ marginBottom: '1rem', color: 'var(--accent-color)' }}>Graphical Representation</h3>
          <p style={{ marginBottom: '1rem', color: 'var(--text-secondary)' }}>{graphical_description}</p>
          <div className="chart-container" style={{ flexGrow: 1, minHeight: '400px' }}>
            <Chart data={price_data} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
