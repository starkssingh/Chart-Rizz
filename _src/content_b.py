# Model documentation content, part B: Volatility, and Regimes and structure.

B = {
"realised-vol": dict(
  what="Realised volatility measures how much prices have actually moved over a window. The volatility cone puts today's reading in context by showing the normal range for each window length.",
  principle=[
    "Realised volatility is the standard deviation of returns over the last n days, scaled to a yearly figure. It answers one question: how wild has the market been lately?",
    "On its own, a number like 18% means little. The volatility cone computes the historical distribution of volatility for several window lengths, such as 10, 20, 60 and 120 days, and plots today's value against it.",
    "Short windows swing much more than long ones, so the cone is wide at the short end and narrow at the long end. Volatility also tends to drift back towards its typical level."
  ],
  math=[
    ("Annualised realised volatility over n days", r"\hat\sigma_n = \sqrt{\frac{252}{n-1}\sum_{i=1}^{n}(r_i - \bar r)^2}"),
    ("The cone: percentiles of rolling volatility for each window n", r"\{\, q_{10},\ q_{25},\ q_{50},\ q_{75},\ q_{90} \,\}\ \text{of}\ \hat\sigma_n \text{ over history}")
  ],
  reading=[
    "Today's volatility near the top of the cone: moves are unusually large, so stops and position sizes need adjusting.",
    "Near the bottom: unusually calm, and calm periods often end abruptly.",
    "Compare option implied volatility with the cone to judge whether options look cheap or expensive."
  ],
  uses=[
    "Setting stop distances and position sizes for gold and Nifty trades.",
    "Judging whether options are pricing more or less movement than usual.",
    "Giving context to every other analysis: the same signal means more in a calm market."
  ],
  pitfalls=[
    "Short windows are noisy; a 10-day reading can swing a lot on one big day.",
    "Overlapping windows make the cone's percentiles look more precise than they are.",
    "Holidays and contract rolls distort returns if the data isn't cleaned."
  ],
  code='''windows = [10, 20, 60, 120]
cone = pd.DataFrame({w: (logret.rolling(w).std() * np.sqrt(252)).describe(
    percentiles=[.1, .25, .5, .75, .9]) for w in windows}).T
cone["now"] = [logret.iloc[-w:].std() * np.sqrt(252) for w in windows]
print(cone[["min", "25%", "50%", "75%", "max", "now"]].round(3))''',
  related=["ewma", "garch", "range-vol"]),

"ewma": dict(
  what="EWMA volatility is a running volatility estimate that gives more weight to recent days, so it reacts quickly when markets get calmer or wilder. It is the method behind RiskMetrics.",
  principle=[
    "A plain rolling standard deviation treats a move 59 days ago the same as yesterday's, then drops it abruptly when it leaves the window. EWMA fades old information smoothly instead.",
    "Each day, the variance estimate is a blend of yesterday's estimate and yesterday's squared return. The decay factor λ sets the memory; RiskMetrics uses 0.94 for daily data.",
    "The half-life tells you how quickly old shocks fade: with λ = 0.94, a day's influence halves in about 11 days."
  ],
  math=[
    ("EWMA variance update", r"\sigma_t^2 = \lambda\,\sigma_{t-1}^2 + (1-\lambda)\, r_{t-1}^2"),
    ("Half-life in days", r"h = \frac{\ln 0.5}{\ln \lambda}")
  ],
  reading=[
    "A sharp rise in EWMA volatility after a big day shows the market has shifted into a wilder phase.",
    "Use the latest value as tomorrow's volatility forecast; EWMA forecasts the same level for every future day.",
    "A lower λ reacts faster but jumps around more; a higher λ is smoother but slower."
  ],
  uses=[
    "Volatility-targeted position sizing: trade smaller when EWMA volatility rises.",
    "Daily Value at Risk estimates.",
    "Risk-parity weights across gold, equity and bonds."
  ],
  pitfalls=[
    "It assumes volatility never drifts back to a long-run level; GARCH adds that.",
    "A single λ for every market and every period is a simplification.",
    "It reacts to big moves in either direction equally, ignoring the stronger reaction to falls in equities."
  ],
  code='''lam = 0.94
var = np.empty(len(logret))
var[0] = logret.var()
for t in range(1, len(logret)):
    var[t] = lam * var[t - 1] + (1 - lam) * logret.iloc[t - 1] ** 2

ewma_vol = pd.Series(np.sqrt(var * 252), index=logret.index)
print("half-life in days:", round(np.log(0.5) / np.log(lam), 1))''',
  related=["garch", "realised-vol", "var-cvar"]),

"garch": dict(
  what="GARCH models predict tomorrow's volatility from recent shocks and recent volatility, capturing the way calm and turbulent periods cluster. EGARCH and GJR-GARCH add a stronger reaction to falls than to rises.",
  principle=[
    "Big moves tend to follow big moves. GARCH(1,1) says today's variance is a long-run base level plus a share of yesterday's squared shock plus a share of yesterday's variance.",
    "The persistence, α + β, measures how long a volatility shock lasts. Values close to 1 mean shocks fade slowly, which is typical for markets.",
    "Equity markets react more to bad news than good news, the leverage effect. GJR-GARCH adds an extra term for negative shocks; EGARCH models the log of variance. Gold's asymmetry is often weaker, or even reversed in risk-off periods."
  ],
  math=[
    ("Return equation", r"r_t = \mu + \varepsilon_t,\qquad \varepsilon_t = \sigma_t z_t"),
    ("GARCH(1,1)", r"\sigma_t^2 = \omega + \alpha\,\varepsilon_{t-1}^2 + \beta\,\sigma_{t-1}^2"),
    ("GJR term for negative shocks", r"\sigma_t^2 = \omega + (\alpha + \gamma\, \mathbb{1}[\varepsilon_{t-1}<0])\,\varepsilon_{t-1}^2 + \beta\,\sigma_{t-1}^2"),
    ("Long-run variance", r"\bar\sigma^2 = \frac{\omega}{1-\alpha-\beta}")
  ],
  reading=[
    "α + β near 0.98 or 0.99 means volatility shocks persist for weeks.",
    "A significant positive γ confirms that falls raise volatility more than rises.",
    "The forecast path drifts from today's volatility back towards the long-run level."
  ],
  uses=[
    "Volatility forecasts for position sizing and stop placement.",
    "Value at Risk that adapts to current conditions.",
    "An input to option pricing and to comparing realised with implied volatility."
  ],
  pitfalls=[
    "It needs a long sample, ideally 1,000 or more daily returns, for stable estimates.",
    "Normal errors understate tail risk; use a Student-t distribution.",
    "Structural breaks can masquerade as very high persistence."
  ],
  code='''from arch import arch_model

am = arch_model(logret * 100, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t")
res = am.fit(disp="off")          # o=1 adds the GJR term for negative shocks
print(res.summary())
fc = res.forecast(horizon=5)
print("next 5 days, daily vol %:", np.sqrt(fc.variance.iloc[-1]).round(2).tolist())''',
  related=["ewma", "realised-vol", "var-cvar"]),

"range-vol": dict(
  what="Range estimators measure volatility from each bar's open, high, low and close instead of closes alone. They extract more information from the same data, so they need fewer days for a reliable estimate.",
  principle=[
    "Two days can close at the same price, one quietly and one after a wild swing. Close-to-close volatility treats them the same; the high-low range sees the difference.",
    "Parkinson's estimator uses only the high and low. Garman-Klass adds the open and close. Rogers-Satchell stays accurate when the market is trending. Yang-Zhang also accounts for overnight gaps.",
    "Under ideal conditions, Parkinson's estimator is about five times as efficient as close-to-close: 20 days of ranges carry roughly the information of 100 days of closes."
  ],
  math=[
    ("Parkinson", r"\sigma^2_P = \frac{1}{4\ln 2}\left(\ln\frac{H}{L}\right)^2"),
    ("Garman-Klass", r"\sigma^2_{GK} = \tfrac12\left(\ln\frac{H}{L}\right)^2 - (2\ln 2 - 1)\left(\ln\frac{C}{O}\right)^2"),
    ("Rogers-Satchell", r"\sigma^2_{RS} = \ln\frac{H}{C}\ln\frac{H}{O} + \ln\frac{L}{C}\ln\frac{L}{O}")
  ],
  reading=[
    "Range-based volatility above close-to-close volatility means big intraday swings that reversed by the close.",
    "Compare the estimators: large disagreement points to gaps or data problems.",
    "For markets with overnight gaps, prefer Yang-Zhang."
  ],
  uses=[
    "Faster, more accurate volatility for sizing intraday and swing trades.",
    "An alternative to ATR for stop distances.",
    "Volatility for MCX contracts, where overnight gaps from global moves matter."
  ],
  pitfalls=[
    "They assume continuous trading; gaps between sessions bias them low.",
    "A single bad tick in the high or low inflates the estimate.",
    "Low-liquidity bars have ranges that reflect the spread more than true volatility."
  ],
  code='''o, h, l, c = (np.log(ohlc[k]) for k in ["open", "high", "low", "close"])
park = ((h - l) ** 2 / (4 * np.log(2))).rolling(20).mean()
gk = (0.5 * (h - l) ** 2 - (2 * np.log(2) - 1) * (c - o) ** 2).rolling(20).mean()
rs = ((h - c) * (h - o) + (l - c) * (l - o)).rolling(20).mean()
vols = np.sqrt(pd.concat({"parkinson": park, "garman_klass": gk,
                          "rogers_satchell": rs}, axis=1) * 252)
print(vols.tail())''',
  related=["realised-vol", "ewma", "garch"]),

"hmm": dict(
  what="A Hidden Markov Model assumes the market switches between a few hidden regimes, such as calm uptrend, choppy range and high-volatility selloff, each with its own return and volatility. It estimates which regime you are in and how often regimes switch.",
  principle=[
    "You never see the regime directly, only the returns it produces. The HMM learns each regime's typical return and volatility, plus a transition matrix giving the probability of moving from one regime to another each day.",
    "Training uses the Baum-Welch algorithm, a form of expectation-maximisation. After that, the filter gives today's regime probabilities using data up to today, and the Viterbi algorithm finds the most likely regime path through the whole sample.",
    "The diagonal of the transition matrix shows how sticky each regime is. A stay probability of 0.95 means the regime lasts about 20 days on average."
  ],
  math=[
    ("Transition probabilities", r"A_{ij} = P(S_t = j \mid S_{t-1} = i)"),
    ("Returns within each regime", r"r_t \mid S_t = k \;\sim\; \mathcal{N}(\mu_k, \sigma_k^2)"),
    ("Expected days in regime i", r"\mathbb{E}[\text{duration}_i] = \frac{1}{1 - A_{ii}}")
  ],
  reading=[
    "Label each regime by its fitted mean and volatility, for example low-vol up, high-vol down.",
    "Watch the probability of the high-volatility regime: a rising value is an early risk-off warning.",
    "Expected durations tell you whether a regime is worth acting on or too brief to trade."
  ],
  uses=[
    "Switching between trend-following and mean-reversion rules by regime.",
    "Cutting position size when the high-volatility regime's probability rises.",
    "Labelling history for research, such as how a strategy performs in each regime."
  ],
  pitfalls=[
    "The Viterbi path and smoothed probabilities use future data. For trading decisions, use only the filtered probabilities.",
    "Regime numbers can swap between fits, so identify them by their statistics, not by index.",
    "Choosing the number of regimes is a judgement; more regimes fit better and generalise worse."
  ],
  code='''from hmmlearn.hmm import GaussianHMM

X = np.column_stack([logret, logret.rolling(10).std()])[10:]
hmm = GaussianHMM(n_components=3, covariance_type="full",
                  n_iter=500, random_state=7).fit(X)
states = hmm.predict(X)          # Viterbi path: uses the whole sample, for research only
print("mean return and vol by regime:\\n", hmm.means_.round(4))
print("expected days in each regime:", (1 / (1 - np.diag(hmm.transmat_))).round(1))''',
  related=["markov-switching", "change-point", "garch"]),

"markov-switching": dict(
  what="Markov-switching regression lets the parameters of a regression change with a hidden regime. A stock's beta, a mean return or a volatility level can each take different values in calm and stressed markets.",
  principle=[
    "Hamilton's regime-switching model, from 1989, combines a regression with a hidden Markov chain. In each regime the intercept, the slopes and the variance can differ.",
    "It answers questions a single regression can't, such as whether gold's relationship with equities changes during crises, or whether a bank stock's beta rises in selloffs.",
    "Estimation gives the parameters in each regime, the switching probabilities, and the probability of each regime on each day."
  ],
  math=[
    ("Regression with regime-dependent parameters", r"y_t = \alpha_{S_t} + \beta_{S_t} x_t + \sigma_{S_t}\varepsilon_t"),
    ("Regime process", r"P(S_t = j \mid S_{t-1} = i) = p_{ij}")
  ],
  reading=[
    "Compare parameters across regimes: a beta of 0.8 in calm markets and 1.4 in stressed ones is a big risk finding.",
    "The regime probability chart shows when the market switched.",
    "Check which regime number has the higher variance; the numbering itself is arbitrary."
  ],
  uses=[
    "Stock betas to Nifty that change in selloffs.",
    "Gold's hedge behaviour versus equities in calm and crisis periods.",
    "Regime-dependent mean returns for allocation decisions."
  ],
  pitfalls=[
    "Fits can land on local optima; try several starting points.",
    "Smoothed probabilities use future data; use filtered ones for live decisions.",
    "With few regime switches in the sample, the stressed-regime estimates rest on little data."
  ],
  code='''import statsmodels.api as sm

mod = sm.tsa.MarkovRegression(logret * 100, k_regimes=2, switching_variance=True)
res = mod.fit()
print(res.summary())
filtered = res.filtered_marginal_probabilities   # real-time regime probabilities
# check res.params to see which regime has the larger variance''',
  related=["hmm", "rolling-beta", "change-point"]),

"change-point": dict(
  what="Change-point detection finds the dates where a series' behaviour broke: its mean, its volatility or its overall distribution shifted to a new level.",
  principle=[
    "Markets change character after events such as policy shifts, budget announcements or a change in global risk appetite. Change-point methods locate those breaks from the data itself.",
    "Offline methods such as PELT (Pruned Exact Linear Time) find the segmentation that best fits the data, with a penalty on the number of breaks to avoid splitting on noise.",
    "Online methods such as CUSUM watch new data as it arrives and raise an alarm when the cumulative evidence of a shift crosses a threshold."
  ],
  math=[
    ("Penalised segmentation (PELT)", r"\min_{\tau_1 < \dots < \tau_m} \sum_{i=0}^{m} \mathcal{C}\big(y_{\tau_i+1:\tau_{i+1}}\big) + \beta m"),
    ("CUSUM alarm statistic", r"S_t = \max\big(0,\ S_{t-1} + x_t - \mu_0 - k\big),\quad \text{alarm if } S_t > h")
  ],
  reading=[
    "Each detected date is a candidate break; check it against known events.",
    "A larger penalty gives fewer, more confident breaks.",
    "After a break, recompute the statistics that other models rely on, such as volatility or hedge ratios."
  ],
  uses=[
    "Detecting volatility regime shifts in gold or Nifty.",
    "Spotting when a strategy's performance has decayed.",
    "Choosing lookback windows that start after the last break."
  ],
  pitfalls=[
    "Offline methods use the full sample, so their breaks are not known in real time.",
    "The penalty strongly affects the result; test sensitivity.",
    "Volatility clustering can look like many small breaks."
  ],
  code='''import ruptures as rpt

v = (logret ** 2).rolling(5).mean().dropna()     # a smooth proxy for variance
breaks = rpt.Pelt(model="rbf").fit(v.values).predict(pen=10)
print("change points:", [v.index[b].date() for b in breaks[:-1]])''',
  related=["hmm", "markov-switching", "performance"]),

"hurst": dict(
  what="The Hurst exponent measures whether a series tends to keep going in the same direction, wander randomly, or snap back. It helps decide between trend-following and mean-reversion.",
  principle=[
    "For a random walk, the typical distance travelled grows with the square root of time, which gives H = 0.5.",
    "If moves tend to continue, distance grows faster than that and H is above 0.5: a trending, persistent series. If moves tend to reverse, H is below 0.5: a mean-reverting series.",
    "A simple estimate fits how the spread of price changes grows with the lag, on a log-log scale. The slope of that line is H."
  ],
  math=[
    ("Scaling of price changes with lag τ", r"\operatorname{Std}(x_{t+\tau} - x_t) \propto \tau^{H}"),
    ("Rescaled range form", r"\mathbb{E}\!\left[\frac{R(n)}{S(n)}\right] \propto n^{H}")
  ],
  reading=[
    "H near 0.5: no exploitable memory at this scale.",
    "H clearly above 0.5: trend-following rules have more to work with.",
    "H clearly below 0.5, for example on a pairs spread: mean-reversion rules fit."
  ],
  uses=[
    "Choosing trend or mean-reversion rules for an instrument and timeframe.",
    "Checking that a pairs spread is genuinely mean-reverting.",
    "Comparing gold's character on intraday and daily timeframes."
  ],
  pitfalls=[
    "Estimates are noisy and biased in small samples.",
    "Different methods and lag ranges give different values.",
    "Short-term autocorrelation can distort the estimate of long memory."
  ],
  code='''def hurst(series, lags=range(2, 100)):
    x = np.log(series.values)
    tau = [np.std(x[lag:] - x[:-lag]) for lag in lags]
    return np.polyfit(np.log(list(lags)), np.log(tau), 1)[0]

print("gold Hurst exponent:", round(hurst(px), 2))''',
  related=["ornstein-uhlenbeck", "acf-pacf", "spectral"]),

"spectral": dict(
  what="Spectral analysis looks for repeating cycles in a series by breaking it into waves of different frequencies. Wavelets do the same but also show when in time each cycle was present.",
  principle=[
    "The periodogram measures how much of a series' variation comes from each frequency. A genuine cycle shows up as a peak well above the background.",
    "Price levels produce a misleading picture dominated by low frequencies, so analyse returns. Most claimed price cycles don't survive a proper significance test.",
    "Wavelets split a series into components at different time scales, such as daily noise and multi-week swings, while keeping track of time. That makes them useful for markets whose cycles come and go."
  ],
  math=[
    ("Periodogram at frequency f", r"I(f) = \frac{1}{n}\left|\sum_{t=1}^{n} x_t\, e^{-2\pi i f t}\right|^2"),
    ("Period of a peak", r"\text{period} = \frac{1}{f}")
  ],
  reading=[
    "Compare peaks against what random noise would produce before calling them cycles.",
    "Strong intraday cycles in volume and volatility are real and stable; cycles in daily returns rarely are.",
    "In wavelet plots, look for patterns that persist across time, not one-off bursts."
  ],
  uses=[
    "Measuring intraday seasonality in volume and volatility.",
    "Testing claimed market cycles before trading them.",
    "Multi-scale analysis, such as how gold and the dollar relate over days versus months."
  ],
  pitfalls=[
    "Spurious peaks are common; always test significance.",
    "Edge effects distort wavelet estimates near the start and end of the data.",
    "Wavelet denoising that uses the whole series leaks future data into past values."
  ],
  code='''from scipy.signal import periodogram
import pywt

f, power = periodogram(logret.values, detrend="constant")
top = np.argsort(power[1:])[-3:] + 1
print("strongest cycles, in days:", (1 / f[top]).round(1))
coeffs = pywt.wavedec(logret.values, "db4", level=4)   # components by time scale''',
  related=["decomposition", "hurst", "acf-pacf"]),
}
