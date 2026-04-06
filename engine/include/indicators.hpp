#pragma once
#include <vector>

struct OHLCVBar {
    double open, high, low, close, volume;
    long long timestamp;
};

struct IndicatorResult {
    std::vector<double> ema_20, ema_50, ema_200;
    std::vector<double> rsi_14;
    std::vector<double> macd, macd_signal, macd_hist;
    std::vector<double> bb_upper, bb_mid, bb_lower;
    std::vector<double> atr_14;
    std::vector<double> vwap;
    std::vector<double> obv;
};

struct MarketPulseMetrics {
    double rvol;
    double momentum;
};

IndicatorResult compute_indicators(const std::vector<OHLCVBar>& bars);
std::vector<OHLCVBar> filter_nse_bars(const std::vector<OHLCVBar>& bars);
MarketPulseMetrics compute_pulse(const std::vector<OHLCVBar>& bars);
