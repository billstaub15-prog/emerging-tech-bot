"""Black-Scholes pricing used to estimate option prices when no real option history exists."""
import math

from scipy.stats import norm


def bs_price(spot, strike, t_years, vol, rate, kind):
    if t_years <= 0:
        return max(0.0, spot - strike) if kind == "call" else max(0.0, strike - spot)
    sq = vol * math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * vol * vol) * t_years) / sq
    d2 = d1 - sq
    if kind == "call":
        return spot * norm.cdf(d1) - strike * math.exp(-rate * t_years) * norm.cdf(d2)
    return strike * math.exp(-rate * t_years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def strike_for_delta(spot, t_years, vol, rate, delta, kind):
    """Strike whose Black-Scholes delta equals `delta` (positive for calls, negative for puts)."""
    target = delta if kind == "call" else delta + 1.0  # put delta = call delta - 1
    d1 = norm.ppf(target)
    strike = spot * math.exp(-(d1 * vol * math.sqrt(t_years)) + (rate + 0.5 * vol * vol) * t_years)
    return round_strike(strike, spot)


def round_strike(strike, spot):
    step = 0.5 if spot < 25 else 1.0 if spot < 100 else 2.5 if spot < 250 else 5.0
    return max(step, round(strike / step) * step)
