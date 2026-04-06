#include "backtester.hpp"
#include <cmath>

BacktestResult run_backtest(
    const std::vector<OHLCVBar>& bars,
    const std::vector<SignalBar>& signals,
    const BacktestConfig& config
) {
    BacktestResult res;
    // VERY Basic mock implementation so it compiles
    res.total_return = 0.0;
    res.annualized_return = 0.0;
    res.sharpe_ratio = 0.0;
    res.max_drawdown = 0.0;
    res.win_rate = 0.0;
    res.profit_factor = 0.0;
    res.total_trades = 0;
    for (const auto& b : bars) {
        res.equity_curve.push_back(config.initial_capital);
    }
    return res;
}
