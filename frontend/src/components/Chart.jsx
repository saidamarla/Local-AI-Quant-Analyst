import { useEffect, useRef } from 'react';
import { CandlestickSeries, createChart, HistogramSeries, LineSeries } from 'lightweight-charts';

const Chart = ({ data }) => {
  const chartContainerRef = useRef();
  const chartRef = useRef();

  useEffect(() => {
    if (!chartContainerRef.current || !data || data.length === 0) return;

    try {
      const chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: 'solid', color: '#131722' },
          textColor: '#d1d4dc',
        },
        grid: {
          vertLines: { color: 'rgba(42, 46, 57, 0.5)' },
          horzLines: { color: 'rgba(42, 46, 57, 0.5)' },
        },
        rightPriceScale: {
          borderColor: 'rgba(197, 203, 206, 0.8)',
        },
        timeScale: {
          borderColor: 'rgba(197, 203, 206, 0.8)',
          timeVisible: true,
        },
        autoSize: true,
      });

      chartRef.current = chart;

      const candlestickSeries = chart.addSeries(CandlestickSeries, {
        upColor: '#26a69a',
        downColor: '#ef5350',
        borderVisible: false,
        wickUpColor: '#26a69a',
        wickDownColor: '#ef5350',
      });

      const volumeSeries = chart.addSeries(HistogramSeries, {
        color: '#26a69a',
        priceFormat: {
          type: 'volume',
        },
        priceScaleId: '', // set as an overlay
        scaleMargins: {
          top: 0.8,
          bottom: 0,
        },
      });

      const sma50Series = chart.addSeries(LineSeries, {
        color: '#f59e0b',
        lineWidth: 2,
        title: '50 SMA',
      });

      const sma200Series = chart.addSeries(LineSeries, {
        color: '#3b82f6',
        lineWidth: 2,
        title: '200 SMA',
      });

      const uniqueData = [];
      const seenTimes = new Set();
      
      const sortedData = [...data].sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime());
      
      sortedData.forEach(d => {
        if (!seenTimes.has(d.time)) {
          seenTimes.add(d.time);
          uniqueData.push(d);
        }
      });

      const cData = [];
      const vData = [];
      
      const calculateSMA = (period, data) => {
        const sma = [];
        for (let i = period - 1; i < data.length; i++) {
          let sum = 0;
          for (let j = 0; j < period; j++) {
            sum += data[i - j].close;
          }
          sma.push({ time: data[i].time, value: sum / period });
        }
        return sma;
      };

      uniqueData.forEach(d => {
        cData.push({ time: d.time, open: d.open, high: d.high, low: d.low, close: d.close });
        vData.push({ 
          time: d.time, 
          value: d.volume, 
          color: d.close > d.open ? 'rgba(38, 166, 154, 0.5)' : 'rgba(239, 83, 80, 0.5)' 
        });
      });

      candlestickSeries.setData(cData);
      volumeSeries.setData(vData);

      const sma50 = calculateSMA(50, cData);
      const sma200 = calculateSMA(200, cData);

      if (sma50.length > 0) sma50Series.setData(sma50);
      if (sma200.length > 0) sma200Series.setData(sma200);

      chart.timeScale().fitContent();

      return () => {
        chart.remove();
      };
    } catch (err) {
      console.error("Chart Error:", err);
    }
  }, [data]);

  return (
    <div style={{ width: '100%', height: '100%', position: 'absolute', top: 0, left: 0 }} ref={chartContainerRef} />
  );
};

export default Chart;
