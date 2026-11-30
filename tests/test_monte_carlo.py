"""Tests for Euler-Maruyama and antithetic Monte Carlo pricing."""

import numpy as np
import pytest

from optionpricing.black_scholes import call_price
from optionpricing.monte_carlo import (
    price_call_monte_carlo,
    simulate_antithetic_paths,
    simulate_euler_maruyama,
)


S = 100.0
K = 100.0
T = 1.0
r = 0.05
sigma = 0.20


def test_euler_maruyama_paths_have_expected_shape_and_initial_value() -> None:
    """Verify every path starts at S and has n_steps + 1 observations."""
    paths = simulate_euler_maruyama(S, T, r, sigma, n_steps=12, n_paths=25, seed=7)

    assert paths.shape == (25, 13)
    assert np.all(paths[:, 0] == S)


def test_simulation_is_reproducible_with_a_seed() -> None:
    """Verify the same seed produces the same simulated paths."""
    first = simulate_euler_maruyama(S, T, r, sigma, 10, 8, seed=42)
    second = simulate_euler_maruyama(S, T, r, sigma, 10, 8, seed=42)

    assert np.array_equal(first, second)


def test_antithetic_paths_use_opposite_random_increments() -> None:
    """Verify antithetic paths are generated as a matched pair."""
    paths, antithetic_paths = simulate_antithetic_paths(S, T, r, sigma, 1, 1, seed=3)
    rng = np.random.default_rng(3)
    increment = rng.standard_normal()
    dt = T

    expected_first = S + r * S * dt + sigma * S * np.sqrt(dt) * increment
    expected_second = S + r * S * dt - sigma * S * np.sqrt(dt) * increment

    assert paths[0, -1] == pytest.approx(expected_first)
    assert antithetic_paths[0, -1] == pytest.approx(expected_second)


def test_monte_carlo_price_approaches_black_scholes_reference() -> None:
    """Verify a sufficiently large simulation is close to the exact price."""
    estimate = price_call_monte_carlo(
        S, K, T, r, sigma, n_steps=50, n_paths=20_000, seed=123
    )
    exact = call_price(S, K, T, r, sigma)

    assert estimate == pytest.approx(exact, abs=0.15)


def test_antithetic_variates_reduce_estimator_variance() -> None:
    """Verify paired paths reduce variation across repeated estimates."""
    plain_estimates = [
        price_call_monte_carlo(S, K, T, r, sigma, 25, 1_000, seed=seed, antithetic=False)
        for seed in range(20)
    ]
    antithetic_estimates = [
        price_call_monte_carlo(S, K, T, r, sigma, 25, 1_000, seed=seed, antithetic=True)
        for seed in range(20)
    ]

    assert np.var(antithetic_estimates, ddof=1) < np.var(plain_estimates, ddof=1)


def test_invalid_simulation_inputs_raise_value_error() -> None:
    """Verify invalid simulation sizes and financial inputs are rejected."""
    with pytest.raises(ValueError):
        simulate_euler_maruyama(0.0, T, r, sigma, 10, 10)
    with pytest.raises(ValueError):
        simulate_euler_maruyama(S, T, r, sigma, 0, 10)
    with pytest.raises(ValueError):
        simulate_euler_maruyama(S, T, r, sigma, 10, 0)
    with pytest.raises(ValueError):
        price_call_monte_carlo(S, -K, T, r, sigma, 10, 10)
