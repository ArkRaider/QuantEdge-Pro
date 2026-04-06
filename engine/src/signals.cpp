#include "signals.hpp"
#include <cmath>

std::vector<SignalBar> ema_crossover_strategy(
    const std::vector<double>& ema_fast,
    const std::vector<double>& ema_slow,
    const std::vector<long long>& timestamps
) {
    std::vector<SignalBar> signals;
    for (size_t i = 1; i < ema_fast.size(); ++i) {
        if (ema_fast[i] == 0.0 || ema_slow[i] == 0.0) continue;

        bool cross_up   = ema_fast[i] > ema_slow[i] && ema_fast[i-1] <= ema_slow[i-1];
        bool cross_down = ema_fast[i] < ema_slow[i] && ema_fast[i-1] >= ema_slow[i-1];

        if (cross_up) {
            signals.push_back({timestamps[i], Signal::BUY,
                "ema_crossover", 0.7, "EMA20 crossed above EMA50"});
        } else if (cross_down) {
            signals.push_back({timestamps[i], Signal::SELL,
                "ema_crossover", 0.7, "EMA20 crossed below EMA50"});
        }
    }
    return signals;
}

std::vector<SignalBar> rsi_threshold_strategy(
    const std::vector<double>& rsi,
    const std::vector<long long>& timestamps,
    double oversold,
    double overbought
) {
    std::vector<SignalBar> signals;
    for (size_t i = 0; i < rsi.size(); ++i) {
        if (rsi[i] <= 0) continue;
        if (rsi[i] < oversold) {
            double conf = (oversold - rsi[i]) / oversold;
            signals.push_back({timestamps[i], Signal::BUY,
                "rsi_threshold", conf,
                "RSI oversold at " + std::to_string((int)rsi[i])});
        } else if (rsi[i] > overbought) {
            double conf = (rsi[i] - overbought) / (100.0 - overbought);
            signals.push_back({timestamps[i], Signal::SELL,
                "rsi_threshold", conf,
                "RSI overbought at " + std::to_string((int)rsi[i])});
        }
    }
    return signals;
}
