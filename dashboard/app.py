from dash import Dash, dcc, html, callback, Output, Input, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import sqlite3
import yfinance as yf
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from models.predict import predict_future_prices
from data.normalizer import prepare_features
import quantedge_engine as qe

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], title="QuantEdge Portal")

app.index_string = '''
<!DOCTYPE html>
<html data-theme="dark">
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
    </head>
    <body style="margin: 0;">
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

NIFTY_50 = ['RELIANCE.NS', 'HDFCBANK.NS', 'TCS.NS', 'INFY.NS', 'ITC.NS', 'SBIN.NS']

def load_candles(symbol, interval='1d'):
    try:
        conn = sqlite3.connect("quantedge.db")
        df = pd.read_sql(f"SELECT * FROM candles WHERE symbol='{symbol}' AND interval='{interval}' ORDER BY timestamp", conn)
        conn.close()
        if not df.empty:
            df['date'] = pd.to_datetime(df['timestamp'], unit='s')
        return df
    except:
        return pd.DataFrame()

app.layout = html.Div([
    dcc.Interval(id='ticker-interval', interval=30*1000, n_intervals=0), # 30s
    html.Div(id='live-ticker-container'),
    
    dbc.Container([
        dbc.Row([
            dbc.Col(html.H2("Q-Edge", style={'fontWeight': 'bold', 'color': 'var(--text-main)', 'margin': '24px 0'}), width=3),
            dbc.Col(
                dcc.Dropdown(id='search-bar', placeholder="Search for a company, asset or index...",
                             options=[{'label': s, 'value': s} for s in NIFTY_50], value='RELIANCE.NS',
                             className="searchbar-custom", clearable=False),
                width=6, style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center'}
            ),
            dbc.Col(
                dbc.Checklist(options=[{"label": "Dark Mode", "value": "dark"}], value=["dark"], id="theme-switch", switch=True, inline=True, style={'color':'var(--text-main)'}),
                width=3, style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'flex-end'}
            )
        ]),
        
        dcc.Tabs(id='portal-tabs', value='summary', className='custom-tabs', children=[
            dcc.Tab(label='Market Summary', value='summary', className='custom-tab', selected_className='custom-tab--selected'),
            dcc.Tab(label='Predictor Terminal', value='predictor', className='custom-tab', selected_className='custom-tab--selected'),
            dcc.Tab(label='Trade Journal', value='journal', className='custom-tab', selected_className='custom-tab--selected')
        ]),
        
        html.Div(id='tab-content')
    ], fluid=True, style={'padding': '0 40px'})
], id='app-wrapper')

app.clientside_callback(
    """
    function(theme_switch_val) {
        let theme = theme_switch_val.includes("dark") ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', theme);
        return window.dash_clientside.no_update;
    }
    """,
    Output('theme-switch', 'id'),
    Input('theme-switch', 'value')
)

@callback(Output('live-ticker-container', 'children'), Input('ticker-interval', 'n_intervals'))
def update_ticker(n):
    text_blocks = []
    # Hybrid 1: Live YFinance Web
    try:
        y_data = yf.download(['^NSEI', '^BSESN', '^NSEBANK'], period="2d", interval="1h", progress=False)
        last_prices = dict(zip(['^NSEI', '^BSESN', '^NSEBANK'], y_data.iloc[-1]['Close'].values))
        prev_prices = dict(zip(['^NSEI', '^BSESN', '^NSEBANK'], y_data.iloc[-2]['Close'].values))
        for sym, name in [('^NSEI', 'NIFTY 50'), ('^BSESN', 'SENSEX'), ('^NSEBANK', 'NIFTY BANK')]:
            lp = last_prices.get(sym, 0)
            pp = prev_prices.get(sym, 0)
            diff = lp - pp
            cls = "ticker-gain" if diff >= 0 else "ticker-loss"
            sign = "+" if diff >= 0 else ""
            if pd.notna(lp):
                text_blocks.append(html.Div([html.Span(f"{name}: "), html.Span(f"₹{lp:.1f} ({sign}{diff:.1f})", className=cls)], className='ticker-item'))
    except Exception as e:
        text_blocks.append(html.Div([html.Span("LIVE DATA FAILED: " + str(e))], className='ticker-item'))
    
    # Hybrid 2: SQLite Local DB
    try:
        conn = sqlite3.connect("quantedge.db")
        recent = pd.read_sql("SELECT symbol, close FROM candles GROUP BY symbol HAVING timestamp = MAX(timestamp) LIMIT 5", conn)
        conn.close()
        for _, row in recent.iterrows():
            text_blocks.append(html.Div([html.Span(f"{row['symbol']}: "), html.Span(f"₹{row['close']:.1f}", className='ticker-gain')], className='ticker-item'))
    except:
        pass
        
    return html.Div(html.Div(text_blocks, className="ticker-content"), className="ticker-wrap")

@callback(
    Output('tab-content', 'children'),
    Input('portal-tabs', 'value'),
    Input('search-bar', 'value'),
    Input('theme-switch', 'value')
)
def render_tab_content(tab, search_sym, theme_switches):
    theme = 'dark' if 'dark' in theme_switches else 'light'
    bg_color = '#151c22' if theme == 'dark' else '#FFFFFF'
    text_color = '#FFFFFF' if theme == 'dark' else '#1F1F1F'
    sym = search_sym if search_sym else 'RELIANCE.NS'

    if tab == 'summary':
        cols = []
        for s in NIFTY_50[:4]:
            df = load_candles(s, '1d')
            if df.empty: continue
            
            fig = px.line(df.iloc[-30:], x='date', y='close')
            diff = df['close'].iloc[-1] - df['close'].iloc[-2] if len(df)>1 else 0
            color = '#00d09c' if diff >= 0 else '#eb5b3c'
            fig.update_traces(line_color=color, line_width=2)
            fig.update_layout(showlegend=False, xaxis=dict(visible=False), yaxis=dict(visible=False), margin=dict(l=0,r=0,t=0,b=0), plot_bgcolor=bg_color, paper_bgcolor=bg_color, height=60, hovermode=False)
            
            cols.append(dbc.Col(
                html.Div([
                    html.Div(s.replace('.NS', ''), style={'fontWeight': 'bold', 'fontSize': '16px', 'color': text_color}),
                    html.Div(f"₹{df['close'].iloc[-1]:.2f}", style={'fontSize': '20px', 'color': color, 'fontWeight': '500', 'paddingBottom': '8px'}),
                    dcc.Graph(figure=fig, config={'displayModeBar': False})
                ], className="glass-card"), width=3
            ))
        return dbc.Row(cols, className="g-4")

    elif tab == 'predictor':
        df = load_candles(sym, '1d')
        if df.empty: return html.Div("No data for Predictor.", style={'color': 'red'})

        df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()
        df['ema_50'] = df['close'].ewm(span=50, adjust=False).mean()
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df['rsi_14'] = 100 - (100 / (1 + (gain / loss)))
        
        # CRITICAL CONSTRAINT: Retain 13 features perfectly.
        df['macd'] = df['close'].ewm(span=12, adjust=False).mean() - df['close'].ewm(span=26, adjust=False).mean()
        sma_20 = df['close'].rolling(window=20).mean()
        std_20 = df['close'].rolling(window=20).std()
        df['bb_upper'] = sma_20 + (std_20 * 2)
        df['bb_lower'] = sma_20 - (std_20 * 2)

        feats = prepare_features(df)
        signal, conf, future_prices = "HOLD", 0.5, []
        if not feats.empty:
            latest = feats.iloc[-1].values
            future_prices, margin, signal, conf = predict_future_prices(df['close'].iloc[-1], latest)

        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.02, row_heights=[0.80, 0.20])
        fig.add_trace(go.Candlestick(
            x=df['date'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name=sym,
            increasing_line_color='#00d09c', increasing_fillcolor='#00d09c', 
            decreasing_line_color='#eb5b3c', decreasing_fillcolor='#eb5b3c'
        ), row=1, col=1)
        
        if future_prices:
            last_date = df['date'].iloc[-1]
            fd = pd.date_range(start=last_date, periods=len(future_prices)+1, freq='1D')[1:]
            fig.add_trace(go.Scatter(x=fd, y=future_prices, line=dict(color='#5367ff', width=2, dash='dot')), row=1, col=1)

        fig.add_trace(go.Scatter(x=df['date'], y=df['rsi_14'], line=dict(color='#a855f7', width=1)), row=2, col=1)

        fig.update_layout(
            plot_bgcolor=bg_color, paper_bgcolor=bg_color, xaxis_rangeslider_visible=False, 
            margin=dict(l=0, r=0, t=10, b=0), showlegend=False, font=dict(color=text_color, size=11)
        )
        fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=False)
        fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=True, row=2, col=1)
        fig.update_yaxes(showgrid=False, zeroline=False, tickprefix="₹", row=1, col=1)

        color = "#00d09c" if signal == "BUY" else "#eb5b3c" if signal == "SELL" else "#9ca3af"
        conf_pct = conf * 100
        pie = go.Figure(go.Pie(values=[conf_pct, 100 - conf_pct], 
            marker=dict(colors=[color, 'rgba(128,128,128,0.1)']), hole=0.85, textinfo='none', hoverinfo='none', sort=False))
        pie.update_layout(showlegend=False, plot_bgcolor=bg_color, paper_bgcolor=bg_color, margin=dict(t=0,b=0,l=0,r=0),
            annotations=[dict(text=f"<b>{signal}</b><br><span style='font-size:12px'>{conf_pct:.0f}%</span>", x=0.5, y=0.5, showarrow=False, font=dict(color=color, size=18))])

        return dbc.Row([
            dbc.Col([html.Div([html.Div(f"{sym} Predictor", className="title-header"), dcc.Graph(figure=fig, style={'height': 'calc(100vh - 250px)'}, config={'displayModeBar': False})], className="glass-card")], width=10, style={'padding': '0 8px 0 0'}),
            dbc.Col([html.Div([html.Div("AI Model", className="text-muted", style={'textAlign': 'center', 'marginBottom': '12px'}), dcc.Graph(figure=pie, style={'height': '180px'}, config={'displayModeBar': False})], className="glass-card")], width=2, style={'padding': '0 0 0 8px'})
        ], className="m-0", style={'height':'100%'})

    elif tab == 'journal':
        try:
            conn = sqlite3.connect("quantedge.db")
            # Create if not exists just in case
            conn.execute('''CREATE TABLE IF NOT EXISTS trade_journal 
                         (id INTEGER PRIMARY KEY, symbol TEXT, type TEXT, price REAL, qty INTEGER, pnl REAL, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
            trades = pd.read_sql("SELECT * FROM trade_journal ORDER BY timestamp DESC", conn)
            conn.close()
        except Exception as e:
            trades = pd.DataFrame(columns=['id', 'symbol', 'type', 'price', 'qty', 'pnl', 'timestamp'])
            
        if trades.empty:
            return html.Div([
                html.H4("No Trades Found", style={'color': text_color, 'textAlign': 'center', 'marginTop': '50px'})
            ], className="glass-card")
            
        rows = []
        for _, t in trades.iterrows():
            c = "var(--primary-green)" if t['pnl'] > 0 else "var(--alert-red)" if t['pnl'] < 0 else "var(--text-main)"
            rows.append(html.Tr([
                html.Td(t['timestamp']), html.Td(t['symbol']), html.Td(t['type']), html.Td(f"₹{t['price']}"), html.Td(t['qty']), html.Td(f"₹{t['pnl']}", style={'color':c})
            ]))
            
        return html.Div(html.Table([html.Thead(html.Tr([html.Th(c) for c in ['Date', 'Symbol', 'Type', 'Price', 'Volume', 'PnL']])), html.Tbody(rows)], className="pulse-table"), className="glass-card")

    return html.Div()

if __name__ == '__main__':
    app.run(debug=True)
