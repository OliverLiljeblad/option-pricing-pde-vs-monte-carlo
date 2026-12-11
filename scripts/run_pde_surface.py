"""Generate a full Black-Scholes PDE solution-surface figure."""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from optionpricing.pde_solver import solve_crank_nicolson_grid


ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "figures"


def save_pde_surface(path: Path) -> None:
    """Solve a representative call problem and save V(S, tau) as a surface."""
    solution = solve_crank_nicolson_grid(
        K=100.0,
        T=1.0,
        r=0.05,
        sigma=0.20,
        n_space=100,
        n_time=400,
        S_max=200.0,
    )
    asset_grid, time_grid = np.meshgrid(
        solution.asset_grid,
        solution.time_grid,
        indexing="xy",
    )

    figure = plt.figure(figsize=(9, 6))
    axis = figure.add_subplot(111, projection="3d")
    surface = axis.plot_surface(
        asset_grid,
        time_grid,
        solution.values.T,
        cmap="viridis",
        linewidth=0,
        antialiased=True,
    )
    axis.set_xlabel("Underlying price S")
    axis.set_ylabel("Time to maturity τ")
    axis.set_zlabel("Option value V(S, τ)")
    axis.set_title("Crank–Nicolson solution of the Black–Scholes PDE")
    axis.view_init(elev=27, azim=-130)
    figure.colorbar(surface, ax=axis, shrink=0.62, pad=0.12, label="Option value")
    figure.tight_layout()
    figure.savefig(path, dpi=180)
    plt.close(figure)


def main() -> None:
    """Generate the PDE surface figure."""
    FIGURES.mkdir(exist_ok=True)
    output = FIGURES / "pde_solution_surface.png"
    save_pde_surface(output)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
