/* The model catalogue: one place for every analysis on the site.
   live: path to a working tool; otherwise the model links to its coming-soon page. */
window.CR_MODELS = [
  { group: "Foundations", items: [
    ["returns", "Returns and log returns", "Turn prices into returns, and see why log returns add up neatly over time."],
    ["stationarity", "Stationarity tests (ADF, KPSS)", "Check whether a series has a stable mean and variance before you model it."],
    ["acf-pacf", "ACF and PACF", "Measure how much today's move depends on past moves, lag by lag."],
    ["decomposition", "Decomposition (STL)", "Split a series into trend, seasonality and noise."],
    ["moving-averages", "Moving averages and EMA", "Smooth prices and measure how fast each average reacts."],
    ["holt-winters", "Exponential smoothing (Holt-Winters)", "Forecast with level, trend and seasonal components that update as data arrives."]
  ]},
  { group: "Forecasting models", items: [
    ["arma", "AR, MA and ARMA", "The building blocks of time series forecasting, fitted to real prices."],
    ["arima", "ARIMA and SARIMA", "Forecast non-stationary and seasonal series, with honest error bands."],
    ["var", "VAR for several assets", "Model how gold, the rupee and Nifty move together and feed into each other."],
    ["cointegration", "Cointegration and pairs trading", "Find pairs that drift apart and come back, and test the spread."],
    ["kalman", "Kalman filter", "Track a hedge ratio or trend that changes over time."],
    ["granger", "Granger causality", "Test whether one market's past helps predict another's future."]
  ]},
  { group: "Volatility", items: [
    ["realised-vol", "Realised volatility and the volatility cone", "See whether today's volatility is high or low for this time horizon."],
    ["ewma", "EWMA (RiskMetrics)", "A volatility estimate that weights recent days more."],
    ["garch", "GARCH, EGARCH and GJR", "Model volatility clustering and the bigger reaction to bad news."],
    ["range-vol", "Range estimators (Parkinson, Garman-Klass)", "Estimate volatility from high, low, open and close, not just closes."]
  ]},
  { group: "Regimes and structure", items: [
    ["hmm", "Hidden Markov Models", "Label each period as trending, ranging or volatile, and see how regimes switch."],
    ["markov-switching", "Markov-switching regression", "Let a model's behaviour change when the market's regime changes."],
    ["change-point", "Change-point detection", "Find the dates where a series' behaviour broke."],
    ["hurst", "Hurst exponent", "Measure whether a market tends to trend or to snap back."],
    ["spectral", "Spectral analysis and wavelets", "Look for cycles hidden in price data, and check whether they're real."]
  ]},
  { group: "Simulation and risk", items: [
    ["gbm", "Monte Carlo with GBM", "Simulate thousands of possible price paths from an asset's volatility."],
    ["trade-monte-carlo", "Trade Monte Carlo and bootstrap", "Replay a strategy thousands of times to see its range of outcomes.", "lab/monte-carlo.html"],
    ["jump-diffusion", "Jump diffusion", "Add sudden gaps to price simulations, as real markets have."],
    ["ornstein-uhlenbeck", "Ornstein-Uhlenbeck mean reversion", "Model a spread that pulls back to its average, and how fast."],
    ["var-cvar", "VaR and CVaR", "Estimate how much you could lose on a bad day, and on the worst days."],
    ["copulas", "Copulas", "Model how assets crash together in the tails, not just on average."]
  ]},
  { group: "Machine learning", items: [
    ["rolling-beta", "Rolling regression and beta", "Track how an asset's sensitivity to the market changes over time."],
    ["tree-models", "Tree models with walk-forward testing", "Random forests and gradient boosting, tested the way markets actually unfold."],
    ["deep-learning", "LSTM and Transformers, honestly", "What deep learning can and cannot do on price data."],
    ["overfitting", "Overfitting and the deflated Sharpe ratio", "Check whether a backtest's Sharpe ratio survives the number of ideas you tried."]
  ]},
  { group: "Portfolio analysis", items: [
    ["mean-variance", "Mean-variance optimisation", "Find the mix of assets with the best return for the risk you accept."],
    ["efficient-frontier", "Efficient frontier", "See every best-possible portfolio on one curve, and where yours sits."],
    ["risk-parity", "Minimum variance and risk parity", "Build portfolios where each asset contributes equal risk."],
    ["black-litterman", "Black-Litterman", "Blend market weights with your own views in a disciplined way."],
    ["correlation-clustering", "Correlation and hierarchical clustering", "Group holdings by how they really move, and spot hidden concentration."],
    ["performance", "Rolling Sharpe and drawdown analytics", "Track a portfolio's risk-adjusted return and drawdowns over time."],
    ["factor-exposure", "Factor exposure (CAPM, Fama-French)", "Measure how much of your return comes from market, size and value."]
  ]}
];
