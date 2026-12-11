"""Run reproducible PDE convergence and explicit-stability experiments."""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from optionpricing.black_scholes import call_price
from optionpricing.pde_solver import (
    explicit_stability_limit,
    explicit_stability_number,
    solve_crank_nicolson_grid,
    solve_explicit_grid,
    solve_implicit_grid,
)


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"


def _observed_rates(errors: list[float]) -> list[float | None]:
    """Return base-two observed convergence rates for successive grids."""
    rates: list[float | None] = [None]
    for previous, current in zip(errors, errors[1:]):
        rates.append(float(np.log(previous / current) / np.log(2.0)))
    return rates


def run_convergence_experiment() -> pd.DataFrame:
    """Run all PDE schemes over matched spatial and temporal refinements."""
    S, K, T, r, sigma, S_max = 100.0, 100.0, 1.0, 0.05, 0.20, 200.0
    reference = call_price(S, K, T, r, sigma)
    resolutions = (25, 50, 100, 200)
    rows: list[dict[str, object]] = []

    methods = (
        ("Explicit", solve_explicit_grid),
        ("Implicit", solve_implicit_grid),
        ("Crank-Nicolson", solve_crank_nicolson_grid),
    )
    for method, solver in methods:
        method_rows: list[dict[str, object]] = []
        errors: list[float] = []
        for n_space in resolutions:
            if method == "Explicit":
                n_time = 2 * explicit_stability_limit(T, r, sigma, n_space)
            else:
                n_time = 4 * n_space
            solution = solver(
                K,
                T,
                r,
                sigma,
                n_space,
                n_time,
                S_max=S_max,
            )
            estimate = solution.interpolate(S)
            error = abs(estimate - reference)
            errors.append(error)
            method_rows.append(
                {
                    "method": method,
                    "n_space": n_space,
                    "n_time": n_time,
                    "estimate": estimate,
                    "reference": reference,
                    "absolute_error": error,
                    "explicit_stability_number": (
                        explicit_stability_number(
                            T, r, sigma, n_space, n_time
                        )
                        if method == "Explicit"
                        else np.nan
                    ),
                }
            )
        for row, rate in zip(method_rows, _observed_rates(errors)):
            row["observed_rate"] = rate
        rows.extend(method_rows)

    return pd.DataFrame(rows)


def save_convergence_plot(results: pd.DataFrame, path: Path) -> None:
    """Save error-convergence and explicit-stability plots."""
    figure, (error_axis, stability_axis) = plt.subplots(1, 2, figsize=(12, 4.5))
    for method, group in results.groupby("method", sort=False):
        error_axis.loglog(
            group["n_space"],
            group["absolute_error"],
            marker="o",
            label=method,
        )
    error_axis.set_xlabel("Spatial grid intervals")
    error_axis.set_ylabel("Absolute pricing error")
    error_axis.set_title("PDE grid convergence")
    error_axis.grid(True, which="both", alpha=0.25)
    error_axis.legend()

    explicit = results[results["method"] == "Explicit"]
    stability_axis.plot(
        explicit["n_space"],
        explicit["explicit_stability_number"],
        marker="o",
        label="Explicit stability number",
    )
    stability_axis.axhline(1.0, color="black", linestyle="--", label="Limit")
    stability_axis.set_xlabel("Spatial grid intervals")
    stability_axis.set_ylabel("Stability number")
    stability_axis.set_title("Explicit scheme stability")
    stability_axis.grid(True, alpha=0.25)
    stability_axis.legend()

    figure.tight_layout()
    figure.savefig(path, dpi=180)
    plt.close(figure)


def main() -> None:
    """Run the experiment and save its table and figure."""
    RESULTS.mkdir(exist_ok=True)
    results = run_convergence_experiment()
    output_csv = RESULTS / "pde_convergence.csv"
    output_figure = FIGURES / "pde_convergence.png"
    results.to_csv(output_csv, index=False)
    save_convergence_plot(results, output_figure)
    print(results.to_string(index=False, float_format=lambda value: f"{value:.6g}"))
    print(f"\nSaved {output_csv}")
    print(f"Saved {output_figure}")


if __name__ == "__main__":
    main()
