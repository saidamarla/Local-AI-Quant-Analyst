import { useEffect, useRef, useState } from 'react';
import { Clock3, Search, TrendingUp, LayoutDashboard, List, Briefcase, Activity } from 'lucide-react';
import Dashboard from './components/Dashboard';
import Portfolio from './components/Portfolio';
import Watchlist from './components/Watchlist';

import { API_BASE_URL } from './config';
const PERIOD_OPTIONS = [
  { label: '1M', value: '1mo' },
  { label: '3M', value: '3mo' },
  { label: '6M', value: '6mo' },
  { label: '1Y', value: '1y' },
  { label: '2Y', value: '2y' },
];
const RECENT_SEARCHES_KEY = 'stockmarket_recent_searches';

function App() {
  const [ticker, setTicker] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [defaultSuggestions, setDefaultSuggestions] = useState([]);
  const [selectedPeriod, setSelectedPeriod] = useState('1y');
  const [recentSearches, setRecentSearches] = useState([]);
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const [activeTab, setActiveTab] = useState('research');
  const [marketPulse, setMarketPulse] = useState(null);
  const dropdownRef = useRef(null);

  useEffect(() => {
    const fetchPulse = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/market/pulse`);
        const data = await res.json();
        setMarketPulse(data);
      } catch (err) { console.error('Pulse fetch failed', err); }
    };
    fetchPulse();
  }, []);

  useEffect(() => {
    const storedSearches = window.localStorage.getItem(RECENT_SEARCHES_KEY);
    if (storedSearches) {
      setRecentSearches(JSON.parse(storedSearches));
    }

    fetch(`${API_BASE_URL}/suggest`)
      .then((res) => res.json())
      .then((data) => setDefaultSuggestions(data.suggestions))
      .catch((err) => console.error('Could not load suggestions:', err));

    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (ticker.length < 2) {
      setSearchResults([]);
      return;
    }

    const delayDebounceFn = setTimeout(() => {
      setIsSearching(true);
      fetch(`${API_BASE_URL}/search?q=${ticker}`)
        .then((res) => res.json())
        .then((data) => {
          setSearchResults(data.results || []);
          if (data.results && data.results.length > 0) {
            setShowDropdown(true);
          }
        })
        .catch((err) => console.error(err))
        .finally(() => setIsSearching(false));
    }, 400);

    return () => clearTimeout(delayDebounceFn);
  }, [ticker]);

  const saveRecentSearch = (symbol) => {
    const nextSearches = [symbol, ...recentSearches.filter((item) => item !== symbol)].slice(0, 5);
    setRecentSearches(nextSearches);
    window.localStorage.setItem(RECENT_SEARCHES_KEY, JSON.stringify(nextSearches));
  };

  const readErrorMessage = async (response) => {
    try {
      const payload = await response.json();
      return payload.detail || 'Unable to complete analysis.';
    } catch {
      return 'Unable to complete analysis.';
    }
  };

  const saveToHistory = async (analysisData) => {
    try {
      await fetch(`${API_BASE_URL}/history/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(analysisData),
      });
    } catch (err) {
      console.error('Failed to save analysis to history:', err);
    }
  };

  const handleAnalyze = async (searchTicker) => {
    const rawSymbol = (searchTicker || ticker).trim().toUpperCase();
    if (!rawSymbol) return;
    const symbol = rawSymbol.endsWith('.NS') ? rawSymbol : rawSymbol.includes('.') ? rawSymbol : `${rawSymbol}.NS`;

    if (!symbol.endsWith('.NS')) {
      setError('Only NSE stocks are supported. Use symbols like RELIANCE, TCS, or INFY.');
      return;
    }

    setShowDropdown(false);
    setTicker(symbol);
    setLoading(true);
    setError('');
    setAnalysis(null);

    try {
      const response = await fetch(`${API_BASE_URL}/analyze/${symbol}?period=${selectedPeriod}`);
      if (!response.ok) {
        throw new Error(await readErrorMessage(response));
      }

      const data = await response.json();
      setActiveTab('research');
      setAnalysis(data);
      saveRecentSearch(symbol);
      saveToHistory(data);
    } catch (err) {
      setError(
        err.message ||
          'An error occurred while analyzing the stock. Make sure to use the correct ticker symbol (e.g. RELIANCE.NS).'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="header">
        <h1>Local AI Quant Analyst</h1>
        <p>100% Local • Transparent Reasoning • Multi-Factor Synthesis</p>
      </header>

      <nav className="nav-tabs glass-panel" style={{ display: 'flex', gap: '1rem', padding: '0.5rem 1rem', marginBottom: '2rem', justifyContent: 'center' }}>
        <button className={`nav-tab ${activeTab === 'research' ? 'active' : ''}`} onClick={() => setActiveTab('research')}>
          <LayoutDashboard size={18} /> Research
        </button>
        <button className={`nav-tab ${activeTab === 'watchlist' ? 'active' : ''}`} onClick={() => setActiveTab('watchlist')}>
          <List size={18} /> Watchlist
        </button>
        <button className={`nav-tab ${activeTab === 'portfolio' ? 'active' : ''}`} onClick={() => setActiveTab('portfolio')}>
          <Briefcase size={18} /> Portfolio
        </button>
      </nav>

      {activeTab === 'research' && (
        <>
          <section className="hero-panel glass-panel">
            <div className="hero-copy">
              <span className="hero-kicker">
                <TrendingUp size={16} />
                Research Terminal
              </span>
              <h2>Analyze NSE stocks with technical, fundamental, sentiment, and institutional context.</h2>
              <p>Search by NSE company or symbol, switch chart history, and revisit recent names.</p>
            </div>

            <div className="search-stack" ref={dropdownRef}>
              <div className="search-container">
                <div className="search-input-wrap">
                  <input
                    type="text"
                    className="search-input"
                    placeholder="Enter NSE company or symbol (e.g. Infosys, RELIANCE)"
                    value={ticker}
                    onChange={(e) => {
                      setTicker(e.target.value.toUpperCase());
                      setShowDropdown(true);
                    }}
                    onFocus={() => {
                      if (searchResults.length > 0) setShowDropdown(true);
                    }}
                    onKeyDown={(e) => e.key === 'Enter' && handleAnalyze()}
                  />

                  {showDropdown && searchResults.length > 0 && (
                    <div className="autocomplete-dropdown glass-panel">
                      {searchResults.map((res) => (
                        <button
                          key={res.symbol}
                          type="button"
                          className="dropdown-item"
                          onMouseDown={(e) => {
                            e.preventDefault();
                            handleAnalyze(res.symbol);
                          }}
                        >
                          <div style={{ fontWeight: 'bold', color: 'var(--accent-color)' }}>{res.symbol}</div>
                          <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                            {res.name} <span style={{ opacity: 0.6 }}>({res.exchange})</span>
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
                <button className="search-button" onClick={() => handleAnalyze()} disabled={loading || !ticker}>
                  {loading ? <div className="loader"></div> : <Search size={20} />}
                  <span>{loading ? 'Analyzing...' : 'Analyze'}</span>
                </button>
              </div>

              <div className="period-selector">
                {PERIOD_OPTIONS.map((option) => (
                  <button
                    key={option.value}
                    className={`period-chip ${selectedPeriod === option.value ? 'period-chip-active' : ''}`}
                    onClick={() => setSelectedPeriod(option.value)}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>

            {recentSearches.length > 0 && (
              <div className="recent-searches">
                <div className="recent-searches-label">
                  <Clock3 size={16} /> Recent
                </div>
                <div className="recent-searches-list">
                  {recentSearches.map((item) => (
                    <button key={item} className="recent-search-chip" onClick={() => handleAnalyze(item)}>{item}</button>
                  ))}
                </div>
              </div>
            )}
          </section>

          {error && (
            <div className="glass-panel" style={{ border: '1px solid rgba(239, 68, 68, 0.5)', textAlign: 'center', marginBottom: '2rem' }}>
              <p style={{ color: 'var(--danger-color)' }}>{error}</p>
            </div>
          )}

          {analysis ? (
            <Dashboard data={analysis} onAnalyzeTicker={handleAnalyze} />
          ) : (
            <div className="research-home-grid">
              {!loading && marketPulse && (
                <div className="glass-panel pulse-panel">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1rem' }}>
                    <Activity size={20} className="accent-text" />
                    <h2 style={{ margin: 0 }}>Market Pulse</h2>
                  </div>
                  <div className="pulse-stats" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
                    <div className="pulse-stat">
                      <span className="signal-label">FII Net</span>
                      <strong style={{ color: (marketPulse.fii_dii?.fii_buy - marketPulse.fii_dii?.fii_sell) >= 0 ? 'var(--success-color)' : 'var(--danger-color)' }}>
                        ₹{(marketPulse.fii_dii?.fii_buy - marketPulse.fii_dii?.fii_sell).toFixed(2)} Cr
                      </strong>
                    </div>
                    <div className="pulse-stat">
                      <span className="signal-label">DII Net</span>
                      <strong style={{ color: (marketPulse.fii_dii?.dii_buy - marketPulse.fii_dii?.dii_sell) >= 0 ? 'var(--success-color)' : 'var(--danger-color)' }}>
                        ₹{(marketPulse.fii_dii?.dii_buy - marketPulse.fii_dii?.dii_sell).toFixed(2)} Cr
                      </strong>
                    </div>
                  </div>
                  <div className="pulse-news">
                    <span className="signal-label" style={{ marginBottom: '0.5rem', display: 'block' }}>Key Headlines</span>
                    {marketPulse.news?.slice(0, 3).map((item, i) => (
                      <a key={i} href={item.url} target="_blank" rel="noreferrer" className="headline-item" style={{ fontSize: '0.85rem', padding: '0.5rem 0' }}>
                        {item.title}
                      </a>
                    ))}
                  </div>
                </div>
              )}

              {!loading && defaultSuggestions.length > 0 && (
                <div className="suggestions-panel glass-panel">
                  <h2>Stock Suggestions</h2>
                  <p>Try one of these NSE candidates:</p>
                  <div className="suggestion-cards">
                    {defaultSuggestions.map((sug, idx) => (
                      <div key={idx} className="glass-panel suggestion-card" onClick={() => handleAnalyze(sug.ticker)}>
                        <h3>{sug.ticker}</h3>
                        <p style={{ fontSize: '0.9rem' }}>{sug.justification}</p>
                      </div>
                    ))}
                  </div>
                  
                  <div className="pulse-sectors" style={{ marginTop: '1.5rem' }}>
                    <span className="signal-label" style={{ marginBottom: '0.75rem', display: 'block' }}>Sector Heatmap</span>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                      {marketPulse.sectors?.map((s, i) => (
                        <div key={i} className="glass-panel" style={{ 
                          padding: '6px 12px', 
                          fontSize: '0.8rem',
                          borderLeft: `3px solid ${s.change >= 0 ? 'var(--success-color)' : 'var(--danger-color)'}`
                        }}>
                          {s.name} <strong style={{ marginLeft: '4px' }}>{s.change > 0 ? '+' : ''}{s.change}%</strong>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {isSearching && ticker.length >= 2 && <p style={{ marginTop: '1rem', textAlign: 'center' }}>Searching symbols...</p>}
        </>
      )}

      {activeTab === 'watchlist' && <Watchlist onAnalyze={(t) => { handleAnalyze(t); setActiveTab('research'); }} />}
      {activeTab === 'portfolio' && <Portfolio />}
    </div>
  );
}

export default App;
