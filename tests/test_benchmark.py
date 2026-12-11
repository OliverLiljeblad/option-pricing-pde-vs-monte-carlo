"""Tests for the reproducible professional comparison benchmark."""

import pandas as pd

from optionpricing.benchmark import BenchmarkConfig, run_benchmark


def test_benchmark_reports_error_runtime_and_mc_uncertainty() -> None:
    """Verify every method produces the fields needed for comparison."""
    config = BenchmarkConfig(
        pde_resolutions=((10, 20),),
        monte_carlo_resolutions=((5, 100),),
        mc_replicates=2,
        timing_repeats=1,
    )

    results = run_benchmark(config)

    assert isinstance(results, pd.DataFrame)
    assert set(results["method"]) == {
        "Explicit PDE",
        "Implicit PDE",
        "Crank-Nicolson",
        "Monte Carlo",
    }
    assert results["absolute_error"].notna().all()
    assert results["runtime_seconds"].gt(0).all()

    monte_carlo = results[results["method"] == "Monte Carlo"].iloc[0]
    assert monte_carlo["standard_error"] > 0.0
    assert monte_carlo["confidence_interval_low"] < monte_carlo["confidence_interval_high"]
