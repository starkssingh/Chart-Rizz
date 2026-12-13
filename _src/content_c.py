# Model documentation content, part C: Simulation and risk, Machine learning, Portfolio analysis.

C = {
"gbm": dict(
  what="Monte Carlo with geometric Brownian motion simulates thousands of possible future price paths from an asset's drift and volatility, giving a range of outcomes instead of one guess.",
  principle=[
    "Geometric Brownian motion (GBM) assumes log returns are normally distributed with constant drift and volatility. It is the model behind Black-Scholes option pricing.",
    "A Monte Carlo simulation draws random returns from that model, compounds them into price paths, and repeats thousands of times. The spread of final prices shows the range of what could happen.",
    "From the paths you can read off probabilities directly, such as the chance gold ends above a target in 60 days, or touches a stop level along the way."
  ],
  math=[
    ("GBM", r"dS_t = \mu S_t\,dt + \sigma S_t\,dW_t"),
    ("Exact one-step simulation", r"S_{t+\Delta t} = S_t \exp\!\Big(\big(\mu - \tfrac12\sigma^2\big)\Delta t + \sigma\sqrt{\Delta t}\, Z\Big),\quad Z \sim \mathcal N(0,1)")
  ],
  reading=[
    "The 5th to 95th percentile range of final prices is a 90% band of plausible outcomes under the model.",
    "The share of paths that touch a level estimates the probability of hitting it.",
    "Results are only as good as the volatility you feed in; try several values."
  ],
  uses=[
    "Estimating the chance of reaching a target or stop within a time frame.",
    "Planning option strategies and pricing path-dependent options.",
    "Stress-testing a portfolio under a range of price moves."
  ],
  pitfalls=[
    "Normal returns understate the fat tails and gaps of real markets.",
    "Constant volatility ignores clustering; combine with GARCH for realism.",
    "Historical drift is a noisy estimate and dominates long-horizon results."
  ],
  code='''m, s = logret.mean(), logret.std()          # daily log-return drift and volatility
days, paths = 60, 10_000
z = np.random.default_rng(7).standard_normal((days, paths))
sims = px.iloc[-1] * np.exp((m + s * z).cumsum(axis=0))

print("5th, 50th, 95th percentile in 60 days:", np.percentile(sims[-1], [5, 50, 95]).round(0))
target = px.iloc[-1] * 1.05
print("P(touch +5%):", (sims.max(axis=0) >= target).mean())''',
  related=["jump-diffusion", "trade-monte-carlo", "var-cvar"]),

"trade-monte-carlo": dict(
  what="Trade Monte Carlo replays a strategy's trades thousands of times in random order, or resamples them, to show the range of equity curves, drawdowns and losing streaks the same edge can produce.",
  principle=[
    "A backtest shows one sequence of trades. The same trades in a different order give a different drawdown, a different worst streak and a different emotional experience.",
    "Resampling with replacement (the bootstrap) or shuffling the order creates thousands of alternative histories. Block bootstrap keeps runs of trades together to preserve streakiness.",
    "With fixed-fractional sizing, each trade changes the balance by the risk fraction times the trade's result in R. The distribution across simulations shows what to fund for and how much to risk."
  ],
  math=[
    ("Equity with fixed-fractional risk f", r"E_k = E_{k-1}\,(1 + f R_k)"),
    ("Drawdown from the running peak", r"DD_k = 1 - \frac{E_k}{\max_{j \le k} E_j}"),
    ("Kelly fraction for win rate W and payoff b", r"f^* = W - \frac{1-W}{b}")
  ],
  reading=[
    "Fund your account for the 95th-percentile drawdown, not the median.",
    "If more than a few percent of runs hit your ruin level, cut the risk per trade.",
    "Most professionals risk a quarter to a half of the Kelly fraction."
  ],
  uses=[
    "Choosing the risk per trade for a strategy.",
    "Setting realistic expectations for drawdowns and losing streaks.",
    "Estimating the chance of passing a funded-account challenge with a drawdown limit."
  ],
  pitfalls=[
    "It assumes future trades look like past ones.",
    "Independent resampling hides real streakiness; use blocks if results cluster.",
    "Costs and slippage must already be in the trade results."
  ],
  code='''trades = pd.read_csv("my_trades.csv")["r_multiple"].values   # each trade's result in R
rng, risk, n = np.random.default_rng(7), 0.01, 300
sims = rng.choice(trades, size=(5000, n), replace=True)
equity = np.cumprod(1 + risk * sims, axis=1)
dd = 1 - equity / np.maximum.accumulate(equity, axis=1)

print("median worst drawdown:", np.median(dd.max(axis=1)).round(3))
print("P(ending in profit):", (equity[:, -1] > 1).mean())''',
  related=["gbm", "overfitting", "performance"]),

"jump-diffusion": dict(
  what="Jump diffusion adds sudden gaps to the smooth random moves of GBM, so simulations include the overnight jumps and event shocks that real markets produce.",
  principle=[
    "Merton's model combines normal day-to-day noise with occasional jumps that arrive at random, following a Poisson process with an average rate λ per year.",
    "Each jump has its own size distribution, typically log-normal with a mean and spread. That produces fat tails, extra skew and the gap risk that pure GBM misses.",
    "For gold, jumps cluster around scheduled events such as US inflation data, central bank decisions and the Indian budget, and around unscheduled geopolitical news."
  ],
  math=[
    ("Merton jump diffusion", r"\frac{dS_t}{S_t} = (\mu - \lambda\kappa)\,dt + \sigma\,dW_t + (J - 1)\,dN_t"),
    ("Jump sizes and arrivals", r"\ln J \sim \mathcal N(\mu_J, \sigma_J^2),\quad N_t \sim \text{Poisson}(\lambda t),\quad \kappa = \mathbb E[J-1]")
  ],
  reading=[
    "Compare the tails with plain GBM: jump models give more extreme outcomes on both sides.",
    "The chance of a gap beyond your stop estimates how much worse than planned a loss can be.",
    "Vary the jump rate and size; they are the least certain inputs."
  ],
  uses=[
    "Gap risk for positions held overnight or through events.",
    "Pricing options, especially out-of-the-money ones, more realistically.",
    "Stress-testing stop-loss plans."
  ],
  pitfalls=[
    "Jump parameters are hard to estimate because jumps are rare.",
    "Separating a jump from a large ordinary move is a judgement call.",
    "Event-driven jumps are not truly random in time; schedules matter."
  ],
  code='''rng = np.random.default_rng(7)
s = logret.std()
lam, mj, sj = 5 / 252, -0.01, 0.02      # illustrative: 5 jumps a year, average -1%
days, paths = 60, 10_000
diffusion = s * rng.standard_normal((days, paths))
n_jumps = rng.poisson(lam, (days, paths))
jumps = rng.normal(mj * n_jumps, sj * np.sqrt(n_jumps))
sims = px.iloc[-1] * np.exp((diffusion + jumps).cumsum(axis=0))''',
  related=["gbm", "var-cvar", "copulas"]),

"ornstein-uhlenbeck": dict(
  what="The Ornstein-Uhlenbeck process models a quantity that keeps getting pulled back towards its average, like a stretched spring. It is the standard model for mean-reverting spreads.",
  principle=[
    "The further the series is from its long-run mean, the stronger the pull back. The speed of that pull is θ, and random shocks of size σ keep it moving.",
    "The half-life, ln 2 / θ, is how long a deviation takes to shrink by half on average. It sets a natural holding period and lookback window for a pairs or spread trade.",
    "In discrete data, the parameters come from a simple regression of each day's change on the previous level."
  ],
  math=[
    ("OU process", r"dX_t = \theta(\mu - X_t)\,dt + \sigma\,dW_t"),
    ("Discrete regression", r"X_t - X_{t-1} = a + b\,X_{t-1} + \varepsilon_t"),
    ("Parameters and half-life", r"\theta = -\ln(1+b),\quad \mu = -\frac{a}{b},\quad t_{1/2} = \frac{\ln 2}{\theta}")
  ],
  reading=[
    "A short half-life, a few days, means quick mean reversion and many trades.",
    "A very long half-life means capital sits in the trade for a long time; the spread may not really revert.",
    "b must be negative for mean reversion; b near zero means no pull at all."
  ],
  uses=[
    "Sizing and timing pairs trades, such as gold against silver.",
    "Trading the basis between MCX gold and international gold in rupees.",
    "Modelling mean-reverting volatility."
  ],
  pitfalls=[
    "θ is biased upward in short samples, so half-lives look shorter than they are.",
    "A structural break turns a mean-reverting spread into a trending one.",
    "Estimate on past data only, then test on later data."
  ],
  code='''import statsmodels.api as sm

s = spread.dropna()                       # e.g. the spread from the cointegration page
fit = sm.OLS(s.diff().dropna(), sm.add_constant(s.shift(1).dropna())).fit()
a, b = fit.params
theta = -np.log(1 + b)
print("mean level:", round(-a / b, 4), " half-life in days:", round(np.log(2) / theta, 1))''',
  related=["cointegration", "kalman", "hurst"]),

"var-cvar": dict(
  what="Value at Risk (VaR) estimates the loss you shouldn't exceed on most days, at a chosen confidence level. Conditional VaR (CVaR, or expected shortfall) estimates the average loss on the days you do exceed it.",
  principle=[
    "A 1-day 99% VaR of ₹20,000 means that on 99 days out of 100, the loss should be smaller than ₹20,000. It says nothing about how bad the 100th day is.",
    "CVaR answers that: it averages the losses beyond the VaR. It is the more useful risk measure for fat-tailed markets.",
    "There are three common methods. Historical uses actual past returns; parametric assumes a distribution such as the normal; Monte Carlo simulates from a model such as GARCH or jump diffusion."
  ],
  math=[
    ("VaR at confidence α", r"\text{VaR}_\alpha = -\,q_{1-\alpha}(r)"),
    ("CVaR (expected shortfall)", r"\text{CVaR}_\alpha = -\,\mathbb E\big[\, r \mid r \le -\text{VaR}_\alpha \big]"),
    ("Normal (parametric) VaR", r"\text{VaR}_\alpha = -(\mu + z_{1-\alpha}\,\sigma)")
  ],
  reading=[
    "If historical VaR is well above normal VaR, the distribution has fat tails.",
    "Backtest it: a 99% VaR should be breached on about 1% of days. Many more breaches mean the model is too optimistic.",
    "Use CVaR to set the daily loss you can actually survive."
  ],
  uses=[
    "Daily loss limits and position limits.",
    "Sizing a book to a risk budget.",
    "Understanding exchange margins, which are themselves based on risk estimates."
  ],
  pitfalls=[
    "VaR ignores the size of losses beyond it.",
    "Scaling 1-day VaR by the square root of days fails when volatility clusters.",
    "Historical VaR is blind to risks that didn't occur in the sample."
  ],
  code='''from scipy.stats import norm

alpha, capital = 0.99, 500_000
hist_var = -np.percentile(logret, (1 - alpha) * 100)
cvar = -logret[logret <= -hist_var].mean()
normal_var = -(logret.mean() + norm.ppf(1 - alpha) * logret.std())
print(f"1-day 99% VaR ₹{hist_var * capital:,.0f}, CVaR ₹{cvar * capital:,.0f}, "
      f"normal VaR ₹{normal_var * capital:,.0f}")''',
  related=["garch", "copulas", "jump-diffusion"]),

"copulas": dict(
  what="Copulas model how assets move together, especially in the tails, separately from how each one moves on its own. They answer questions like: when Nifty crashes, does gold fall too?",
  principle=[
    "Correlation summarises co-movement in a single number, but assets often move together much more in crashes than on normal days. Copulas capture that shape of dependence.",
    "Sklar's theorem says any joint distribution splits into its individual (marginal) distributions and a copula that links them. You can fit each asset's own behaviour, then choose the copula separately.",
    "The Gaussian copula has no extra tail dependence. The Student-t copula has symmetric tail dependence. The Clayton copula has dependence in the lower tail, where joint crashes happen."
  ],
  math=[
    ("Sklar's theorem", r"F(x, y) = C\big(F_X(x),\, F_Y(y)\big)"),
    ("Lower-tail dependence", r"\lambda_L = \lim_{u \to 0} P\big(U \le u \mid V \le u\big)")
  ],
  reading=[
    "Empirical lower-tail dependence at the 5% level near 0.05 means the two assets crash independently.",
    "Values well above 0.05 mean they tend to have their worst days together, which hurts diversification exactly when it matters.",
    "Compare copula families by how well they reproduce the joint tails in your data."
  ],
  uses=[
    "Checking whether gold actually diversifies an Indian equity portfolio in crashes.",
    "Joint stress scenarios for Nifty and Bank Nifty positions.",
    "Portfolio CVaR that accounts for crash correlation."
  ],
  pitfalls=[
    "Tail estimates rest on very few observations.",
    "Dependence changes over time; a copula fitted to calm years understates crisis risk.",
    "Choosing the wrong family can understate joint tail risk badly."
  ],
  code='''from scipy.stats import rankdata, norm

u = rankdata(rets["nifty"]) / (len(rets) + 1)      # each asset's own percentile
v = rankdata(rets["gold"]) / (len(rets) + 1)
q = 0.05
lower_tail = np.mean((u <= q) & (v <= q)) / q      # P(gold in worst 5% | Nifty in worst 5%)
rho = np.corrcoef(norm.ppf(u), norm.ppf(v))[0, 1]  # Gaussian-copula correlation
print(f"lower-tail dependence at 5%: {lower_tail:.2f}  (0.05 = independent), rho: {rho:.2f}")''',
  related=["var-cvar", "correlation-clustering", "jump-diffusion"]),

"rolling-beta": dict(
  what="Rolling regression re-estimates a relationship, such as a stock's beta to Nifty, over a moving window, so you can see how it changes over time.",
  principle=[
    "Beta measures how much an asset moves for each 1% move in a benchmark. A beta of 1.3 means the stock tends to move 1.3% when Nifty moves 1%.",
    "A single regression over many years hides the fact that betas drift with business cycles, interest rates and market stress. A rolling window shows that drift.",
    "The window length trades responsiveness against noise: 60 trading days reacts quickly, 250 days is steadier."
  ],
  math=[
    ("Market model", r"r_{i,t} = \alpha + \beta\, r_{m,t} + \varepsilon_t"),
    ("Beta", r"\beta = \frac{\operatorname{Cov}(r_i, r_m)}{\operatorname{Var}(r_m)}"),
    ("Hedge with index futures", r"\text{lots} = \frac{\beta \times \text{position value}}{\text{index level} \times \text{lot size}}")
  ],
  reading=[
    "A rising beta means the position carries more market risk than before.",
    "Big swings in a short-window beta can just be noise; confirm with a longer window.",
    "Watch the R² too: a beta from a weak fit is unreliable."
  ],
  uses=[
    "Hedging a stock or portfolio with Nifty futures.",
    "Tracking gold's changing sensitivity to USD/INR.",
    "Monitoring a portfolio's market exposure over time."
  ],
  pitfalls=[
    "Window choice drives the result.",
    "Stocks that trade at different times or rarely give biased betas.",
    "Overlapping windows produce smooth-looking but highly dependent estimates."
  ],
  code='''from statsmodels.regression.rolling import RollingOLS
import statsmodels.api as sm

y, X = rets["hdfcbank"], sm.add_constant(rets["nifty"])
beta = RollingOLS(y, X, window=60).fit().params["nifty"]
print("latest 60-day beta:", round(beta.iloc[-1], 2))''',
  related=["kalman", "factor-exposure", "markov-switching"]),

"tree-models": dict(
  what="Random forests and gradient boosting are machine learning models built from many decision trees. Walk-forward testing trains them only on the past and tests on the future, the way they would be used live.",
  principle=[
    "A decision tree splits data with simple rules, such as 'is 20-day volatility above 1%?', to make predictions. One tree overfits; many trees combined are far more stable.",
    "A random forest averages many trees, each trained on a random sample of data and features. Gradient boosting adds trees one at a time, each correcting the errors of the ones before.",
    "Walk-forward testing is what makes any of this honest for markets: train on one period, test on the next, then roll forward. A gap between training and test data prevents overlapping labels from leaking information."
  ],
  math=[
    ("Random forest prediction", r"\hat y = \frac{1}{B}\sum_{b=1}^{B} T_b(x)"),
    ("Gradient boosting update", r"F_m(x) = F_{m-1}(x) + \eta\, h_m(x)")
  ],
  reading=[
    "Out-of-sample accuracy barely above 50% for direction is normal; consistency across folds matters more than one good fold.",
    "Feature importance shows which inputs the model leans on, but it is not causal.",
    "Judge it by a backtest after costs, not by accuracy alone."
  ],
  uses=[
    "Classifying the next regime or day's direction from features such as returns, volatility, ADX and USD/INR.",
    "Meta-labelling: deciding which of a strategy's signals to take.",
    "Finding which inputs carry information."
  ],
  pitfalls=[
    "Leakage: any feature that uses future data makes results look far better than reality.",
    "Overfitting through repeated tuning on the same test data.",
    "Markets change, so models decay and need retraining."
  ],
  code='''from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit

X = pd.DataFrame({"r1": logret, "r5": logret.rolling(5).sum(),
                  "vol20": logret.rolling(20).std()}).dropna()
y = (logret.shift(-1).reindex(X.index) > 0).astype(int)
X, y = X.iloc[:-1], y.iloc[:-1]                    # the last row has no next-day label
for train, test in TimeSeriesSplit(n_splits=5, gap=5).split(X):
    model = GradientBoostingClassifier().fit(X.iloc[train], y.iloc[train])
    print("out-of-sample accuracy:", round(model.score(X.iloc[test], y.iloc[test]), 3))''',
  related=["overfitting", "deep-learning", "hmm"]),

"deep-learning": dict(
  what="LSTMs and Transformers are neural networks designed for sequences. This page explains what they can genuinely do with market data and where they usually fail.",
  principle=[
    "An LSTM reads a sequence step by step, keeping a memory cell that gates decide what to keep, forget and output. Transformers instead let every step look at every other step through attention.",
    "Both are extremely flexible, which is a problem with daily price data: there is little signal and a lot of noise, so they memorise the noise.",
    "They earn their place with large, rich datasets: order-book data, many related instruments, or text such as news. On daily data, volatility forecasting is a more realistic target than price direction."
  ],
  math=[
    ("LSTM cell update", r"c_t = f_t \odot c_{t-1} + i_t \odot \tilde c_t,\qquad h_t = o_t \odot \tanh(c_t)"),
    ("Forget gate", r"f_t = \sigma\big(W_f [h_{t-1}, x_t] + b_f\big)"),
    ("Attention", r"\operatorname{Attention}(Q, K, V) = \operatorname{softmax}\!\left(\frac{QK^\top}{\sqrt{d}}\right)V")
  ],
  reading=[
    "Always compare with a simple baseline, such as yesterday's value or a moving average. Beating it is the only result that counts.",
    "A predicted price chart that tracks the real one closely is usually just yesterday's price shifted by a day.",
    "Check results across several random seeds; deep models vary between runs."
  ],
  uses=[
    "Volatility forecasting with many inputs.",
    "High-frequency and order-book modelling, where data is plentiful.",
    "Turning news and text into features."
  ],
  pitfalls=[
    "Overfitting is the default outcome on small, noisy datasets.",
    "Impressive in-sample charts often hide no out-of-sample edge.",
    "Training cost and complexity are high for small gains."
  ],
  code='''import torch, torch.nn as nn

seq = torch.tensor(np.abs(logret.values), dtype=torch.float32)
X = torch.stack([seq[i:i + 20] for i in range(len(seq) - 20)]).unsqueeze(-1)
y = seq[20:].unsqueeze(-1)                       # next day's absolute return

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm, self.out = nn.LSTM(1, 16, batch_first=True), nn.Linear(16, 1)
    def forward(self, x):
        return self.out(self.lstm(x)[0][:, -1])

net, split = Net(), int(0.8 * len(X))
opt = torch.optim.Adam(net.parameters(), lr=1e-3)
for epoch in range(50):
    opt.zero_grad()
    loss = nn.functional.mse_loss(net(X[:split]), y[:split])
    loss.backward(); opt.step()
mse = nn.functional.mse_loss
print("LSTM test MSE:", mse(net(X[split:]), y[split:]).item())
print("20-day average MSE:", mse(X[split:].mean(1), y[split:]).item())''',
  related=["tree-models", "overfitting", "garch"]),

"overfitting": dict(
  what="Overfitting is when a strategy fits the noise of past data instead of a real edge. The deflated Sharpe ratio corrects a backtest's Sharpe ratio for how many ideas you tried before finding it.",
  principle=[
    "Try enough parameter combinations and one will look brilliant by luck alone. The more variations tested, the higher the best Sharpe ratio you should expect from pure noise.",
    "Bailey and López de Prado's deflated Sharpe ratio estimates the Sharpe that the best of N random trials would reach, then asks how likely it is that your strategy's true Sharpe beats that bar. It also adjusts for skew and fat tails.",
    "Other defences include holding out data you never touch while developing, walk-forward testing, and the probability of backtest overfitting (PBO) from combinatorial cross-validation."
  ],
  math=[
    ("Expected best Sharpe from N trials of pure noise", r"SR_0 = \sqrt{V[\widehat{SR}]}\left((1-\gamma)\,\Phi^{-1}\!\left(1-\tfrac1N\right) + \gamma\,\Phi^{-1}\!\left(1-\tfrac{1}{N e}\right)\right)"),
    ("Deflated Sharpe ratio", r"\text{DSR} = \Phi\!\left(\frac{(\widehat{SR} - SR_0)\sqrt{T-1}}{\sqrt{1 - \hat\gamma_3\,\widehat{SR} + \frac{\hat\gamma_4 - 1}{4}\widehat{SR}^2}}\right)")
  ],
  reading=[
    "DSR above 0.95: the result is unlikely to be luck, given the number of trials.",
    "A high raw Sharpe with a low DSR means you searched too many variations.",
    "Count every variation honestly, including ones you abandoned."
  ],
  uses=[
    "Judging a backtest after a parameter search.",
    "Comparing strategies developed with different amounts of tuning.",
    "Deciding whether a strategy deserves real capital."
  ],
  pitfalls=[
    "The number of trials is easy to undercount.",
    "Trials are rarely independent; effective N is usually smaller than the raw count.",
    "It uses per-period Sharpe ratios, not annualised ones."
  ],
  code='''from scipy.stats import norm, skew, kurtosis

def deflated_sharpe(r, n_trials, sr_var):
    """r: per-period returns; sr_var: variance of per-period Sharpe across your trials."""
    sr, T = r.mean() / r.std(), len(r)
    g3, g4 = skew(r), kurtosis(r, fisher=False)
    emc = 0.5772156649                              # Euler-Mascheroni constant
    sr0 = np.sqrt(sr_var) * ((1 - emc) * norm.ppf(1 - 1 / n_trials)
                             + emc * norm.ppf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return norm.cdf(z)''',
  related=["tree-models", "trade-monte-carlo", "performance"]),

"mean-variance": dict(
  what="Mean-variance optimisation finds the mix of assets that gives the highest expected return for a chosen level of risk, or the lowest risk for a chosen return. It is Markowitz's foundation of modern portfolio theory.",
  principle=[
    "Combining assets that don't move perfectly together lowers risk without giving up return. That is diversification, and mean-variance optimisation does it mathematically.",
    "Inputs are each asset's expected return and the covariance matrix of returns. The optimiser picks weights that minimise portfolio variance for a target return, or maximise the Sharpe ratio.",
    "In practice the expected returns are the weak link. Small changes to them swing the weights wildly, so practitioners add weight limits and shrink the covariance estimate."
  ],
  math=[
    ("Minimise risk for a target return", r"\min_w\ w^\top \Sigma w \quad \text{s.t.}\quad w^\top \mu = \mu^*,\ \ w^\top \mathbf 1 = 1"),
    ("Maximum-Sharpe (tangency) weights, unconstrained", r"w \propto \Sigma^{-1}(\mu - r_f \mathbf 1)")
  ],
  reading=[
    "Look at how the weights change when you nudge the expected returns; big swings mean the result isn't robust.",
    "Compare the optimised portfolio's volatility and Sharpe ratio with your current mix.",
    "Weights at their limits often mean the optimiser is chasing estimation error."
  ],
  uses=[
    "Allocating across gold, Nifty, silver and debt.",
    "Measuring how much adding gold improves a portfolio's risk-adjusted return.",
    "Rebalancing to target weights."
  ],
  pitfalls=[
    "It maximises estimation error: noisy expected returns produce extreme weights.",
    "Covariances change, especially in crises.",
    "It treats risk as variance only, ignoring tails."
  ],
  code='''from pypfopt import expected_returns, risk_models, EfficientFrontier

mu = expected_returns.mean_historical_return(prices)        # prices: one column per asset
S = risk_models.CovarianceShrinkage(prices).ledoit_wolf()
ef = EfficientFrontier(mu, S, weight_bounds=(0, 0.5))
weights = ef.max_sharpe(risk_free_rate=0.065)               # set your own risk-free rate
print(ef.clean_weights())
ef.portfolio_performance(verbose=True, risk_free_rate=0.065)''',
  related=["efficient-frontier", "black-litterman", "risk-parity"]),

"efficient-frontier": dict(
  what="The efficient frontier is the curve of best-possible portfolios: for each level of risk, the highest expected return you can get. It shows at a glance whether your own portfolio is leaving return on the table.",
  principle=[
    "Plot every possible mix of your assets by risk and expected return. The upper edge of that cloud is the efficient frontier; portfolios below it are dominated by a better mix with the same risk.",
    "Adding a risk-free asset turns the frontier into a straight line, the capital market line, which touches the curve at the maximum-Sharpe portfolio.",
    "Plotting your current portfolio on the chart shows how far it is from efficient and which way to move."
  ],
  math=[
    ("Portfolio return and risk", r"\mu_p = w^\top \mu,\qquad \sigma_p = \sqrt{w^\top \Sigma w}"),
    ("Capital market line", r"\mu_p = r_f + \frac{\mu_T - r_f}{\sigma_T}\,\sigma_p")
  ],
  reading=[
    "A portfolio well below the frontier can get more return for the same risk, or the same return for less risk.",
    "The shape of the curve shows the diversification benefit; a strongly bent curve means big gains from mixing.",
    "Treat the frontier as approximate: it moves when the input estimates change."
  ],
  uses=[
    "Checking an existing portfolio's efficiency.",
    "Showing the effect of adding gold to an equity-heavy portfolio.",
    "Choosing a point on the frontier that matches your risk tolerance."
  ],
  pitfalls=[
    "The frontier is built from estimates and is more uncertain than it looks.",
    "Historical returns are poor guides to future expected returns.",
    "It ignores costs, taxes and liquidity."
  ],
  code='''from pypfopt import EfficientFrontier, plotting

ef = EfficientFrontier(mu, S, weight_bounds=(0, 1))     # mu and S as on the mean-variance page
ax = plotting.plot_efficient_frontier(ef, show_assets=True)
w = np.array([0.4, 0.4, 0.2])                           # your current weights, in mu's order
ax.scatter(np.sqrt(w @ S.values @ w), w @ mu.values, marker="*", s=200, label="you")
ax.legend()''',
  related=["mean-variance", "risk-parity", "black-litterman"]),

"risk-parity": dict(
  what="Minimum-variance and risk-parity portfolios allocate by risk rather than by forecast returns. Minimum variance seeks the lowest possible volatility; risk parity makes each asset contribute equally to total risk.",
  principle=[
    "An equal-rupee portfolio of equity and gold is not balanced in risk: the more volatile asset dominates the swings. Risk parity sizes each asset so each contributes the same share of portfolio risk.",
    "Because neither method needs expected returns, both avoid the biggest source of error in mean-variance optimisation.",
    "A simple approximation is inverse-volatility weighting. Full risk parity also accounts for correlations between assets."
  ],
  math=[
    ("Minimum-variance weights, unconstrained", r"w = \frac{\Sigma^{-1}\mathbf 1}{\mathbf 1^\top \Sigma^{-1}\mathbf 1}"),
    ("Risk contribution of asset i", r"RC_i = \frac{w_i (\Sigma w)_i}{\sqrt{w^\top \Sigma w}}"),
    ("Risk parity condition", r"RC_i = \frac{\sigma_p}{n}\quad \text{for every } i")
  ],
  reading=[
    "Compare each asset's share of capital with its share of risk; they differ a lot in typical portfolios.",
    "Low-volatility assets get large weights; check that's acceptable.",
    "Re-run regularly: weights move as volatilities and correlations change."
  ],
  uses=[
    "Balanced portfolios of equity, gold and debt without return forecasts.",
    "Allocating capital across several trading strategies.",
    "A robust benchmark for any optimised allocation."
  ],
  pitfalls=[
    "Classic risk parity needs leverage to reach equity-like returns.",
    "Correlations jump in crises, upsetting the balance just when it matters.",
    "It is only as good as the volatility and correlation estimates."
  ],
  code='''from scipy.optimize import minimize

cov = rets.cov().values * 252
def risk_gap(w):
    port = np.sqrt(w @ cov @ w)
    rc = w * (cov @ w) / port                  # each asset's risk contribution
    return ((rc - port / len(w)) ** 2).sum()

n = cov.shape[0]
res = minimize(risk_gap, np.ones(n) / n, bounds=[(0, 1)] * n,
               constraints={"type": "eq", "fun": lambda w: w.sum() - 1})
print(dict(zip(rets.columns, res.x.round(3))))''',
  related=["mean-variance", "ewma", "correlation-clustering"]),

"black-litterman": dict(
  what="Black-Litterman blends the market's implied expected returns with your own views, such as 'gold will return 10% this year', to produce stable, sensible portfolio weights.",
  principle=[
    "Plain mean-variance optimisation with your own return guesses often gives extreme weights. Black-Litterman starts instead from the returns implied by market weights, which by construction give a sensible portfolio.",
    "You then add views, absolute or relative, each with a confidence level. The model combines the prior and the views, weighting each by its certainty.",
    "With no views you get the market portfolio back. Strong, confident views tilt the weights towards them without blowing up the rest of the allocation."
  ],
  math=[
    ("Implied equilibrium returns", r"\Pi = \delta\, \Sigma\, w_{\text{mkt}}"),
    ("Views", r"P\mu = Q + \varepsilon,\qquad \varepsilon \sim \mathcal N(0, \Omega)"),
    ("Posterior expected returns", r"\mu_{BL} = \big[(\tau\Sigma)^{-1} + P^\top\Omega^{-1}P\big]^{-1}\big[(\tau\Sigma)^{-1}\Pi + P^\top\Omega^{-1}Q\big]")
  ],
  reading=[
    "Compare posterior returns with the prior: the gap shows how far your views moved things.",
    "Weights should tilt towards your views but stay diversified.",
    "If small view changes swing the weights, lower your stated confidence."
  ],
  uses=[
    "Turning a market view, or a quant model's signal, into portfolio weights.",
    "Multi-asset allocation across equity, gold and debt.",
    "Disciplined, documented tactical tilts."
  ],
  pitfalls=[
    "τ and the view uncertainties Ω are subjective and drive the result.",
    "Market-cap weights for a multi-asset Indian portfolio are hard to define.",
    "Overconfident views reintroduce the extreme weights it was meant to avoid."
  ],
  code='''from pypfopt import black_litterman, risk_models, BlackLittermanModel, EfficientFrontier

S = risk_models.CovarianceShrinkage(prices).ledoit_wolf()
delta = 2.5                                              # market risk aversion
# mkt_caps: dict of each asset's market value, e.g. {"gold": ..., "nifty": ...}
pi = black_litterman.market_implied_prior_returns(mkt_caps, delta, S)
views = {"gold": 0.10}                                   # absolute view: gold +10% a year
bl = BlackLittermanModel(S, pi=pi, absolute_views=views)
weights = EfficientFrontier(bl.bl_returns(), bl.bl_cov()).max_sharpe()
print(weights)''',
  related=["mean-variance", "efficient-frontier", "factor-exposure"]),

"correlation-clustering": dict(
  what="Correlation clustering groups holdings by how they actually move together, revealing that ten stocks may really be three bets. Hierarchical risk parity then allocates across those groups.",
  principle=[
    "Turn each pair's correlation into a distance, so assets that move alike are close together. Hierarchical clustering then joins the closest assets step by step into a tree, the dendrogram.",
    "Cutting the tree at a chosen distance gives clusters: groups of holdings that behave as one exposure.",
    "Hierarchical risk parity (HRP), from López de Prado, allocates down the tree, splitting risk between clusters before splitting within them. It avoids inverting the covariance matrix, which makes it more stable than mean-variance."
  ],
  math=[
    ("Correlation distance", r"d_{ij} = \sqrt{\tfrac12\,(1 - \rho_{ij})}"),
    ("Cut at d = 0.5 joins assets with correlation above", r"\rho_{ij} > 0.5")
  ],
  reading=[
    "Holdings in the same cluster add little diversification to each other.",
    "A portfolio with most of its capital in one cluster is concentrated, however many names it holds.",
    "Watch clusters merge during selloffs as correlations rise."
  ],
  uses=[
    "Finding hidden concentration, such as several bank stocks acting as one bet.",
    "Building HRP allocations.",
    "Grouping sectors for rotation analysis."
  ],
  pitfalls=[
    "Correlations are unstable, so clusters change over time.",
    "In crises correlations converge, and the clusters collapse into one.",
    "The cut-off distance is a choice; test a few."
  ],
  code='''from scipy.cluster.hierarchy import linkage, fcluster, dendrogram
from scipy.spatial.distance import squareform

corr = rets.corr()
dist = np.sqrt(0.5 * (1 - corr))
Z = linkage(squareform(dist.values, checks=False), method="average")
groups = fcluster(Z, t=0.5, criterion="distance")     # joins pairs with correlation above about 0.5
print(dict(zip(corr.columns, groups)))
dendrogram(Z, labels=corr.columns.tolist())''',
  related=["risk-parity", "copulas", "mean-variance"]),

"performance": dict(
  what="Rolling Sharpe and drawdown analytics track a strategy's or portfolio's risk-adjusted performance through time, so you can see when it is working, when it is struggling, and whether that is normal.",
  principle=[
    "A single Sharpe ratio for the whole history hides long stretches of poor performance. A rolling Sharpe, over a quarter or a year, shows how results vary.",
    "Drawdown measures the fall from the highest balance so far. The underwater chart shows how deep and how long each drawdown was, which is what traders actually feel.",
    "Comparing live drawdowns with the range from a Monte Carlo of the backtest tells you whether a bad run is within expectations or a sign the edge has gone."
  ],
  math=[
    ("Annualised Sharpe ratio", r"SR = \frac{\bar r - r_f}{\sigma_r}\sqrt{252}"),
    ("Drawdown", r"DD_t = 1 - \frac{V_t}{\max_{s \le t} V_s}"),
    ("Calmar ratio", r"\text{Calmar} = \frac{\text{CAGR}}{\max_t DD_t}")
  ],
  reading=[
    "A rolling Sharpe that stays below zero for longer than the backtest ever did is a warning sign.",
    "Compare the current drawdown with the 95th-percentile drawdown from simulations.",
    "Long recovery times matter as much as depth."
  ],
  uses=[
    "Monitoring a live strategy for decay.",
    "Season reports that show risk as well as return.",
    "Comparing strategies or funds on risk-adjusted terms."
  ],
  pitfalls=[
    "Short windows are noisy; a bad quarter can happen to a good strategy.",
    "Sharpe ignores skew: strategies that sell tail risk look great until they don't.",
    "Smoothed or infrequently valued returns understate volatility."
  ],
  code='''r = strategy_returns                              # daily returns of your account or strategy
roll_sharpe = r.rolling(63).mean() / r.rolling(63).std() * np.sqrt(252)
equity = (1 + r).cumprod()
drawdown = 1 - equity / equity.cummax()
cagr = equity.iloc[-1] ** (252 / len(r)) - 1
print(f"max drawdown {drawdown.max():.1%}, Calmar {cagr / drawdown.max():.2f}")''',
  related=["trade-monte-carlo", "overfitting", "change-point"]),

"factor-exposure": dict(
  what="Factor models measure how much of a portfolio's return comes from broad, known drivers, such as the market, small companies and value stocks, and how much is genuine skill (alpha).",
  principle=[
    "CAPM explains returns with a single factor, the market. Fama and French added size (small minus big, SMB) and value (high minus low book-to-market, HML); Carhart added momentum.",
    "Regressing a portfolio's excess returns on factor returns gives its exposure to each one, plus an intercept, alpha, the return the factors can't explain.",
    "Indian factor returns are published by IIM Ahmedabad's data library, so the same analysis works for Indian stock portfolios and funds."
  ],
  math=[
    ("CAPM", r"r_i - r_f = \alpha + \beta\,(r_m - r_f) + \varepsilon"),
    ("Fama-French three-factor model", r"r_i - r_f = \alpha + \beta\,(r_m - r_f) + s\,\text{SMB} + h\,\text{HML} + \varepsilon")
  ],
  reading=[
    "A positive SMB loading means a small-cap tilt; positive HML means a value tilt.",
    "Alpha only counts if its t-statistic is clearly significant, usually above 2.",
    "High R² means the factors explain most of the returns; little is left for skill."
  ],
  uses=[
    "Checking whether a fund's or strategy's outperformance is just small-cap or market exposure.",
    "Understanding the hidden tilts in a stock portfolio.",
    "Building hedges against unwanted factor exposure."
  ],
  pitfalls=[
    "Factor exposures change over time.",
    "Alpha estimates are noisy; years of data are needed.",
    "Results depend on which factor data and definitions you use."
  ],
  code='''import statsmodels.api as sm

# rets_monthly: monthly returns with a "portfolio" column; factors: MKT_RF, SMB, HML, RF
df = rets_monthly.join(factors)
y = df["portfolio"] - df["RF"]
fit = sm.OLS(y, sm.add_constant(df[["MKT_RF", "SMB", "HML"]])).fit()
print(fit.params.round(4))
print("alpha t-stat:", round(fit.tvalues["const"], 2))''',
  related=["rolling-beta", "black-litterman", "performance"]),
}
