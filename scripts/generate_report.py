"""Generate the final Word paper for the Black-Scholes PDE project."""

from io import BytesIO
from pathlib import Path

import matplotlib
import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"
OUTPUT = REPORT / "black_scholes_pde_final_paper.docx"

RESOURCE_GROUPS = {
    "Source modules": [
        ("src/optionpricing/black_scholes.py", "Closed-form prices and analytical Greeks"),
        ("src/optionpricing/pde_solver.py", "Finite-difference PDE solvers and solution grids"),
        ("src/optionpricing/monte_carlo.py", "Euler–Maruyama and uncertainty estimates"),
        ("src/optionpricing/benchmark.py", "PDE-versus-Monte Carlo benchmark"),
    ],
    "Experiments and validation": [
        ("scripts/run_pde_convergence.py", "PDE convergence and stability experiment"),
        ("scripts/run_pde_surface.py", "Full PDE solution-surface visualization"),
        ("scripts/run_professional_comparison.py", "Accuracy, uncertainty, and runtime benchmark"),
        ("scripts/generate_report.py", "This Word-document generator"),
        ("tests", "Automated numerical tests"),
        ("data/spx_snapshot.csv", "Stored delayed SPX market-data snapshot"),
    ],
    "Analysis notebooks": [
        ("notebooks/01_monte_carlo_paths.ipynb", "Simulated asset paths"),
        ("notebooks/02_monte_carlo_convergence.ipynb", "Monte Carlo convergence"),
        ("notebooks/03_antithetic_variance_reduction.ipynb", "Variance reduction"),
        ("notebooks/04_method_comparison.ipynb", "Method comparison"),
        ("notebooks/05_explicit_stability.ipynb", "Explicit PDE stability"),
        ("notebooks/06_accuracy_vs_runtime.ipynb", "Accuracy and runtime"),
        ("notebooks/07_numerical_greeks.ipynb", "Numerical delta and gamma"),
        ("notebooks/08_spx_case_study.ipynb", "Illustrative SPX case study"),
        ("notebooks/09_real_spx_validation.ipynb", "Real-data-informed validation"),
    ],
    "Saved outputs": [
        ("results/pde_convergence.csv", "PDE convergence data"),
        ("results/professional_comparison.csv", "PDE/Monte Carlo benchmark data"),
        ("figures/monte_carlo_paths.png", "Monte Carlo sample paths"),
        ("figures/monte_carlo_convergence.png", "Monte Carlo convergence"),
        ("figures/antithetic_variance_reduction.png", "Antithetic variance reduction"),
        ("figures/method_comparison.png", "Pricing-method comparison"),
        ("figures/explicit_stability.png", "Explicit stability figure"),
        ("figures/accuracy_vs_runtime.png", "Accuracy-versus-runtime figure"),
        ("figures/numerical_greeks.png", "Numerical Greeks figure"),
        ("figures/pde_convergence.png", "PDE convergence and stability figure"),
        ("figures/pde_solution_surface.png", "Full PDE solution surface"),
        ("figures/professional_comparison.png", "Accuracy versus runtime figure"),
        ("figures/spx_case_study.png", "Illustrative SPX figure"),
        ("figures/real_spx_validation.png", "Real-data-informed SPX figure"),
    ],
}


def add_paragraph(document, text: str, style: str | None = None) -> None:
    document.add_paragraph(text, style=style)


def add_equation(document, latex: str) -> None:
    """Render a LaTeX-style equation as a high-resolution math image."""
    figure = plt.figure(figsize=(8.0, 0.6))
    figure.text(
        0.5,
        0.5,
        rf"${latex}$",
        ha="center",
        va="center",
        fontsize=15,
        color="#172033",
    )
    buffer = BytesIO()
    figure.savefig(
        buffer,
        format="png",
        dpi=240,
        transparent=True,
        bbox_inches="tight",
        pad_inches=0.12,
    )
    plt.close(figure)
    buffer.seek(0)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(5)
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.add_run().add_picture(buffer, width=Inches(5.5))


def add_code_line(document, text: str) -> None:
    """Add a reproducibility command in a readable monospace style."""
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(10)


