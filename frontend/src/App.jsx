import React, { useState, useEffect, useRef } from 'react';
import { Search } from 'lucide-react';
import Dashboard from './components/Dashboard';

function App() {
  const [ticker, setTicker] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [defaultSuggestions, setDefaultSuggestions] = useState([]);
  
  // Autocomplete state
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const dropdownRef = useRef(null);

  useEffect(() => {
    // Fetch suggestions on mount
    fetch('http://localhost:8000/suggest')
      .then(res => res.json())
      .then(data => setDefaultSuggestions(data.suggestions))
      .catch(err => console.error("Could not load suggestions:", err));
      
    // Handle click outside to close dropdown
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Handle typing to search
  useEffect(() => {
    if (ticker.length < 2) {
      setSearchResults([]);
      return;
    }
    
    const delayDebounceFn = setTimeout(() => {
      setIsSearching(true);
      fetch(`http://localhost:8000/search?q=${ticker}`)
        .then(res => res.json())
        .then(data => {
          setSearchResults(data.results || []);
          if (data.results && data.results.length > 0) setShowDropdown(true);
        })
        .catch(err => console.error(err))
        .finally(() => setIsSearching(false));
    }, 400);

    return () => clearTimeout(delayDebounceFn);
  }, [ticker]);

  const handleAnalyze = async (searchTicker) => {
    const t = searchTicker || ticker;
    if (!t) return;
    
    setShowDropdown(false);
    setTicker(t);
    setLoading(true);
    setError('');
    setAnalysis(null);

    try {
      const response = await fetch(`http://localhost:8000/analyze/${t}`);
      if (!response.ok) {
        throw new Error(await response.text());
      }
      const data = await response.json();
      setAnalysis(data);
    } catch (err) {
      setError(err.message || 'An error occurred while analyzing the stock. Make sure to use the correct ticker symbol (e.g. RELIANCE.NS).');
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

      <div className="search-container" ref={dropdownRef} style={{ position: 'relative' }}>
        <input 
          type="text" 
          className="search-input" 
          placeholder="Enter company name or ticker (e.g. Infosys, AAPL)"
          value={ticker}
          onChange={(e) => {
            setTicker(e.target.value.toUpperCase());
            setShowDropdown(true);
          }}
          onFocus={() => { if (searchResults.length > 0) setShowDropdown(true); }}
          onKeyPress={(e) => e.key === 'Enter' && handleAnalyze()}
        />
        <button 
          className="search-button" 
          onClick={() => handleAnalyze()}
          disabled={loading || !ticker}
        >
          {loading ? <div className="loader"></div> : <Search size={20} />}
          <span>{loading ? 'Analyzing...' : 'Analyze'}</span>
        </button>
        
        {/* Autocomplete Dropdown */}
        {showDropdown && searchResults.length > 0 && (
          <div className="autocomplete-dropdown glass-panel">
            {searchResults.map((res, idx) => (
              <div 
                key={idx} 
                className="dropdown-item"
                onClick={() => handleAnalyze(res.symbol)}
              >
                <div style={{ fontWeight: 'bold', color: 'var(--accent-color)' }}>{res.symbol}</div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                  {res.name} <span style={{ opacity: 0.6 }}>({res.exchange})</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {error && (
        <div className="glass-panel" style={{ border: '1px solid rgba(239, 68, 68, 0.5)', textAlign: 'center', marginBottom: '2rem' }}>
          <p style={{ color: 'var(--danger-color)' }}>{error}</p>
        </div>
      )}

      {analysis ? (
        <Dashboard data={analysis} />
      ) : (
        !loading && defaultSuggestions.length > 0 && (
          <div className="suggestions-panel glass-panel">
            <h2>Stock Suggestions</h2>
            <p>Don't know what to analyze? Try one of these fundamentally strong Indian candidates:</p>
            <div className="suggestion-cards">
              {defaultSuggestions.map((sug, idx) => (
                <div 
                  key={idx} 
                  className="glass-panel suggestion-card"
                  onClick={() => handleAnalyze(sug.ticker)}
                >
                  <h3>{sug.ticker}</h3>
                  <p style={{ fontSize: '0.9rem' }}>{sug.justification}</p>
                </div>
              ))}
            </div>
          </div>
        )
      )}
    </div>
  );
}

export default App;
