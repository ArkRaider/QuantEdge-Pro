#include "indicators.hpp"
#include <ta_libc.h>

IndicatorResult compute_indicators(const std::vector<OHLCVBar>& bars) {
    int n = bars.size();
    std::vector<double> close(n), high(n), low(n), volume(n);

    for (int i = 0; i < n; ++i) {
        close[i]  = bars[i].close;
        high[i]   = bars[i].high;
        low[i]    = bars[i].low;
        volume[i] = bars[i].volume;
    }

    static bool ta_initialized = false;
    if (!ta_initialized) {
        TA_Initialize();
        ta_initialized = true;
    }


    IndicatorResult result;
    if (n == 0) return result;
    
    result.ema_20.resize(n, 0.0);
    result.rsi_14.resize(n, 0.0);
    result.macd.resize(n, 0.0);
    result.macd_signal.resize(n, 0.0);
    result.macd_hist.resize(n, 0.0);
    result.bb_upper.resize(n, 0.0);
    result.bb_mid.resize(n, 0.0);
    result.bb_lower.resize(n, 0.0);
    result.atr_14.resize(n, 0.0);
    result.ema_50.resize(n, 0.0);
    result.ema_200.resize(n, 0.0);

    int out_begin, out_count;

    TA_EMA(0, n-1, close.data(), 20, &out_begin, &out_count,
           result.ema_20.data() + out_begin);
    TA_EMA(0, n-1, close.data(), 50, &out_begin, &out_count,
           result.ema_50.data() + out_begin);
    TA_EMA(0, n-1, close.data(), 200, &out_begin, &out_count,
           result.ema_200.data() + out_begin);
    TA_RSI(0, n-1, close.data(), 14, &out_begin, &out_count,
           result.rsi_14.data() + out_begin);
    TA_MACD(0, n-1, close.data(), 12, 26, 9, &out_begin, &out_count,
            result.macd.data() + out_begin,
            result.macd_signal.data() + out_begin,
            result.macd_hist.data() + out_begin);
    TA_BBANDS(0, n-1, close.data(), 20, 2, 2, TA_MAType_SMA,
              &out_begin, &out_count,
              result.bb_upper.data() + out_begin,
              result.bb_mid.data() + out_begin,
              result.bb_lower.data() + out_begin);
    TA_ATR(0, n-1, high.data(), low.data(), close.data(), 14,
           &out_begin, &out_count,
           result.atr_14.data() + out_begin);

    return result;
}

#include <ctime>

std::vector<OHLCVBar> filter_nse_bars(const std::vector<OHLCVBar>& bars) {
    std::vector<OHLCVBar> result;
    for (const auto& bar : bars) {
        // Shift to IST (UTC+5:30 = 19800 seconds)
        time_t t = bar.timestamp + 19800; 
        struct tm* tm_info = gmtime(&t);
        int hour = tm_info->tm_hour;
        int min = tm_info->tm_min;
        int time_in_mins = hour * 60 + min;
        
        // NSE hours: 09:15 to 15:30
        if (time_in_mins >= (9 * 60 + 15) && time_in_mins <= (15 * 60 + 30)) {
            result.push_back(bar);
        }
    }
    return result;
}

MarketPulseMetrics compute_pulse(const std::vector<OHLCVBar>& bars) {
    MarketPulseMetrics pulse{0.0, 0.0};
    int n = bars.size();
    if (n < 20) return pulse;

    double sum_vol = 0;
    for (int i = n - 20; i < n; i++) {
        sum_vol += bars[i].volume;
    }
    double avg_vol = sum_vol / 20.0;
    pulse.rvol = (avg_vol > 0) ? (bars[n - 1].volume / avg_vol) : 0.0;

    double p0 = bars[n - 14].close; // 14 period momentum
    pulse.momentum = (p0 > 0) ? ((bars[n - 1].close / p0) - 1.0) : 0.0;
    
    return pulse;
}
