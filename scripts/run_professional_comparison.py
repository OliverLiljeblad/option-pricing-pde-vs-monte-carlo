"""Run and save the reproducible PDE-versus-Monte-Carlo benchmark."""

from pathlib import Path

from optionpricing.benchmark import run_benchmark, save_benchmark_plot


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"


def main() -> None:
    """Run the benchmark and write its table and figure."""
    RESULTS.mkdir(exist_ok=True)
    results = run_benchmark()
    results.to_csv(RESULTS / "professional_comparison.csv", index=False)
    save_benchmark_plot(results, str(FIGURES / "professional_comparison.png"))
    print(results.to_string(index=False, float_format=lambda value: f"{value:.6g}"))
    print(f"\nSaved {RESULTS / 'professional_comparison.csv'}")
    print(f"Saved {FIGURES / 'professional_comparison.png'}")


if __name__ == "__main__":
    main()
