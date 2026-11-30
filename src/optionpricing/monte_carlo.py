"""Monte Carlo simulation interfaces for geometric Brownian motion."""

import numpy as np


def _validate_simulation_inputs(
    S: float,
    T: float,
    sigma: float,
    n_steps: int,
    n_paths: int,
) -> None:
    """Validate parameters shared by the simulation functions."""
    if S <= 0:
        raise ValueError("S must be positive.")
    if T < 0:
        raise ValueError("T must be non-negative.")
    if sigma < 0:
        raise ValueError("sigma must be non-negative.")
    if not isinstance(n_steps, (int, np.integer)) or n_steps <= 0:
        raise ValueError("n_steps must be a positive integer.")
    if not isinstance(n_paths, (int, np.integer)) or n_paths <= 0:
        raise ValueError("n_paths must be a positive integer.")


def _simulate_from_increments(
    S: float,
    T: float,
    r: float,
    sigma: float,
    increments: np.ndarray,
) -> np.ndarray:
    """Build Euler-Maruyama paths from standard-normal increments."""
    n_paths, n_steps = increments.shape
    paths = np.empty((n_paths, n_steps + 1), dtype=float)
    paths[:, 0] = S

    dt = T / n_steps
    sqrt_dt = np.sqrt(dt)
    for step in range(n_steps):
        previous = paths[:, step]
        paths[:, step + 1] = previous + (
            r * previous * dt + sigma * previous * sqrt_dt * increments[:, step]
        )

    return paths


def simulate_euler_maruyama(
    S: float,
    T: float,
    r: float,
    sigma: float,
    n_steps: int,
    n_paths: int,
    seed: int | None = None,
) -> np.ndarray:
    """Simulate geometric Brownian motion with Euler-Maruyama.

    Parameters
    ----------
    S : float
        Initial underlying asset price.
    T : float
        Time horizon in years.
    r : float
        Constant risk-free rate and drift under the risk-neutral measure.
    sigma : float
        Constant volatility.
    n_steps : int
        Number of time steps per simulated path.
    n_paths : int
        Number of simulated paths.
    seed : int or None, default=None
        Seed for reproducible random-number generation.

    Returns
    -------
    numpy.ndarray
        Simulated asset paths with shape (n_paths, n_steps + 1).

    Notes
    -----
    Euler-Maruyama applies S_(k+1) = S_k + r S_k dt +
    sigma S_k sqrt(dt) Z_k, where Z_k is standard normal and dt = T/n_steps.
    """
    _validate_simulation_inputs(S, T, sigma, n_steps, n_paths)
    rng = np.random.default_rng(seed)
    increments = rng.standard_normal((n_paths, n_steps))
    return _simulate_from_increments(S, T, r, sigma, increments)


def simulate_antithetic_paths(
    S: float,
    T: float,
    r: float,
    sigma: float,
    n_steps: int,
    n_paths: int,
    seed: int | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Simulate paired Euler-Maruyama paths using antithetic variates.

    Parameters
    ----------
    S : float
        Initial underlying asset price.
    T : float
        Time horizon in years.
    r : float
        Constant risk-free rate and drift under the risk-neutral measure.
    sigma : float
        Constant volatility.
    n_steps : int
        Number of time steps per simulated path.
    n_paths : int
        Number of independent normal-noise paths before pairing.
    seed : int or None, default=None
        Seed for reproducible random-number generation.

    Returns
    -------
    tuple[numpy.ndarray, numpy.ndarray]
        Two path arrays generated from opposite normal increments, each with
        shape (n_paths, n_steps + 1).

    Notes
    -----
    For every sequence of standard normal increments Z, the paired path uses
    -Z. Averaging the two resulting payoffs reduces estimator variance without
    changing its expectation.
    """
    _validate_simulation_inputs(S, T, sigma, n_steps, n_paths)
    rng = np.random.default_rng(seed)
    increments = rng.standard_normal((n_paths, n_steps))

    paths = _simulate_from_increments(S, T, r, sigma, increments)
    antithetic_paths = _simulate_from_increments(S, T, r, sigma, -increments)
    return paths, antithetic_paths


def price_call_monte_carlo(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_steps: int,
    n_paths: int,
    seed: int | None = None,
    antithetic: bool = True,
) -> float:
    """Estimate a European call price by Monte Carlo simulation.

    Parameters
    ----------
    S : float
        Initial underlying asset price.
    K : float
        Strike price.
    T : float
        Time to maturity in years.
    r : float
        Constant risk-free rate and drift under the risk-neutral measure.
    sigma : float
        Constant volatility.
    n_steps : int
        Number of Euler-Maruyama time steps per path.
    n_paths : int
        Number of simulated paths.
    seed : int or None, default=None
        Seed for reproducible random-number generation.
    antithetic : bool, default=True
        Whether to use antithetic variates when estimating the payoff mean.

    Returns
    -------
    float
        The discounted Monte Carlo estimate of max(S_T - K, 0).

    Notes
    -----
    The estimator is exp(-r T) times the sample mean of the terminal call
    payoff. With antithetic variates, paired terminal payoffs are averaged
    before the sample mean is taken.
    """
    if K <= 0:
        raise ValueError("K must be positive.")
    _validate_simulation_inputs(S, T, sigma, n_steps, n_paths)

    if T == 0:
        return max(S - K, 0.0)

    discount_factor = np.exp(-r * T)
    if antithetic:
        paths, antithetic_paths = simulate_antithetic_paths(
            S, T, r, sigma, n_steps, n_paths, seed
        )
        payoffs = 0.5 * (
            np.maximum(paths[:, -1] - K, 0.0)
            + np.maximum(antithetic_paths[:, -1] - K, 0.0)
        )
    else:
        paths = simulate_euler_maruyama(S, T, r, sigma, n_steps, n_paths, seed)
        payoffs = np.maximum(paths[:, -1] - K, 0.0)

    return float(discount_factor * np.mean(payoffs))

