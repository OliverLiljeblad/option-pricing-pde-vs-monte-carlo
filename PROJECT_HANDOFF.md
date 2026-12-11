# Project handoff instructions

Use this file as the starting point when returning to the project.

## Current repository state

The project is currently on the `main` branch. Check `git status --short`
before making changes because benchmark and Monte Carlo work may be unstaged.

The following work is complete:

- Exact Black-Scholes call and put prices
- Analytical delta and gamma
- Euler-Maruyama Monte Carlo simulation
- Antithetic variates
- Explicit finite-difference PDE solver
- Implicit finite-difference PDE solver
- Crank-Nicolson PDE solver
- Full PDE solution grids for all three finite-difference schemes
- Explicit stability diagnostics
- Reproducible PDE convergence and stability experiment
- Full PDE solution-surface visualization
- Reproducible PDE-versus-Monte-Carlo benchmark
- Word final paper with references, figures, page numbers, and table of contents
- Unit tests for all implemented numerical methods
- GitHub Actions testing with Python 3.11
- Nine reproducible analysis notebooks and saved figures
- Illustrative SPX case study
- Real-data-informed SPX validation using a stored Cboe snapshot

## First commands when resuming

From the repository root:

```bash
git status --short --branch
python3 -m pytest
```

The expected test result is currently:

```text
24 passed
```

If dependencies are missing, create a virtual environment and install the
project:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```

## Notebook order

Run notebooks from `notebooks/` with:

```bash
jupyter lab
```

The notebooks are ordered as follows:

1. `01_monte_carlo_paths.ipynb`
2. `02_monte_carlo_convergence.ipynb`
3. `03_antithetic_variance_reduction.ipynb`
4. `04_method_comparison.ipynb`
5. `05_explicit_stability.ipynb`
6. `06_accuracy_vs_runtime.ipynb`
7. `07_numerical_greeks.ipynb`
8. `08_spx_case_study.ipynb`
9. `09_real_spx_validation.ipynb`

Each notebook saves its figure to `figures/` and is linked from `README.md`.

## Real-data validation notes

The real-data notebook reads:

```text
data/spx_snapshot.csv
```

The snapshot contains a delayed Cboe SPX level and 30-day volatility
indicator. The notebook uses explicit assumptions for strike, expiration,
interest rate, and dividends. It is not a live valuation and does not yet
compare against historical option bid/ask prices.

## Where to continue

The paper is generated at
`report/black_scholes_pde_final_paper.docx`. Before submission, read it once
in Word and update the table of contents if prompted. Include or preserve:

- Geometric Brownian motion and Black-Scholes assumptions
- Black-Scholes PDE
- Feynman-Kac connection
- Euler-Maruyama and antithetic variates
- Explicit, implicit, and Crank-Nicolson schemes
- Explicit-scheme stability results
- Convergence and runtime comparisons
- Delta and gamma results
- Illustrative and real-data-informed SPX studies
- Limitations and conclusions

The report should treat the PDE analysis as the main contribution and use
Monte Carlo as Feynman-Kac-based validation. Before adding another pricing
method, document the derivations, stability condition, convergence results,
and the limitations of the truncated asset domain.

Before making new changes, inspect the relevant notebook, source module, and
tests. After changes, run:

```bash
python3 -m pytest
git diff --check
git status --short
```