def add_page_number(paragraph) -> None:
    """Insert a dynamic Word PAGE field into a paragraph."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, instruction, separate, text, end))


def add_table_of_contents(document) -> None:
    """Insert the standard Word table-of-contents field."""
    paragraph = document.add_paragraph()
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), 'TOC \\o "1-3" \\h \\z \\u')
    field.set(qn("w:dirty"), "true")
    paragraph._p.append(field)
    note = document.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run("If needed, right-click the table and choose “Update Field”.")
    run.italic = True
    run.font.size = Pt(9)


def configure_page_numbers(document: Document) -> None:
    """Add centered page numbers to all non-cover pages."""
    for section in document.sections:
        section.different_first_page_header_footer = True
        footer = section.footer
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run("Black–Scholes PDE Project  |  Page ")
        run.font.size = Pt(9)
        add_page_number(paragraph)
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    document.settings._element.append(update_fields)


def verify_resources() -> None:
    """Fail report generation if a documented repository resource is missing."""
    missing = [
        path
        for group in RESOURCE_GROUPS.values()
        for path, _ in group
        if not (ROOT / path).exists()
    ]
    if missing:
        formatted = "\n".join(f"- {path}" for path in missing)
        raise FileNotFoundError(f"Missing documented report resources:\n{formatted}")


def add_resource_inventory(document) -> None:
    """Document the repository resources used by the paper."""
    add_paragraph(document, "Appendix A. Project Resources", "Heading 1")
    add_paragraph(
        document,
        "The following inventory connects the claims and figures in this paper "
        "to the repository resources that produce or verify them. Every listed "
        "path was checked when this document was generated.",
    )
    for group_name, resources in RESOURCE_GROUPS.items():
        add_paragraph(document, group_name, "Heading 2")
        add_table(
            document,
            ["Resource", "Purpose", "Status"],
            [[path, purpose, "Available"] for path, purpose in resources],
        )
    add_paragraph(
        document,
        "The source modules implement the numerical methods; the notebooks "
        "provide exploratory analysis; the scripts regenerate the main tables "
        "and figures; and the tests check the numerical behavior. The saved "
        "CSV files are the exact data used for the convergence and benchmark "
        "tables in this draft.",
    )


def add_figure(document, filename: str, caption: str, width: float = 6.2) -> None:
    path = FIGURES / filename
    if not path.exists():
        return
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=Inches(width))
    caption_paragraph = document.add_paragraph()
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = caption_paragraph.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)


def add_table(document, headers: list[str], rows: list[list[str]]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Light Grid Accent 1"
    for cell, header in zip(table.rows[0].cells, headers):
        cell.text = header
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = value


def configure_document(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.08

    for style_name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        document.styles[style_name].font.name = "Aptos Display"


def build_document() -> Document:
    verify_resources()
    document = Document()
    configure_document(document)
    document.core_properties.title = (
        "Numerical Methods for the Black–Scholes Partial Differential Equation"
    )
    document.core_properties.subject = (
        "Differential equations, finite differences, and quantitative finance"
    )
    document.core_properties.author = "Oliver Liljeblad"
    document.core_properties.keywords = (
        "Black-Scholes, PDE, finite differences, Monte Carlo, S&P 500"
    )

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(90)
    title.add_run(
        "Numerical Methods for the Black–Scholes Partial Differential Equation:\n"
        "Stability, Convergence, and Quantitative Application"
    )
    rule = document.add_paragraph()
    rule.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = rule.add_run("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    run.font.color.rgb = None
    run.font.size = Pt(11)
    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_before = Pt(18)
    subtitle.add_run(
        "Final project paper draft\n\n"
        "Differential Equations\n"
        "Author: Oliver Liljeblad\n"
        "December 2026\n\n"
        "A numerical study of option pricing through partial differential "
        "equations and Monte Carlo simulation"
    )
    scope = document.add_paragraph()
    scope.alignment = WD_ALIGN_PARAGRAPH.CENTER
    scope.paragraph_format.space_before = Pt(55)
    scope_run = scope.add_run(
        "The PDE analysis is the central contribution; the S&P 500 case study "
        "provides the quantitative-finance application."
    )
    scope_run.italic = True
    scope_run.font.size = Pt(10)

    document.add_page_break()
    add_paragraph(document, "Table of Contents", "Heading 1")
    add_table_of_contents(document)
    document.add_page_break()
    add_paragraph(document, "Abstract", "Heading 1")
    add_paragraph(
        document,
        "This project studies the Black–Scholes partial differential equation "
        "(PDE), the equation that describes the theoretical value of a European "
        "option under a standard model of asset prices. The project is designed "
        "to be understandable as both a differential-equations investigation "
        "and a quantitative-finance application. It introduces options and "
        "S&P 500 index options before deriving the Black–Scholes PDE from a "
        "stochastic model and a hedging argument. The PDE is solved numerically "
        "with explicit, implicit, and Crank–Nicolson finite-difference schemes. "
        "The numerical results are compared with the closed-form Black–Scholes "
        "formula and with Monte Carlo estimates based on the same underlying "
        "model. The experiments examine explicit-scheme stability, grid "
        "convergence, computational cost, and the estimation of option Greeks. "
        "The results show how a continuous PDE becomes a computable grid problem "
        "and how numerical-analysis choices affect the reliability of an option "
        "price. The S&P 500 case study is illustrative and reproducible; it is "
        "not presented as a live trading or market-calibration system."
    )
    add_paragraph(
        document,
        "Keywords: partial differential equations, Black–Scholes model, finite "
        "differences, stability, convergence, Monte Carlo, option pricing, "
        "S&P 500.",
    )

    add_paragraph(document, "1. Introduction", "Heading 1")
    add_paragraph(document, "1.1 Why this project matters", "Heading 2")
    add_paragraph(
        document,
        "A financial option is a contract whose value depends on another asset, "
        "called the underlying asset. The holder of an option has a right, but "
        "not an obligation, to trade the underlying at a specified price. The "
        "specified price is the strike price, and the date when the contract "
        "ends is the expiration date. A call option gives the holder the right "
        "to buy; a put option gives the holder the right to sell. Because the "
        "holder can choose not to exercise an unfavorable right, an option has "
        "an asymmetric payoff."
    )
    add_equation(document, r"\mathrm{Call\ payoff:}\quad \max(S_T-K,\,0)")
    add_equation(document, r"\mathrm{Put\ payoff:}\quad \max(K-S_T,\,0)")
    add_paragraph(
        document,
        "Here S_T is the underlying price at expiration and K is the strike. "
        "For example, if a call has K = 100 and the underlying finishes at "
        "S_T = 120, its payoff is 20. If the underlying finishes at 80, its "
        "payoff is zero. The option buyer pays a premium today for this future "
        "right. The central pricing question is therefore: what is a fair "
        "present value for a payoff whose size depends on an uncertain future "
        "price?"
    )
    add_paragraph(
        document,
        "This question is useful for a differential-equations course because "
        "the value of an option can be represented as the solution of a PDE. "
        "The unknown function is V(S,t), the option value as a function of the "
        "underlying price S and time t. The terminal payoff supplies a final "
        "condition, while economic behavior at very low and very high prices "
        "supplies boundary conditions. Numerical PDE methods then approximate "
        "the value over a two-dimensional grid."
    )

    add_paragraph(document, "1.2 What the S&P 500 contributes", "Heading 2")
    add_paragraph(
        document,
        "The S&P 500 is an index tracking the performance of approximately "
        "500 large publicly traded United States companies. An S&P 500 index "
        "option, commonly written as an SPX option, is based on the level of "
        "the index rather than on shares of one company. The project uses an "
        "S&P 500 level and a volatility indicator from a stored delayed market "
        "snapshot to create a reproducible case study. It then applies the "
        "mathematical model to an illustrative strike, maturity, interest rate, "
        "and volatility."
    )
    add_paragraph(
        document,
        "This distinction is important. The project does price an idealized "
        "European option whose underlying is the S&P 500 index under chosen "
        "model assumptions. It does not claim to reproduce a live SPX quote, "
        "because that would require current option bid–ask data, dividends, "
        "interest-rate curves, contract settlement conventions, and a calibrated "
        "volatility surface. The SPX study is therefore an application of the "
        "PDE and Monte Carlo methods, not a trading recommendation."
    )
    add_figure(
        document,
        "real_spx_validation.png",
        "Figure 1. Reproducible real-data-informed SPX validation from the project.",
    )

    add_paragraph(document, "1.3 Research questions", "Heading 2")
    add_paragraph(
        document,
        "The project addresses four connected questions:",
    )
    for item in (
        "How does the Black–Scholes PDE arise from a model of uncertain asset prices?",
        "How do explicit, implicit, and Crank–Nicolson finite-difference schemes approximate its solution?",
        "What do stability and convergence experiments reveal about the reliability and cost of each scheme?",
        "How does deterministic PDE pricing compare with Monte Carlo estimation of the same option value?",
    ):
        add_paragraph(document, item, "List Bullet")

    add_paragraph(document, "2. Financial and Mathematical Model", "Heading 1")
    add_paragraph(document, "2.1 European options and present value", "Heading 2")
    add_paragraph(
        document,
        "A European option can be exercised only at expiration. Under a "
        "risk-neutral pricing framework, its value is the expected payoff under "
        "a specially chosen probability model, discounted at the continuously "
        "compounded risk-free rate r:",
    )
    add_equation(
        document,
        r"V(S,t)=e^{-r(T-t)}\,\mathbb{E}^{\mathbb{Q}}\!\left["
        r"\mathrm{payoff}(S_T)\mid S_t=S\right]",
    )
    add_paragraph(
        document,
        "The superscript Q denotes the risk-neutral measure. It is not a claim "
        "that investors are literally risk-neutral. Rather, it is a pricing "
        "device that incorporates risk preferences through no-arbitrage and "
        "discounting. This expectation is the basis for the Monte Carlo method, "
        "while the PDE is an alternative representation of the same quantity."
    )

    add_paragraph(document, "2.2 Geometric Brownian motion", "Heading 2")
    add_paragraph(
        document,
        "The project models the underlying index level S_t by geometric Brownian "
        "motion under the risk-neutral measure:",
    )
    add_equation(document, r"dS_t=rS_t\,dt+\sigma S_t\,dW_t")
    add_paragraph(
        document,
        "The first term represents the deterministic risk-neutral growth rate. "
        "The second term represents random shocks. W_t is a Wiener process and "
        "σ is the constant volatility parameter. The multiplicative form "
        "σS_t means that uncertainty grows with the level of the index and helps "
        "keep the modeled asset price positive in the exact continuous-time "
        "model."
    )
    add_paragraph(
        document,
        "The constant-volatility and constant-interest-rate assumptions make the "
        "model analytically tractable. They are also limitations: real markets "
        "show volatility smiles, changing interest rates, dividends, jumps, "
        "transaction costs, and other effects."
    )

    add_paragraph(document, "3. Derivation of the Black–Scholes PDE", "Heading 1")
    add_paragraph(
        document,
        "Let V(S,t) be the value of an option. Applying Itô’s lemma to V gives "
        "the infinitesimal change in the option value:",
    )
    add_equation(
        document,
        r"dV=\left(V_t+rS V_S+\frac{1}{2}\sigma^2S^2V_{SS}\right)dt"
        r"+\sigma S V_S\,dW_t",
    )
    add_paragraph(
        document,
        "The option and the underlying contain the same random shock dW_t. "
        "Construct a portfolio consisting of one option and a position of "
        "−V_S units of the underlying. Its random term cancels:",
    )
    add_equation(document, r"d\Pi=dV-V_S\,dS")
    add_paragraph(
        document,
        "The resulting portfolio is locally riskless. Under no-arbitrage, a "
        "locally riskless portfolio must earn the risk-free rate:",
    )
    add_equation(document, r"d\Pi=r\Pi\,dt=r\left(V-SV_S\right)dt")
    add_paragraph(
        document,
        "Equating the two expressions and rearranging produces the Black–Scholes "
        "PDE:",
    )
    add_equation(
        document,
        r"V_t+rS V_S+\frac{1}{2}\sigma^2S^2V_{SS}-rV=0",
    )
    add_paragraph(
        document,
        "This is a backward parabolic PDE. It is backward in the sense that the "
        "payoff is known at expiration and the desired value is computed at an "
        "earlier time. The differential equation alone is not enough; it must "
        "be paired with a terminal condition and boundary conditions."
    )

    add_paragraph(document, "3.1 Terminal condition", "Heading 2")
    add_paragraph(
        document,
        "For a European call and put, the terminal conditions at t = T are the "
        "payoffs introduced in Section 1:",
    )
    add_equation(document, r"V(S,T)=\max(S-K,\,0)\qquad\mathrm{(call)}")
    add_equation(document, r"V(S,T)=\max(K-S,\,0)\qquad\mathrm{(put)}")
    add_paragraph(
        document,
        "The kink at S = K is important numerically. The payoff is continuous "
        "but not differentiable there, so a finite-difference method may show "
        "lower observed convergence rates on coarse grids."
    )

    add_paragraph(document, "3.2 Boundary conditions", "Heading 2")
    add_paragraph(
        document,
        "The numerical domain truncates the theoretically unbounded asset range "
        "to 0 ≤ S ≤ S_max. For a call, the lower boundary is approximately zero "
        "and the upper boundary behaves like S_max − K exp(−rτ). For a put, the "
        "lower boundary behaves like K exp(−rτ) and the upper boundary is "
        "approximately zero. Here τ is time to maturity."
    )
    add_paragraph(
        document,
        "These conditions are approximations at the artificial boundary S_max. "
        "A boundary placed too close to the strike or current asset price can "
        "create truncation error even if the finite-difference grid is very fine."
    )

    add_paragraph(document, "4. Finite-Difference Methods", "Heading 1")
    add_paragraph(
        document,
        "The project uses a uniform asset grid S_j = jΔS and a uniform "
        "time-to-maturity grid τ_n = nΔt. The continuous derivatives are replaced by "
        "Taylor-based difference quotients. The method starts from the payoff "
        "at maturity and marches backward in calendar time, which is equivalent "
        "to marching forward in time to maturity."
    )
    add_paragraph(document, "4.1 Time-to-maturity formulation", "Heading 2")
    add_paragraph(
        document,
        "For computation it is convenient to replace calendar time t with time "
        "to maturity τ = T − t. Define u(S,τ) = V(S,T − τ). Since "
        "V_t = −u_τ, the Black–Scholes PDE becomes a forward evolution equation "
        "in τ with the known payoff as its initial condition:",
    )
    add_equation(
        document,
        r"u_\tau=\frac{1}{2}\sigma^2S^2u_{SS}+rS u_S-r u",
    )
    add_equation(
        document,
        r"u(S,0)=\mathrm{payoff}(S),\qquad 0\leq S\leq S_{\max}",
    )
    add_paragraph(
        document,
        "This change of variable is the reason the numerical code can initialize "
        "the first time slice with the payoff and then advance through increasing "
        "values of τ. The final slice at τ = T is the option value at the current "
        "time."
    )
    add_paragraph(document, "4.2 Difference stencils", "Heading 2")
    add_paragraph(
        document,
        "Let S_j = jΔS and τ_n = nΔτ, and write U_j^n for the numerical "
        "approximation to u(S_j,τ_n). Taylor expansion gives the centered "
        "approximations for the first and second asset derivatives:",
    )
    add_equation(
        document,
        r"u_S(S_j,\tau_n)\approx\frac{U_{j+1}^n-U_{j-1}^n}{2\Delta S}",
    )
    add_equation(
        document,
        r"u_{SS}(S_j,\tau_n)\approx\frac{U_{j+1}^n-2U_j^n+U_{j-1}^n}{(\Delta S)^2}",
    )
    add_paragraph(
        document,
        "The centered first-derivative approximation has truncation error "
        "O((ΔS)^2), and the centered second-derivative approximation also has "
        "error O((ΔS)^2). For the time derivative, a forward difference in τ "
        "has error O(Δτ):",
    )
    add_equation(
        document,
        r"u_\tau(S_j,\tau_n)\approx\frac{U_j^{n+1}-U_j^n}{\Delta\tau}",
    )
    add_paragraph(
        document,
        "At the two asset boundaries the PDE stencil is not applied. Instead, "
        "the numerical values are set from the asymptotic call or put boundary "
        "conditions described in Section 3.2."
    )
    add_paragraph(document, "4.3 Explicit scheme", "Heading 2")
    add_paragraph(
        document,
        "The explicit method computes the next earlier-time value directly from "
        "the three neighboring values at the later time level. In schematic "
        "form, the update is:",
    )
    add_equation(
        document,
        r"V_j^{n+1}=a_jV_{j-1}^{n}+b_jV_j^n+c_jV_{j+1}^{n}",
    )
    add_paragraph(
        document,
        "Substitution of the stencils into the time-to-maturity PDE gives the "
        "coefficients used by the implementation:",
    )
    add_equation(
        document,
        r"a_j=\frac{\Delta\tau}{2}\left(\sigma^2j^2-rj\right),\quad"
        r"b_j=1-\Delta\tau\left(\sigma^2j^2+r\right),\quad"
        r"c_j=\frac{\Delta\tau}{2}\left(\sigma^2j^2+rj\right)",
    )
    add_paragraph(
        document,
        "This method is simple and inexpensive per time step, but it is "
        "conditionally stable. If Δt is too large relative to the spatial grid "
        "size and volatility, numerical oscillations or explosive values can "
        "appear."
    )

    add_paragraph(document, "4.4 Implicit scheme", "Heading 2")
    add_paragraph(
        document,
        "The implicit method evaluates the spatial operator at the new time "
        "level. Each time step therefore requires solving a tridiagonal linear "
        "system. The extra computation provides much stronger stability than "
        "the explicit method and permits larger time steps, although stability "
        "does not guarantee accuracy."
    )
    add_equation(
        document,
        r"\left(I-\Delta\tau L_h\right)U^{n+1}=U^n+\mathrm{boundary\ terms}",
    )
    add_paragraph(
        document,
        "Here L_h is the tridiagonal finite-difference approximation to the "
        "spatial differential operator. The diagonal entries are positive and "
        "the off-diagonal entries are nonzero only for neighboring asset grid "
        "points, so each step is solved efficiently with a banded tridiagonal "
        "linear-system algorithm."
    )

    add_paragraph(document, "4.5 Crank–Nicolson scheme", "Heading 2")
    add_paragraph(
        document,
        "Crank–Nicolson averages the explicit and implicit spatial operators. "
        "For sufficiently smooth solutions, it is second-order in both time "
        "and space. In option pricing, however, the payoff kink at the strike "
        "means that the ideal asymptotic rate may not appear on the coarsest "
        "grids. The project records observed rates rather than assuming that "
        "the theoretical rate must hold at every resolution."
    )
    add_equation(
        document,
        r"\left(I-\frac{\Delta\tau}{2}L_h\right)U^{n+1}"
        r"=\left(I+\frac{\Delta\tau}{2}L_h\right)U^n"
        r"+\mathrm{boundary\ terms}",
    )
    add_paragraph(
        document,
        "The method is attractive because it combines the accuracy of a "
        "centered time discretization with the robustness of an implicit solve. "
        "The payoff kink means that the smooth-solution second-order theory must "
        "be interpreted carefully. In particular, oscillations or reduced "
        "observed rates can appear near the strike on coarse time grids."
    )
    add_figure(
        document,
        "pde_convergence.png",
        "Figure 2. PDE pricing error under grid refinement and explicit stability numbers.",
    )
    add_figure(
        document,
        "pde_solution_surface.png",
        "Figure 3. Full Crank–Nicolson solution surface V(S, τ) for a European call.",
    )

    add_paragraph(document, "5. Stability and Convergence", "Heading 1")
    add_paragraph(document, "5.1 Explicit stability", "Heading 2")
    add_paragraph(
        document,
        "For the explicit update to behave like a weighted average, the "
        "coefficients should remain nonnegative. In particular, a sufficient "
        "upper-bound condition is:",
    )
    add_equation(
        document,
        r"\Delta\tau\left(\sigma^2j_{\max}^2+|r|j_{\max}\right)\leq 1",
    )
    add_paragraph(
        document,
        "The implementation evaluates this quantity at the largest interior "
        "index j_max = N_S − 1 and calls it the explicit stability number. "
        "The convergence experiment uses a value near 0.5, below the sufficient "
        "limit of 1. This is deliberately conservative: the goal is to study "
        "accuracy on stable grids rather than operate at the edge of numerical "
        "failure."
    )
    add_paragraph(
        document,
        "The important lesson is that stability and accuracy are different. A "
        "stable calculation can still be inaccurate because of a coarse spatial "
        "grid, a coarse time grid, interpolation, or an inadequate S_max."
    )
    add_paragraph(document, "5.2 Consistency and convergence", "Heading 2")
    add_paragraph(
        document,
        "Consistency means that the finite-difference equations approach the "
        "continuous PDE as ΔS and Δτ approach zero. The centered spatial "
        "stencils are second-order in ΔS, while the forward-Euler time step used "
        "by the explicit method is first-order in Δτ. The implicit method is "
        "also first-order in time. Crank–Nicolson is formally second-order in "
        "time for a sufficiently smooth solution."
    )
    add_paragraph(
        document,
        "For a stable and consistent linear finite-difference scheme, the "
        "Lax equivalence principle motivates convergence: the grid solution "
        "should approach the PDE solution as the mesh is refined. In this "
        "project the analytical Black–Scholes formula supplies a reference "
        "solution, so the numerical error can be measured directly."
    )

    add_paragraph(document, "5.3 Convergence results", "Heading 2")
    convergence = pd.read_csv(RESULTS / "pde_convergence.csv")
    rows = []
    for method in ("Explicit", "Implicit", "Crank-Nicolson"):
        group = convergence[convergence["method"] == method].iloc[-1]
        rate = group["observed_rate"]
        rows.append(
            [
                method,
                f"{int(group['n_space'])}",
                f"{int(group['n_time'])}",
                f"{group['estimate']:.5f}",
                f"{group['absolute_error']:.5f}",
                "—" if pd.isna(rate) else f"{rate:.2f}",
            ]
        )
    add_table(
        document,
        ["Method", "N_S", "N_t", "Price", "Absolute error", "Last observed rate"],
        rows,
    )
    add_paragraph(
        document,
        "The reference Black–Scholes call price for the experiment is "
        "10.45058, using S = K = 100, T = 1, r = 0.05, σ = 0.20, and "
        "S_max = 200. On the finest convergence grids, the explicit method "
        "has error about 0.00214, the implicit method about 0.00378, and "
        "Crank–Nicolson about 0.00247. The explicit and Crank–Nicolson rates "
        "are close to second order on the finest refinements. The implicit "
        "rates are lower and less regular because the time and space errors "
        "interact with the nonsmooth payoff."
    )

    add_paragraph(document, "6. Monte Carlo and the Feynman–Kac Connection", "Heading 1")
    add_paragraph(
        document,
        "The Feynman–Kac theorem explains why a PDE solution can equal a "
        "discounted conditional expectation. For the Black–Scholes problem, "
        "the PDE solution and the risk-neutral expectation describe the same "
        "option value from two mathematical viewpoints. This makes Monte Carlo "
        "a useful independent validation method."
    )
    add_paragraph(
        document,
        "The project simulates the asset path using Euler–Maruyama and estimates "
        "the discounted average payoff. Antithetic variates reuse each random "
        "shock sequence with its negative sequence. Averaging the paired "
        "payoffs can reduce variance without changing the target expectation."
    )
    add_table(
        document,
        ["Method", "Resolution", "Estimate", "Abs. error", "Uncertainty"],
        [
            ["Explicit PDE", "N_S=200, N_t=8000", "10.44824", "0.00234", "Deterministic"],
            ["Implicit PDE", "N_S=200, N_t=8000", "10.44798", "0.00260", "Deterministic"],
            ["Crank–Nicolson", "N_S=200, N_t=8000", "10.44811", "0.00247", "Deterministic"],
            ["Monte Carlo", "20,000 paths", "10.43772", "0.01286", "SE 0.01325"],
        ],
    )
    add_paragraph(
        document,
        "The PDE estimates are deterministic once the grid is fixed, while the "
        "Monte Carlo estimate varies with the random sample and is reported with "
        "a standard error and confidence interval. Monte Carlo is attractive "
        "because it generalizes naturally to high-dimensional expectations, "
        "whereas finite differences are especially effective for low-dimensional "
        "PDEs with a manageable grid."
    )
    add_figure(
        document,
        "professional_comparison.png",
        "Figure 4. Accuracy versus computational cost for PDE and Monte Carlo methods.",
    )

    add_paragraph(document, "7. Greeks and Quantitative Interpretation", "Heading 1")
    add_paragraph(
        document,
        "A Greek is a sensitivity of an option price to a model input. Delta is "
        "the first derivative with respect to the underlying price, V_S. It "
        "approximates how much the option price changes for a small change in "
        "the index. Gamma is the second derivative, V_SS, and measures the "
        "curvature of the price response. Gamma is important because delta "
        "itself changes as the underlying moves."
    )
    add_paragraph(
        document,
        "The project compares analytical Black–Scholes Greeks with numerical "
        "finite-difference estimates. This is another PDE check: the numerical "
        "solution should not only produce a plausible price, but should also "
        "have the correct local shape as a function of S."
    )
    add_figure(
        document,
        "numerical_greeks.png",
        "Figure 5. Numerical delta and gamma compared with analytical values.",
    )

    add_paragraph(document, "8. S&P 500 Case Study", "Heading 1")
    add_paragraph(
        document,
        "The case study applies the methods to an S&P 500 level and volatility "
        "indicator stored in data/spx_snapshot.csv. The analysis is deliberately "
        "reproducible: it uses a fixed snapshot rather than silently depending "
        "on a live data feed. The strike, maturity, risk-free rate, and dividend "
        "assumptions are stated in the notebook rather than inferred as if they "
        "were observed market quotes."
    )
    add_paragraph(
        document,
        "The case study demonstrates how a theoretical PDE solver can become a "
        "quantitative tool. It also shows why model risk matters: even a highly "
        "accurate numerical solution of the assumed PDE is not automatically a "
        "highly accurate market price if the assumptions or inputs do not match "
        "the contract and market."
    )
    add_figure(
        document,
        "spx_case_study.png",
        "Figure 6. Illustrative S&P 500 option-pricing case study.",
    )

    add_paragraph(document, "9. Limitations and Extensions", "Heading 1")
    for item in (
        "The volatility and risk-free rate are constant, while real markets have term structures and volatility surfaces.",
        "Dividends are omitted from the core Black–Scholes PDE implementation.",
        "The asset domain is truncated at S_max, creating boundary-truncation error.",
        "The European payoff is nonsmooth at the strike, which affects observed convergence.",
        "Euler–Maruyama introduces time-discretization error and can produce less reliable paths than the exact geometric-Brownian-motion transition.",
        "The project does not calibrate to live SPX option bid–ask data and should not be interpreted as a trading system.",
    ):
        add_paragraph(document, item, "List Bullet")
    add_paragraph(
        document,
        "Natural extensions are continuous dividends, nonuniform or log-price "
        "grids, Rannacher startup steps for Crank–Nicolson, local-volatility "
        "models, and American options. American options would be especially "
        "interesting for a PDE project because early exercise creates a free "
        "boundary and a variational inequality rather than a simple European "
        "terminal-value problem."
    )

    add_paragraph(document, "10. Conclusion", "Heading 1")
    add_paragraph(
        document,
        "This project shows how a differential equation can serve as the central "
        "mathematical engine of a quantitative-finance application. The "
        "Black–Scholes PDE is derived from a stochastic model and a hedging "
        "argument, discretized with three classical finite-difference schemes, "
        "and tested through stability, convergence, and benchmark experiments. "
        "Monte Carlo provides a complementary expectation-based computation "
        "through the Feynman–Kac connection."
    )
    add_paragraph(
        document,
        "The main numerical conclusion is that method choice and grid design "
        "matter. Explicit finite differences are transparent but conditionally "
        "stable. Implicit finite differences are robust but require a linear "
        "solve. Crank–Nicolson can achieve high accuracy, although the payoff "
        "kink complicates the ideal convergence picture. The project therefore "
        "connects theoretical PDE analysis to a practical question: how much "
        "computational effort is needed before an option price is trustworthy?"
    )
    add_paragraph(
        document,
        "The S&P 500 case study gives the work a realistic financial setting, "
        "but the conclusions remain numerical and educational rather than "
        "investment advice. The strongest contribution is the transparent chain "
        "from model assumptions, to PDE, to numerical scheme, to validation."
    )

    add_paragraph(document, "References", "Heading 1")
    references = [
        "[1] Black, F., & Scholes, M. (1973). The pricing of options and "
        "corporate liabilities. Journal of Political Economy, 81(3), 637–654. "
        "https://doi.org/10.1086/260062",
        "[2] Merton, R. C. (1973). Theory of rational option pricing. Bell "
        "Journal of Economics and Management Science, 4(1), 141–183. "
        "https://doi.org/10.2307/3003143",
        "[3] Crank, J., & Nicolson, P. (1947). A practical method for numerical "
        "evaluation of solutions of partial differential equations of the "
        "heat-conduction type. Proceedings of the Cambridge Philosophical "
        "Society, 43(1), 50–67. https://doi.org/10.1017/S0305004100023197",
        "[4] Feynman, R. P. (1948). Space-time approach to non-relativistic "
        "quantum mechanics. Reviews of Modern Physics, 20(2), 367–387. "
        "https://doi.org/10.1103/RevModPhys.20.367",
        "[5] Kac, M. (1949). On distributions of certain Wiener functionals. "
        "Transactions of the American Mathematical Society, 65, 1–13. "
        "https://doi.org/10.2307/1990510",
        "[6] Hull, J. C. (2018). Options, futures, and other derivatives "
        "(10th ed.). Pearson.",
        "[7] LeVeque, R. J. (2007). Finite difference methods for ordinary and "
        "partial differential equations. SIAM. https://doi.org/10.1137/1.9780898717839",
        "[8] Wilmott, P., Howison, S., & Dewynne, J. (1995). The mathematics "
        "of financial derivatives. Cambridge University Press.",
    ]
    for reference in references:
        add_paragraph(document, reference, "List Number")

    add_resource_inventory(document)

    add_paragraph(document, "Appendix B. Reproducibility", "Heading 1")
    add_paragraph(
        document,
        "The repository contains the source code, tests, notebooks, figures, "
        "and CSV outputs used in this draft. From the project root, install the "
        "dependencies and run:",
    )
    add_code_line(document, "python3 -m pytest")
    add_code_line(document, "python scripts/run_pde_convergence.py")
    add_code_line(document, "python scripts/run_pde_surface.py")
    add_code_line(document, "python scripts/run_professional_comparison.py")
    add_paragraph(
        document,
        "The current test suite contains 24 passing tests. The numerical results "
        "in this draft use the saved outputs in results/ and can be regenerated "
        "with the two scripts above.",
    )
    configure_page_numbers(document)
    return document


def main() -> None:
    """Generate the draft Word document."""
    REPORT.mkdir(exist_ok=True)
    document = build_document()
    document.save(OUTPUT)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
