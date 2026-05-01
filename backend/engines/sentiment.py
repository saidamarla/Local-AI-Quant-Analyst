from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(news: list) -> dict:
    if not news or len(news) == 0:
        return {
            "overall_signal": "Neutral",
            "score": 0,
            "explanation": "No recent news available to determine sentiment."
        }
        
    total_compound = 0
    analyzed_articles = 0
    
    for article in news:
        title = article.get('title', '')
        if title:
            score = analyzer.polarity_scores(title)
            total_compound += score['compound']
            analyzed_articles += 1
            
    if analyzed_articles == 0:
         return {
            "overall_signal": "Neutral",
            "score": 0,
            "explanation": "No parseable news available."
        }
    
    avg_score = total_compound / analyzed_articles
    
    signal = "Neutral"
    if avg_score > 0.15:
        signal = "Bullish"
    elif avg_score < -0.15:
        signal = "Bearish"
        
    return {
        "overall_signal": signal,
        "score": round(avg_score, 2),
        "explanation": f"Recent news sentiment is {signal.lower()} (score: {avg_score:.2f}). This may {'confirm' if signal != 'Neutral' else 'not impact'} current price momentum."
    }
