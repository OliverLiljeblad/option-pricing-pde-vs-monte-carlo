"""Tests for the explicit finite-difference PDE solver."""

import pytest

from optionpricing.black_scholes import call_price
from optionpricing.pde_solver import solve_crank_nicolson, solve_explicit, solve_implicit


S = 100.0
K = 100.0
T = 1.0
r = 0.05
sigma = 0.20


def test_explicit_solver_approaches_black_scholes_reference() -> None:
    """Verify a stable explicit grid gives a close benchmark price."""
    finite_difference_price = solve_explicit(
        S,
        K,
        T,
        r,
        sigma,
        n_space=100,
        n_time=1_000,
        S_max=200.0,
    )
    exact_price = call_price(S, K, T, r, sigma)

    assert finite_difference_price == pytest.approx(exact_price, abs=0.15)


def test_explicit_solver_handles_put_options() -> None:
    """Verify the solver supports the put payoff and boundary conditions."""
    price = solve_explicit(
        S,
        K,
        T,
        r,
        sigma,
        n_space=100,
        n_time=1_000,
        option_type="put",
        S_max=200.0,
    )

    assert price > 0.0


def test_implicit_solver_approaches_black_scholes_reference() -> None:
    """Verify the implicit method gives a close benchmark price."""
    finite_difference_price = solve_implicit(
        S,
        K,
        T,
        r,
        sigma,
        n_space=100,
        n_time=100,
        S_max=200.0,
    )
    exact_price = call_price(S, K, T, r, sigma)

    assert finite_difference_price == pytest.approx(exact_price, abs=0.15)


def test_implicit_solver_remains_finite_with_coarse_time_grid() -> None:
    """Verify implicit time stepping remains finite with very few time steps."""
    price = solve_implicit(
        S,
        K,
        T,
        r,
        sigma,
        n_space=100,
        n_time=2,
        S_max=200.0,
    )

    assert price > 0.0


def test_crank_nicolson_approaches_black_scholes_reference() -> None:
    """Verify Crank-Nicolson gives a close benchmark price."""
    finite_difference_price = solve_crank_nicolson(
        S,
        K,
        T,
        r,
        sigma,
        n_space=100,
        n_time=100,
        S_max=200.0,
    )
    exact_price = call_price(S, K, T, r, sigma)

    assert finite_difference_price == pytest.approx(exact_price, abs=0.10)


def test_crank_nicolson_error_decreases_with_grid_refinement() -> None:
    """Verify refined Crank-Nicolson grids reduce the pricing error."""
    exact_price = call_price(S, K, T, r, sigma)
    coarse_error = abs(
        solve_crank_nicolson(S, K, T, r, sigma, 50, 100, S_max=200.0) - exact_price
    )
    fine_error = abs(
        solve_crank_nicolson(S, K, T, r, sigma, 100, 200, S_max=200.0) - exact_price
    )

    assert fine_error < coarse_error


def test_zero_time_returns_intrinsic_value() -> None:
    """Verify the PDE solver returns the payoff at maturity."""
    assert solve_explicit(S, K, 0.0, r, sigma, 10, 1) == pytest.approx(0.0)
    assert solve_explicit(110.0, K, 0.0, r, sigma, 10, 1) == pytest.approx(10.0)
    assert solve_implicit(S, K, 0.0, r, sigma, 10, 1) == pytest.approx(0.0)
    assert solve_crank_nicolson(S, K, 0.0, r, sigma, 10, 1) == pytest.approx(0.0)


def test_invalid_pde_inputs_raise_value_error() -> None:
    """Verify invalid grid and option parameters are rejected."""
    with pytest.raises(ValueError):
        solve_explicit(S, K, T, r, sigma, n_space=1, n_time=10)
    with pytest.raises(ValueError):
        solve_explicit(S, K, T, r, sigma, n_space=10, n_time=0)
    with pytest.raises(ValueError):
        solve_explicit(S, K, T, r, sigma, n_space=10, n_time=10, S_max=S)
    with pytest.raises(ValueError):
        solve_explicit(S, K, T, r, sigma, n_space=10, n_time=10, option_type="stock")
