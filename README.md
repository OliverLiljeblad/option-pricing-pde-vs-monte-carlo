# Option Pricing: PDE vs Monte Carlo

This project compares two numerical approaches for pricing European options on the S&P 500: finite-difference solutions of the Black-Scholes PDE and Monte Carlo simulation of geometric Brownian motion. The numerical results will be benchmarked against the exact closed-form Black-Scholes formula.

## Project overview

The model is geometric Brownian motion under the risk-neutral measure:

`dS = r S dt + sigma S dW`.

The project will study convergence rates, explicit-scheme stability, accuracy versus runtime, and the estimation of delta and gamma, ending with an S&P 500 (SPX) case study.

## Methods

The PDE method solves

`V_t + r S V_S + 0.5 sigma^2 S^2 V_SS - r V = 0`

with explicit, implicit, and Crank-Nicolson finite-difference schemes. The Monte Carlo method approximates the same risk-neutral expectation by simulating geometric Brownian motion with Euler-Maruyama and antithetic variates.

The connection between the two methods is the Feynman-Kac theorem: the Black-Scholes PDE solution equals the discounted expected payoff under the risk-neutral SDE. This provides a common mathematical basis for comparing their prices and numerical errors.

## Repository structure

```text
src/optionpricing/
  black_scholes.py   # Exact prices and Greeks
  pde_solver.py      # Explicit, implicit, and Crank-Nicolson PDE solvers
  monte_carlo.py     # Euler-Maruyama and antithetic simulation interfaces
data/                # Reproducible market-data snapshots
tests/               # Unit and benchmark tests
scripts/
run_professional_comparison.py  # Reproducible accuracy/uncertainty/runtime study
run_pde_convergence.py          # PDE convergence and stability experiment
notebooks/           # Experiments and visualizations
figures/             # Generated figures
report/              # Course report materials
```

## Visuals

The first visualization shows sample stock-price paths generated with the
Euler-Maruyama Monte Carlo method:

![Monte Carlo stock-price paths](figures/monte_carlo_paths.png)

The second visualization shows convergence toward the exact Black-Scholes
price as the number of simulated paths increases:

![Monte Carlo convergence](figures/monte_carlo_convergence.png)

The third visualization compares ordinary Monte Carlo with antithetic
variates using the same total number of simulated paths:

![Antithetic variance reduction](figures/antithetic_variance_reduction.png)

The fourth visualization compares all implemented pricing methods against the
exact Black-Scholes benchmark:

![Pricing method comparison](figures/method_comparison.png)

The fifth visualization demonstrates the explicit finite-difference
stability limit by comparing coarse and refined time grids:

![Explicit PDE stability](figures/explicit_stability.png)

The sixth visualization compares accuracy against runtime for several
resolutions of each numerical method:

![Accuracy versus runtime](figures/accuracy_vs_runtime.png)

The seventh visualization compares numerical delta and gamma with the
analytical Black-Scholes Greeks:

![Numerical Greeks](figures/numerical_greeks.png)

The eighth visualization is an illustrative S&P 500 case study comparing
prices, delta, and gamma:

![SPX case study](figures/spx_case_study.png)

The ninth visualization runs a reproducible real-data-informed validation
using a stored delayed Cboe SPX snapshot:

![Real SPX validation](figures/real_spx_validation.png)

The notebook that creates this figure is
[`notebooks/01_monte_carlo_paths.ipynb`](notebooks/01_monte_carlo_paths.ipynb).
The convergence experiment is in
[`notebooks/02_monte_carlo_convergence.ipynb`](notebooks/02_monte_carlo_convergence.ipynb).
The variance-reduction experiment is in
[`notebooks/03_antithetic_variance_reduction.ipynb`](notebooks/03_antithetic_variance_reduction.ipynb).
The full method comparison is in
[`notebooks/04_method_comparison.ipynb`](notebooks/04_method_comparison.ipynb).
The explicit stability experiment is in
[`notebooks/05_explicit_stability.ipynb`](notebooks/05_explicit_stability.ipynb).
The accuracy-runtime experiment is in
[`notebooks/06_accuracy_vs_runtime.ipynb`](notebooks/06_accuracy_vs_runtime.ipynb).
The numerical Greeks experiment is in
[`notebooks/07_numerical_greeks.ipynb`](notebooks/07_numerical_greeks.ipynb).
The illustrative SPX case study is in
[`notebooks/08_spx_case_study.ipynb`](notebooks/08_spx_case_study.ipynb).
The real-data validation is in
[`notebooks/09_real_spx_validation.ipynb`](notebooks/09_real_spx_validation.ipynb).
All notebooks use fixed seeds so the examples are reproducible.

For the main PDE numerical-analysis experiment, run:

```bash
python scripts/run_pde_convergence.py
```

This writes `results/pde_convergence.csv` and
`figures/pde_convergence.png`. It reports pricing error and observed
convergence rates for the explicit, implicit, and Crank–Nicolson schemes,
along with the explicit-scheme stability number.

For the main numerical comparison, run:

```bash
python scripts/run_professional_comparison.py
```

This writes `results/professional_comparison.csv` and
`figures/professional_comparison.png`. The table compares absolute error
against the exact Black-Scholes price and runtime for all three PDE schemes
and Monte Carlo. Monte Carlo results use independent seeds and report a
standard error and 95% normal-approximation confidence interval.

To run the notebook locally:

```bash
jupyter lab
```

Open any notebook from the `notebooks/` folder and run all cells. The real-data
snapshot used by the final validation is stored in
[`data/spx_snapshot.csv`](data/spx_snapshot.csv). The remaining work is to
assemble the written report from the completed analyses.

## Getting started

Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Install the package and its dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

Run the test suite:

```bash
pytest
```

## Results

The reproducible benchmark is generated by
`scripts/run_professional_comparison.py`. Its primary comparison is absolute
pricing error versus runtime; the full numerical table also records grid
resolution, path count, Monte Carlo uncertainty, and timing variability.

## Limitations

- Volatility is assumed constant.
- The risk-free interest rate is assumed constant.
- Dividends are ignored.
- The current scope focuses on European options under the Black-Scholes model.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
