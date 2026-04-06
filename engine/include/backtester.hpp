#pragma once
#include <vector>
#include <string>
#include "signals.hpp"
#include "indicators.hpp"

struct BacktestConfig {
    double initial_capital = 100000.0;
    double commission       = 0.001;    // 0.1% per trade (each side)
    double slippage         = 0.0005;   // 0.05% slippage model
    bool   allow_short      = false;
    int    max_positions    = 1;
};

struct Trade {
    long long entry_time, exit_time;
    double    entry_price, exit_price;
    double    quantity;
    double    pnl;
    std::string direction;
};

struct BacktestResult {
    double total_return;
    double annualized_return;
    double sharpe_ratio;
    double max_drawdown;
    double win_rate;
    double profit_factor;
    int    total_trades;
    std::vector<double> equity_curve;
    std::vector<Trade>  trades;
};

BacktestResult run_backtest(
    const std::vector<OHLCVBar>& bars,
    const std::vector<SignalBar>& signals,
    const BacktestConfig& config
);
