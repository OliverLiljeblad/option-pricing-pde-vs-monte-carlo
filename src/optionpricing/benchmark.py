"""Reproducible accuracy, uncertainty, and runtime benchmarks."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.stats import norm

from .black_scholes import call_price
from .monte_carlo import estimate_call_monte_carlo
from .pde_solver import solve_crank_nicolson, solve_explicit, solve_implicit


@dataclass(frozen=True)
class BenchmarkConfig:
    """Contract and numerical settings for a benchmark run."""

    S: float = 100.0
    K: float = 100.0
    T: float = 1.0
    r: float = 0.05
    sigma: float = 0.20
    S_max: float = 200.0
    pde_resolutions: tuple[tuple[int, int], ...] = (
        (50, 500),
        (100, 2_000),
        (200, 8_000),
    )
    monte_carlo_resolutions: tuple[tuple[int, int], ...] = (
        (10, 5_000),
        (25, 10_000),
        (50, 20_000),
    )
    mc_replicates: int = 10
    timing_repeats: int = 3
    seed: int = 2026
    confidence_level: float = 0.95
    antithetic: bool = True


def _timed(function) -> tuple[float, float]:
    """Return a function result and elapsed wall-clock time."""
    start = perf_counter()
    result = function()
    return result, perf_counter() - start


def _pde_row(
    method: str,
    solver,
    config: BenchmarkConfig,
    n_space: int,
    n_time: int,
) -> dict[str, object]:
    """Benchmark one deterministic PDE resolution."""
    solver_kwargs = {
        "S": config.S,
        "K": config.K,
        "T": config.T,
        "r": config.r,
        "sigma": config.sigma,
        "n_space": n_space,
        "n_time": n_time,
        "S_max": config.S_max,
    }
    solver(**solver_kwargs)  # Warm up imports and linear algebra setup.
    timings = [
        _timed(lambda: solver(**solver_kwargs))[1]
        for _ in range(config.timing_repeats)
    ]
    estimate = solver(**solver_kwargs)
    reference = call_price(config.S, config.K, config.T, config.r, config.sigma)
    return {
        "method": method,
        "resolution": f"Nx={n_space}, Nt={n_time}",
        "n_space": n_space,
        "n_time": n_time,
        "n_paths": np.nan,
        "estimate": estimate,
        "reference": reference,
        "absolute_error": abs(estimate - reference),
        "relative_error": abs(estimate - reference) / reference,
        "standard_error": np.nan,
        "confidence_interval_low": np.nan,
        "confidence_interval_high": np.nan,
        "runtime_seconds": float(np.mean(timings)),
        "runtime_std_seconds": float(np.std(timings, ddof=1))
        if len(timings) > 1
        else 0.0,
        "replicates": config.timing_repeats,
    }


def _monte_carlo_row(
    config: BenchmarkConfig,
    n_steps: int,
    n_paths: int,
) -> dict[str, object]:
    """Benchmark one Monte Carlo resolution across independent seeds."""
    estimates = []
    runtimes = []
    for replicate in range(config.mc_replicates):
        seed = config.seed + replicate
        start = perf_counter()
        estimates.append(
            estimate_call_monte_carlo(
                config.S,
                config.K,
                config.T,
                config.r,
                config.sigma,
                n_steps,
                n_paths,
                seed=seed,
                antithetic=config.antithetic,
                confidence_level=config.confidence_level,
            )
        )
        runtimes.append(perf_counter() - start)

    prices = np.array([estimate.price for estimate in estimates])
    reference = call_price(config.S, config.K, config.T, config.r, config.sigma)
    mean_price = float(np.mean(prices))
    standard_error = float(np.std(prices, ddof=1) / np.sqrt(len(prices)))
    margin = float(norm.ppf(0.5 + config.confidence_level / 2.0) * standard_error)
    return {
        "method": "Monte Carlo",
        "resolution": f"Nt={n_steps}, paths={n_paths}",
        "n_space": np.nan,
        "n_time": n_steps,
        "n_paths": n_paths,
        "estimate": mean_price,
        "reference": reference,
        "absolute_error": abs(mean_price - reference),
        "relative_error": abs(mean_price - reference) / reference,
        "standard_error": standard_error,
        "confidence_interval_low": mean_price - margin,
        "confidence_interval_high": mean_price + margin,
        "runtime_seconds": float(np.mean(runtimes)),
        "runtime_std_seconds": float(np.std(runtimes, ddof=1))
        if len(runtimes) > 1
        else 0.0,
        "replicates": config.mc_replicates,
    }


def run_benchmark(config: BenchmarkConfig | None = None) -> pd.DataFrame:
    """Run all methods and return a tidy comparison table.

    The PDE methods are deterministic, so timing repeats estimate wall-clock
    variability. Monte Carlo uses independent seeds to estimate sampling
    uncertainty and reports a 95% normal-approximation interval.
    """
    config = config or BenchmarkConfig()
    if config.mc_replicates < 2:
        raise ValueError("mc_replicates must be at least 2.")
    if config.timing_repeats < 1:
        raise ValueError("timing_repeats must be at least 1.")

    rows = []
    for method, solver in (
        ("Explicit PDE", solve_explicit),
        ("Implicit PDE", solve_implicit),
        ("Crank-Nicolson", solve_crank_nicolson),
    ):
        for n_space, n_time in config.pde_resolutions:
            rows.append(_pde_row(method, solver, config, n_space, n_time))

    for n_steps, n_paths in config.monte_carlo_resolutions:
        rows.append(_monte_carlo_row(config, n_steps, n_paths))

    return pd.DataFrame(rows)


def save_benchmark_plot(results: pd.DataFrame, path: str) -> None:
    """Save a log-log absolute-error versus runtime comparison plot."""
    import matplotlib.pyplot as plt

    fig, axis = plt.subplots(figsize=(8, 5))
    for method, group in results.groupby("method", sort=False):
        axis.plot(
            group["runtime_seconds"],
            group["absolute_error"],
            marker="o",
            label=method,
        )
    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.set_xlabel("Mean runtime (seconds)")
    axis.set_ylabel("Absolute pricing error")
    axis.set_title("Pricing accuracy versus computational cost")
    axis.grid(True, which="both", alpha=0.25)
    axis.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)
