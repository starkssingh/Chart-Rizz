# Model documentation content, part A: Foundations and Forecasting models.
# Each entry: what, principle (paragraphs), math [(label, latex)], reading, uses, pitfalls, code, related.

A = {
"returns": dict(
  what="Returns turn a price series into the thing traders actually care about: how much you made or lost in each period, in a form you can compare across assets and add up over time.",
  principle=[
    "A move of ₹500 means something very different for a 1-gram Gold Petal contract and a Nifty future. Returns express every move as a percentage, so gold, silver, Nifty and a single stock sit on the same scale.",
    "There are two kinds. Simple returns are the everyday percentage change. Log returns are the natural log of the price ratio; for small moves the two are almost identical, but log returns add up neatly across time, which is why most models in this library use them.",
    "Volatility, the standard deviation of returns, is the first statistic every other model builds on. Daily volatility scales to yearly volatility by the square root of the number of trading days."
  ],
  math=[
    ("Simple return", r"R_t = \frac{P_t}{P_{t-1}} - 1"),
    ("Log return", r"r_t = \ln\frac{P_t}{P_{t-1}}"),
    ("Log returns add over time", r"\ln\frac{P_T}{P_0} = \sum_{t=1}^{T} r_t"),
    ("Annualised volatility", r"\sigma_{\text{year}} \approx \sigma_{\text{day}}\sqrt{252}")
  ],
  reading=[
    "Daily gold log returns usually sit within a fraction of a percent; a day of 2% or more is a big move worth investigating.",
    "Compare annualised volatility across instruments before sizing positions: the more volatile one needs a smaller position for the same rupee risk.",
    "The sum of daily log returns equals the log of the total price change, which is a quick check that your data is clean."
  ],
  uses=[
    "The input to every model on this site, from GARCH to portfolio optimisation.",
    "Comparing gold, silver, Nifty and stocks on one scale.",
    "Position sizing: rupee risk divided by price volatility.",
    "Spotting data errors: a 40% one-day move in gold is a bad tick or a contract roll, not a market event."
  ],
  pitfalls=[
    "Log returns add over time but not across assets in a portfolio; use simple returns to combine holdings.",
    "MCX futures expire, so a raw series jumps at each roll. Build a continuous, roll-adjusted series first.",
    "Stock prices need adjusting for splits, bonuses and dividends, or you'll see fake crashes."
  ],
  code='''import numpy as np, pandas as pd

px = pd.read_csv("gold.csv", index_col=0, parse_dates=True)["close"]
simple = px.pct_change().dropna()
logret = np.log(px).diff().dropna()

print("annualised volatility:", round(logret.std() * np.sqrt(252), 4))
print("sum of log returns:", round(logret.sum(), 4),
      "= log total change:", round(np.log(px.iloc[-1] / px.iloc[0]), 4))''',
  related=["stationarity", "realised-vol", "acf-pacf"]),

"stationarity": dict(
  what="Stationarity tests check whether a series keeps the same average and spread over time. Most time series models assume it, so this is the gate every series has to pass first.",
  principle=[
    "A stationary series wanders around a stable mean with a stable spread. Prices usually aren't stationary: they drift to new levels and never have to come back. Returns usually are.",
    "The Augmented Dickey-Fuller (ADF) test asks whether the series has a unit root, meaning shocks never fade. Its starting assumption is non-stationary, so a small p-value is evidence of stationarity.",
    "The KPSS test flips the question: it starts from stationary and looks for evidence against it. Running both gives a clearer answer than either alone."
  ],
  math=[
    ("ADF regression; the test asks whether γ = 0", r"\Delta y_t = \alpha + \beta t + \gamma y_{t-1} + \sum_{i=1}^{p} \delta_i \Delta y_{t-i} + \varepsilon_t"),
    ("Weak stationarity", r"\mathbb{E}[y_t] = \mu,\quad \operatorname{Var}(y_t) = \sigma^2,\quad \operatorname{Cov}(y_t, y_{t-k}) = \gamma_k")
  ],
  reading=[
    "ADF p-value below 0.05 and KPSS p-value above 0.05: treat the series as stationary.",
    "ADF high and KPSS low: non-stationary. Difference it (use returns, not prices) and test again.",
    "Both reject or both fail to reject: the evidence is mixed. Look for a structural break or try a longer sample."
  ],
  uses=[
    "Deciding whether to model gold's price level or its returns.",
    "Checking that a pairs-trading spread actually mean-reverts before you trade it.",
    "Screening features for machine learning, where non-stationary inputs give misleading fits."
  ],
  pitfalls=[
    "A one-time structural break, such as a policy change, can make a stationary series look non-stationary.",
    "With short samples, ADF has little power and often fails to reject even when the series is stationary.",
    "Results depend on the lag length and on whether you include a trend term."
  ],
  code='''from statsmodels.tsa.stattools import adfuller, kpss

for name, s in [("log price", np.log(px)), ("log returns", logret)]:
    adf_p = adfuller(s, autolag="AIC")[1]
    kpss_p = kpss(s, regression="c", nlags="auto")[1]
    print(f"{name:12s} ADF p={adf_p:.3f}   KPSS p={kpss_p:.3f}")''',
  related=["returns", "cointegration", "arima"]),

"acf-pacf": dict(
  what="The autocorrelation function (ACF) measures how much today's value is related to values 1, 2, 3 or more periods ago. The partial autocorrelation (PACF) shows the same thing with the shorter lags' influence removed.",
  principle=[
    "If returns had memory, yesterday's move would tell you something about today's. The ACF measures that link at each lag; for most liquid markets it is close to zero, which is the statistical face of an efficient market.",
    "Squared or absolute returns tell a different story. Their ACF stays positive for weeks, because big moves cluster together. That is volatility clustering, the reason GARCH exists.",
    "The PACF isolates the direct effect of each lag. It is the classic tool for choosing the order of an AR model."
  ],
  math=[
    ("Autocorrelation at lag k", r"\rho_k = \frac{\operatorname{Cov}(r_t, r_{t-k})}{\operatorname{Var}(r_t)}"),
    ("Approximate 95% band for zero correlation", r"\pm \frac{1.96}{\sqrt{n}}"),
    ("Ljung-Box test of the first h lags together", r"Q = n(n+2)\sum_{k=1}^{h}\frac{\hat\rho_k^2}{n-k}")
  ],
  reading=[
    "Bars inside the shaded band are consistent with zero correlation.",
    "One bar out of 20 will cross the band by chance, so look for patterns, not single spikes.",
    "For ARMA order: a PACF that cuts off after lag p suggests AR(p); an ACF that cuts off after lag q suggests MA(q)."
  ],
  uses=[
    "Checking whether gold or Nifty returns carry any short-term predictability.",
    "Confirming volatility clustering before fitting GARCH.",
    "Checking a model's residuals: good residuals look like noise.",
    "Spotting bid-ask bounce in intraday data, which shows up as negative lag-1 autocorrelation."
  ],
  pitfalls=[
    "With many lags you'll find some significant ones by luck alone.",
    "ACF only sees linear links; non-linear dependence can hide behind near-zero bars.",
    "A tiny but significant autocorrelation is often too small to trade after costs."
  ],
  code='''from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.stats.diagnostic import acorr_ljungbox

plot_acf(logret, lags=30)
plot_pacf(logret, lags=30)
plot_acf(logret**2, lags=30)        # volatility clustering shows up here
print(acorr_ljungbox(logret, lags=[10, 20]))''',
  related=["arma", "garch", "returns"]),

"decomposition": dict(
  what="Decomposition splits a series into a slow trend, a repeating seasonal pattern and the leftover noise, so you can see each part on its own.",
  principle=[
    "Many series mix several things at once: a long-run drift, a pattern that repeats every year or every day, and random noise. Separating them makes each one easier to study and model.",
    "STL (Seasonal-Trend decomposition using LOESS) does this with local smoothing. It is robust to outliers and lets the seasonal pattern change slowly over the years.",
    "For prices, the seasonal part is usually small. For volume, volatility and physical demand, such as Indian gold buying around Akshaya Tritiya, Dhanteras and the wedding season, it can be large."
  ],
  math=[
    ("Additive decomposition", r"y_t = T_t + S_t + R_t"),
    ("Multiplicative form, made additive with logs", r"\ln y_t = \ln T_t + \ln S_t + \ln R_t"),
    ("Strength of seasonality", r"F_S = \max\!\left(0,\, 1 - \frac{\operatorname{Var}(R_t)}{\operatorname{Var}(S_t + R_t)}\right)")
  ],
  reading=[
    "Seasonal strength near 0 means no useful seasonality; near 1 means the pattern dominates the noise.",
    "Check whether the seasonal pattern is stable across years before trusting it.",
    "The remainder should look like noise; structure left in it means the decomposition missed something."
  ],
  uses=[
    "Measuring gold's festive-season pattern in India.",
    "Removing time-of-day patterns from intraday volume and volatility.",
    "De-seasonalising a series before forecasting it."
  ],
  pitfalls=[
    "Seasonality in prices is often weak and disappears once traders notice it.",
    "Trend estimates near the end of the series change as new data arrives.",
    "You must choose the period yourself: 12 for monthly data with a yearly cycle, the number of bars per session for intraday data."
  ],
  code='''from statsmodels.tsa.seasonal import STL

monthly = np.log(px).resample("ME").last()
res = STL(monthly, period=12, robust=True).fit()
res.plot()

strength = max(0, 1 - res.resid.var() / (res.seasonal + res.resid).var())
print("seasonal strength:", round(strength, 2))''',
  related=["holt-winters", "spectral", "moving-averages"]),

"moving-averages": dict(
  what="Moving averages smooth prices by averaging recent values. The exponential moving average (EMA) weights recent prices more, so it reacts faster than a simple average.",
  principle=[
    "A simple moving average (SMA) gives equal weight to the last n prices. It is smooth but slow: its centre of mass sits about (n−1)/2 bars in the past, which is its lag.",
    "An EMA updates with each new price, mixing in a fraction α of it. Recent prices count more, so it lags less for the same smoothness.",
    "Every moving average trades smoothness for lag. Faster averages catch turns earlier but give more false signals in choppy markets."
  ],
  math=[
    ("Simple moving average", r"\text{SMA}_t = \frac{1}{n}\sum_{i=0}^{n-1} P_{t-i}"),
    ("Exponential moving average", r"\text{EMA}_t = \alpha P_t + (1-\alpha)\,\text{EMA}_{t-1},\qquad \alpha = \frac{2}{n+1}"),
    ("Lag of a simple moving average", r"\text{lag} \approx \frac{n-1}{2}\ \text{bars}")
  ],
  reading=[
    "Price above a rising average signals an uptrend; below a falling one, a downtrend.",
    "A fast EMA crossing a slow EMA marks a change in short-term trend.",
    "Many crossovers in a short span mean the market is ranging, where trend signals fail."
  ],
  uses=[
    "Trend filters, such as only taking longs while price is above the 50-period EMA.",
    "Crossover entries, such as the 11 and 21 EMA cross.",
    "Dynamic support and resistance on pullbacks.",
    "Smoothing inputs for other indicators and models."
  ],
  pitfalls=[
    "Whipsaws: in a sideways market with low ADX, crossovers fire constantly and lose.",
    "Tuning the periods on past data overfits easily; test them on unseen data.",
    "Every average lags, so entries arrive after the move has started."
  ],
  code='''ema11 = px.ewm(span=11, adjust=False).mean()
ema21 = px.ewm(span=21, adjust=False).mean()
sma50 = px.rolling(50).mean()

trend_up = (ema11 > ema21).astype(int)       # 1 while the fast EMA is above the slow
print("crossovers:", int(trend_up.diff().abs().sum()))''',
  related=["holt-winters", "kalman", "decomposition"]),

"holt-winters": dict(
  what="Holt-Winters exponential smoothing forecasts a series by tracking three things that update with each new value: its level, its trend and its seasonal pattern.",
  principle=[
    "Simple exponential smoothing keeps a running estimate of the level. Holt added a running estimate of the trend, and Winters added a seasonal term that repeats every m periods.",
    "Each component updates by blending the newest information with its previous value, controlled by a smoothing weight between 0 and 1. Larger weights react faster.",
    "A damped trend gradually flattens the trend in the forecast, which is usually more realistic for financial series than extending a straight line forever."
  ],
  math=[
    ("Level", r"\ell_t = \alpha (y_t - s_{t-m}) + (1-\alpha)(\ell_{t-1} + b_{t-1})"),
    ("Trend", r"b_t = \beta(\ell_t - \ell_{t-1}) + (1-\beta)\, b_{t-1}"),
    ("Season", r"s_t = \gamma(y_t - \ell_{t-1} - b_{t-1}) + (1-\gamma)\, s_{t-m}"),
    ("Forecast h steps ahead (h ≤ m)", r"\hat y_{t+h} = \ell_t + h\, b_t + s_{t+h-m}")
  ],
  reading=[
    "Fitted smoothing weights near 1 mean the series changes fast; near 0, it is stable.",
    "Compare the forecast error with a naive forecast (tomorrow equals today). If it isn't better, the model adds nothing.",
    "Forecast intervals widen with the horizon; long forecasts are mostly the trend term."
  ],
  uses=[
    "Forecasting trading volume, volatility levels or other series with clear seasonality.",
    "A quick baseline that more complex models must beat.",
    "Demand-side series, such as monthly gold imports."
  ],
  pitfalls=[
    "Prices are close to a random walk, so a Holt-Winters price forecast rarely beats today's price.",
    "An undamped trend extrapolates indefinitely and can produce absurd long-range forecasts.",
    "It models the series' own history only; it knows nothing about news or other markets."
  ],
  code='''from statsmodels.tsa.holtwinters import ExponentialSmoothing

monthly = px.resample("ME").last()
fit = ExponentialSmoothing(monthly, trend="add", damped_trend=True,
                           seasonal="add", seasonal_periods=12).fit()
print(fit.forecast(6))''',
  related=["decomposition", "arima", "moving-averages"]),

"arma": dict(
  what="AR, MA and ARMA models describe a series using its own past values (autoregressive part) and past forecast errors (moving-average part). They are the building blocks of classical time series forecasting.",
  principle=[
    "An AR(p) model says today's value is a weighted sum of the last p values plus noise. An MA(q) model says it is a weighted sum of the last q surprises.",
    "ARMA combines the two, which captures many patterns with few parameters. It needs a stationary series, so for markets it is fitted to returns.",
    "You choose the orders p and q with the ACF and PACF, then compare candidates with an information criterion such as AIC, which rewards fit but penalises extra parameters."
  ],
  math=[
    ("AR(p)", r"r_t = c + \sum_{i=1}^{p}\phi_i r_{t-i} + \varepsilon_t"),
    ("MA(q)", r"r_t = \mu + \varepsilon_t + \sum_{j=1}^{q}\theta_j \varepsilon_{t-j}"),
    ("Akaike information criterion", r"\text{AIC} = 2k - 2\ln \hat L")
  ],
  reading=[
    "Check each coefficient's p-value; insignificant ones suggest a smaller model.",
    "The residuals should show no autocorrelation (run a Ljung-Box test on them).",
    "For daily returns, coefficients are usually tiny. That itself is a finding: little linear predictability."
  ],
  uses=[
    "Testing whether a market has short-term predictability.",
    "The mean equation inside a GARCH model.",
    "Modelling spreads and other stationary series.",
    "Capturing bid-ask bounce in high-frequency returns."
  ],
  pitfalls=[
    "Coefficients found on past data are often unstable out of sample.",
    "Small, statistically significant effects are often smaller than trading costs.",
    "Searching many (p, q) combinations overfits; prefer BIC or a holdout test."
  ],
  code='''from statsmodels.tsa.arima.model import ARIMA

orders = [(p, q) for p in range(3) for q in range(3)]
best = min(orders, key=lambda o: ARIMA(logret, order=(o[0], 0, o[1])).fit().aic)
fit = ARIMA(logret, order=(best[0], 0, best[1])).fit()
print("best (p, q):", best)
print(fit.summary().tables[1])''',
  related=["acf-pacf", "arima", "garch"]),

"arima": dict(
  what="ARIMA extends ARMA to non-stationary series by differencing them first. SARIMA adds seasonal terms. Together they are the standard workhorse for forecasting a single series with honest error bands.",
  principle=[
    "The I in ARIMA stands for integrated: the model differences the series d times to make it stationary, fits an ARMA to the result, then adds the differences back to forecast the original series.",
    "SARIMA adds the same structure at a seasonal lag, such as 12 months, for series with a repeating pattern.",
    "Forecast intervals widen as the horizon grows. For prices, the best ARIMA is often (0, 1, 0), a random walk, and that is a genuine result, not a failure."
  ],
  math=[
    ("ARIMA(p, d, q) in lag-operator form", r"\phi(L)\,(1-L)^d\, y_t = c + \theta(L)\,\varepsilon_t"),
    ("Random walk, the ARIMA(0, 1, 0) case", r"y_t = y_{t-1} + c + \varepsilon_t")
  ],
  reading=[
    "Read the forecast together with its interval; the point forecast alone hides how uncertain it is.",
    "Compare out-of-sample error against a random walk. Beating it on prices is rare.",
    "Residual diagnostics, such as ACF and normality, show whether the model captured the structure."
  ],
  uses=[
    "Forecasting macro series that move gold, such as inflation or USD/INR.",
    "Forecasting volumes, open interest or volatility.",
    "Producing a benchmark forecast and a realistic uncertainty band."
  ],
  pitfalls=[
    "Intervals assume normal errors, so they understate the fat tails of real markets.",
    "Over-differencing adds noise; check stationarity after each difference.",
    "Structural breaks, such as a policy regime change, break the fitted relationships."
  ],
  code='''from statsmodels.tsa.statespace.sarimax import SARIMAX

y = np.log(px.resample("ME").last())
fit = SARIMAX(y, order=(1, 1, 1), seasonal_order=(1, 0, 0, 12)).fit(disp=False)
fc = fit.get_forecast(6)
print(np.exp(fc.predicted_mean))
print(np.exp(fc.conf_int()))''',
  related=["arma", "stationarity", "holt-winters"]),

"var": dict(
  what="A vector autoregression (VAR) models several series together, letting each one depend on its own past and on the past of all the others. It shows how a shock in one market spreads to the rest.",
  principle=[
    "Markets move together: a weaker rupee lifts MCX gold, risk-off days hit Nifty and support gold. A VAR captures these cross-effects in one system of equations.",
    "Each variable is regressed on lags of every variable. With k variables and p lags, there are k × k × p slope coefficients, so VARs are kept small.",
    "Impulse response functions trace how a one-time shock to one variable ripples through the others over the following days. Variance decomposition says how much of each variable's forecast error comes from each shock."
  ],
  math=[
    ("VAR(p) for a vector of returns", r"\mathbf{y}_t = \mathbf{c} + A_1\mathbf{y}_{t-1} + \dots + A_p\mathbf{y}_{t-p} + \boldsymbol{\varepsilon}_t")
  ],
  reading=[
    "Large off-diagonal coefficients mean one market leads another.",
    "Impulse responses with bands that exclude zero show a real, measurable spillover.",
    "Variance decomposition shows which markets drive the others."
  ],
  uses=[
    "Measuring how USD/INR moves feed into MCX gold prices.",
    "Studying spillovers between gold, silver and Nifty.",
    "Forecasting several related series consistently."
  ],
  pitfalls=[
    "All inputs must be stationary: use returns, not prices.",
    "Parameters multiply quickly with more variables and lags, and the model overfits.",
    "Orthogonalised impulse responses depend on the order you list the variables in."
  ],
  code='''from statsmodels.tsa.api import VAR

data = np.log(prices[["gold", "usdinr", "nifty"]]).diff().dropna()
fit = VAR(data).fit(maxlags=10, ic="aic")
print(fit.summary())
fit.irf(10).plot(orth=True)''',
  related=["granger", "cointegration", "arma"]),

"cointegration": dict(
  what="Two prices are cointegrated when each wanders freely but a weighted difference between them stays tied to a stable level. That difference, the spread, is the basis of pairs trading.",
  principle=[
    "Gold and silver both drift, but economic links keep them from drifting apart forever. If a combination of the two is stationary, the pair is cointegrated and the spread tends to return to its mean.",
    "The Engle-Granger method regresses one log price on the other to find the hedge ratio, then tests the leftover spread for stationarity. The Johansen test handles three or more series.",
    "Trading uses the z-score of the spread: how many standard deviations it sits from its mean. Wide spreads are entries, and a return towards the mean is the exit."
  ],
  math=[
    ("Spread with hedge ratio β", r"s_t = \ln y_t - \beta \ln x_t"),
    ("Cointegrated when the spread is stationary", r"s_t \sim I(0) \quad \text{while} \quad \ln y_t,\ \ln x_t \sim I(1)"),
    ("Z-score of the spread", r"z_t = \frac{s_t - \bar s}{\sigma_s}")
  ],
  reading=[
    "A cointegration p-value below 0.05 supports a stable relationship.",
    "The hedge ratio tells you how many units of one leg to hold per unit of the other.",
    "A z-score beyond about ±2 is a stretched spread; around 0 is fair value."
  ],
  uses=[
    "Gold and silver pairs trading.",
    "The basis between MCX gold and international gold in rupees.",
    "Pairs of similar stocks, such as two large private banks."
  ],
  pitfalls=[
    "Relationships break, often permanently. Watch for a spread that stops returning.",
    "Estimating the hedge ratio on the full sample uses future data; estimate it on past data only.",
    "The hedge ratio drifts over time; the Kalman filter page shows a way to track it."
  ],
  code='''from statsmodels.tsa.stattools import coint
import statsmodels.api as sm

y, x = np.log(prices["gold"]), np.log(prices["silver"])
t_stat, p_value, _ = coint(y, x)
beta = sm.OLS(y, sm.add_constant(x)).fit().params.iloc[1]
spread = y - beta * x
z = (spread - spread.rolling(60).mean()) / spread.rolling(60).std()
print(f"p={p_value:.3f}  hedge ratio={beta:.2f}  latest z={z.iloc[-1]:.2f}")''',
  related=["kalman", "ornstein-uhlenbeck", "stationarity"]),

"kalman": dict(
  what="The Kalman filter estimates a hidden quantity that changes over time, such as a hedge ratio or an underlying trend, by updating its best guess each time a new noisy observation arrives.",
  principle=[
    "Many things traders want to know can't be seen directly: the true hedge ratio between two assets, or the trend under noisy prices. The Kalman filter treats them as a hidden state that evolves slowly.",
    "Each step has two parts. Predict: carry the state forward and increase its uncertainty. Update: compare the prediction with the new observation and move towards it by an amount set by the Kalman gain.",
    "The gain balances two noise settings: how fast the hidden state is allowed to change, and how noisy the observations are. Tuning that balance makes the estimate faster or smoother."
  ],
  math=[
    ("State and observation equations", r"x_t = F x_{t-1} + w_t,\qquad y_t = H_t x_t + v_t"),
    ("Predict", r"\hat x_{t|t-1} = F\hat x_{t-1},\qquad P_{t|t-1} = F P_{t-1} F^\top + Q"),
    ("Gain and update", r"K_t = P_{t|t-1} H_t^\top (H_t P_{t|t-1} H_t^\top + R)^{-1},\quad \hat x_t = \hat x_{t|t-1} + K_t (y_t - H_t \hat x_{t|t-1})")
  ],
  reading=[
    "A smoothly drifting hedge ratio is normal; a sudden jump means the relationship changed.",
    "Large prediction errors that persist suggest the model settings are wrong or the relationship broke.",
    "Compare the filtered trend with a moving average: it should lag less for similar smoothness."
  ],
  uses=[
    "Dynamic hedge ratios for gold-silver or stock pairs.",
    "Time-varying beta of a stock to Nifty.",
    "Low-lag trend estimates for noisy intraday prices."
  ],
  pitfalls=[
    "Results depend heavily on the noise settings Q and R; poorly chosen values make it too jumpy or too slow.",
    "The standard filter assumes linear relationships and normal noise.",
    "Smoothed estimates use future data; for trading, use the filtered (real-time) values only."
  ],
  code='''y = np.log(prices["gold"]).values
x = np.log(prices["silver"]).values
delta, R = 1e-5, 1e-3                    # how fast the ratio may drift; observation noise
theta, P = np.zeros(2), np.eye(2)        # state: [intercept, hedge ratio]
hedge = []
for yt, xt in zip(y, x):
    H = np.array([1.0, xt])
    P = P + delta * np.eye(2)            # predict
    K = P @ H / (H @ P @ H + R)          # Kalman gain
    theta = theta + K * (yt - H @ theta) # update with the new price
    P = P - np.outer(K, H) @ P
    hedge.append(theta[1])''',
  related=["cointegration", "rolling-beta", "moving-averages"]),

"granger": dict(
  what="Granger causality tests whether the past of one series helps predict another beyond what that series' own past already tells you.",
  principle=[
    "Fit two models for series Y: one using only Y's own past, and one adding past values of X. If adding X improves the forecast significantly, X is said to Granger-cause Y.",
    "It is a test of predictive information, not of true cause and effect. A third factor driving both can create a Granger result between them.",
    "It is useful for finding lead-lag relationships between markets that trade at different times or react at different speeds."
  ],
  math=[
    ("Restricted model", r"y_t = c + \sum_{i=1}^{p} a_i\, y_{t-i} + \varepsilon_t"),
    ("Unrestricted model; test H₀: all b_j = 0 with an F-test", r"y_t = c + \sum_{i=1}^{p} a_i\, y_{t-i} + \sum_{j=1}^{p} b_j\, x_{t-j} + \varepsilon_t")
  ],
  reading=[
    "A p-value below 0.05 at a given lag means X's past adds forecasting information for Y.",
    "Test both directions. A result in only one direction suggests a lead-lag; both directions suggest feedback.",
    "Check that the effect holds across several lag choices before relying on it."
  ],
  uses=[
    "Testing whether USD/INR moves lead MCX gold.",
    "Testing whether overnight COMEX gold leads the MCX open.",
    "Testing whether India VIX leads Nifty returns."
  ],
  pitfalls=[
    "It is not causation; common drivers produce false positives.",
    "Inputs must be stationary, so test returns, not prices.",
    "Testing many pairs and lags will produce some significant results by chance."
  ],
  code='''from statsmodels.tsa.stattools import grangercausalitytests

data = np.log(prices[["gold", "usdinr"]]).diff().dropna()
# Tests whether the second column (usdinr) helps predict the first (gold)
results = grangercausalitytests(data[["gold", "usdinr"]], maxlag=5)''',
  related=["var", "acf-pacf", "stationarity"]),
}
