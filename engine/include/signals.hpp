#pragma once
#include <vector>
#include <string>

enum class Signal { BUY, SELL, HOLD };

struct SignalBar {
    long long timestamp;
    Signal signal;
    std::string strategy;
    double confidence;
    std::string reason;
};

std::vector<SignalBar> ema_crossover_strategy(
    const std::vector<double>& ema_fast,
    const std::vector<double>& ema_slow,
    const std::vector<long long>& timestamps
);

std::vector<SignalBar> rsi_threshold_strategy(
    const std::vector<double>& rsi,
    const std::vector<long long>& timestamps,
    double oversold,
    double overbought
);
