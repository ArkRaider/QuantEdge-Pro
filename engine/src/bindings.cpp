#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "indicators.hpp"
#include "signals.hpp"
#include "backtester.hpp"

namespace py = pybind11;

PYBIND11_MODULE(quantedge_engine, m) {
    m.doc() = "QuantEdge C++ analytics engine";

    py::enum_<Signal>(m, "Signal")
        .value("BUY", Signal::BUY)
        .value("SELL", Signal::SELL)
        .value("HOLD", Signal::HOLD)
        .export_values();

    py::class_<SignalBar>(m, "SignalBar")
        .def(py::init<>())
        .def_readwrite("timestamp", &SignalBar::timestamp)
        .def_readwrite("signal", &SignalBar::signal)
        .def_readwrite("strategy", &SignalBar::strategy)
        .def_readwrite("confidence", &SignalBar::confidence)
        .def_readwrite("reason", &SignalBar::reason);

    py::class_<OHLCVBar>(m, "OHLCVBar")
        .def(py::init<>())
        .def_readwrite("open",      &OHLCVBar::open)
        .def_readwrite("high",      &OHLCVBar::high)
        .def_readwrite("low",       &OHLCVBar::low)
        .def_readwrite("close",     &OHLCVBar::close)
        .def_readwrite("volume",    &OHLCVBar::volume)
        .def_readwrite("timestamp", &OHLCVBar::timestamp);

    py::class_<IndicatorResult>(m, "IndicatorResult")
        .def_readwrite("ema_20",      &IndicatorResult::ema_20)
        .def_readwrite("ema_50",      &IndicatorResult::ema_50)
        .def_readwrite("ema_200",     &IndicatorResult::ema_200)
        .def_readwrite("rsi_14",      &IndicatorResult::rsi_14)
        .def_readwrite("macd",        &IndicatorResult::macd)
        .def_readwrite("macd_signal", &IndicatorResult::macd_signal)
        .def_readwrite("bb_upper",    &IndicatorResult::bb_upper)
        .def_readwrite("bb_lower",    &IndicatorResult::bb_lower)
        .def_readwrite("atr_14",      &IndicatorResult::atr_14)
        .def_readwrite("vwap",        &IndicatorResult::vwap);

    py::class_<BacktestConfig>(m, "BacktestConfig")
        .def(py::init<>())
        .def_readwrite("initial_capital", &BacktestConfig::initial_capital)
        .def_readwrite("commission", &BacktestConfig::commission)
        .def_readwrite("slippage", &BacktestConfig::slippage);

    py::class_<Trade>(m, "Trade")
        .def_readwrite("entry_time", &Trade::entry_time)
        .def_readwrite("exit_time", &Trade::exit_time)
        .def_readwrite("entry_price", &Trade::entry_price)
        .def_readwrite("exit_price", &Trade::exit_price)
        .def_readwrite("quantity", &Trade::quantity)
        .def_readwrite("pnl", &Trade::pnl)
        .def_readwrite("direction", &Trade::direction);

    py::class_<BacktestResult>(m, "BacktestResult")
        .def_readwrite("total_return", &BacktestResult::total_return)
        .def_readwrite("annualized_return", &BacktestResult::annualized_return)
        .def_readwrite("sharpe_ratio", &BacktestResult::sharpe_ratio)
        .def_readwrite("max_drawdown", &BacktestResult::max_drawdown)
        .def_readwrite("win_rate", &BacktestResult::win_rate)
        .def_readwrite("profit_factor", &BacktestResult::profit_factor)
        .def_readwrite("total_trades", &BacktestResult::total_trades)
        .def_readwrite("equity_curve", &BacktestResult::equity_curve)
        .def_readwrite("trades", &BacktestResult::trades);

    py::class_<MarketPulseMetrics>(m, "MarketPulseMetrics")
        .def_readwrite("rvol", &MarketPulseMetrics::rvol)
        .def_readwrite("momentum", &MarketPulseMetrics::momentum);

    m.def("compute_indicators",      &compute_indicators);
    m.def("filter_nse_bars",         &filter_nse_bars);
    m.def("compute_pulse",           &compute_pulse);
    m.def("ema_crossover_strategy",  &ema_crossover_strategy);
    m.def("rsi_threshold_strategy",  &rsi_threshold_strategy,
          py::arg("rsi"), py::arg("timestamps"),
          py::arg("oversold")=30.0, py::arg("overbought")=70.0);
    m.def("run_backtest",            &run_backtest);
}
