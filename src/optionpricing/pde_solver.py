"""Finite-difference solvers for the Black-Scholes PDE."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy.linalg import solve_banded


OptionType = Literal["call", "put"]


@dataclass(frozen=True)
class PDESolution:
    """Finite-difference solution on an asset-price/time-to-maturity grid.

    ``values[j, i]`` is the option value at ``asset_grid[j]`` and
    ``time_grid[i]``. The first time column is maturity and the last column
    is the value at the current time.
    """

    asset_grid: np.ndarray
    time_grid: np.ndarray
    values: np.ndarray
    method: str

    def interpolate(self, asset_price: float) -> float:
        """Interpolate the solution at the current-time slice."""
        if asset_price < self.asset_grid[0] or asset_price > self.asset_grid[-1]:
            raise ValueError("asset_price must lie within the asset grid.")
        return float(np.interp(asset_price, self.asset_grid, self.values[:, -1]))


def explicit_stability_number(
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
) -> float:
    """Return the largest explicit finite-difference stability coefficient.

    For the uniform asset grid used here, the coefficient is evaluated at the
    largest interior grid index. A standard sufficient condition for a
    non-oscillatory explicit scheme is that this number is no greater than
    one.
    """
    if T < 0:
        raise ValueError("T must be non-negative.")
    if sigma < 0:
        raise ValueError("sigma must be non-negative.")
    if not isinstance(n_space, (int, np.integer)) or n_space < 2:
        raise ValueError("n_space must be an integer greater than or equal to 2.")
    if not isinstance(n_time, (int, np.integer)) or n_time < 1:
        raise ValueError("n_time must be a positive integer.")

    dt = T / n_time
    interior_index = n_space - 1
    return float(dt * (sigma**2 * interior_index**2 + abs(r) * interior_index))


def explicit_stability_limit(
    T: float,
    r: float,
    sigma: float,
    n_space: int,
) -> int:
    """Return a conservative minimum number of explicit time steps."""
    if T < 0:
        raise ValueError("T must be non-negative.")
    if sigma < 0:
        raise ValueError("sigma must be non-negative.")
    if not isinstance(n_space, (int, np.integer)) or n_space < 2:
        raise ValueError("n_space must be an integer greater than or equal to 2.")
    coefficient = sigma**2 * (n_space - 1) ** 2 + abs(r) * (n_space - 1)
    if coefficient == 0.0:
        return 1
    return max(1, int(np.ceil(T * coefficient)))


def _validate_inputs(
    S: float,
    K: float,
    T: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType,
    S_max: float | None,
) -> float:
    """Validate PDE inputs and return the selected upper asset boundary."""
    if S <= 0:
        raise ValueError("S must be positive.")
    if K <= 0:
        raise ValueError("K must be positive.")
    if T < 0:
        raise ValueError("T must be non-negative.")
    if sigma < 0:
        raise ValueError("sigma must be non-negative.")
    if not isinstance(n_space, (int, np.integer)) or n_space < 2:
        raise ValueError("n_space must be an integer greater than or equal to 2.")
    if not isinstance(n_time, (int, np.integer)) or n_time < 1:
        raise ValueError("n_time must be a positive integer.")
    if option_type not in {"call", "put"}:
        raise ValueError("option_type must be 'call' or 'put'.")

    upper_boundary = max(2.0 * K, 2.0 * S) if S_max is None else S_max
    if upper_boundary <= S:
        raise ValueError("S_max must be greater than S.")
    return float(upper_boundary)


def _payoff(asset_grid: np.ndarray, K: float, option_type: OptionType) -> np.ndarray:
    """Return the European payoff at maturity on the asset grid."""
    if option_type == "call":
        return np.maximum(asset_grid - K, 0.0)
    return np.maximum(K - asset_grid, 0.0)


def _boundary_values(
    tau: float,
    S_max: float,
    K: float,
    r: float,
    option_type: OptionType,
) -> tuple[float, float]:
    """Return lower and upper boundary values at time-to-maturity tau."""
    discounted_strike = K * np.exp(-r * tau)
    if option_type == "call":
        return 0.0, S_max - discounted_strike
    return discounted_strike, 0.0


def solve_explicit_grid(
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType = "call",
    S_max: float | None = None,
) -> PDESolution:
    """Solve the Black-Scholes PDE and return the complete explicit grid.

    The returned time coordinate is time-to-maturity: the first column is
    the terminal payoff and the final column is the current-time solution.
    """
    upper_boundary = _validate_inputs(
        max(K, 1.0), K, T, sigma, n_space, n_time, option_type, S_max
    )
    if S_max is None:
        upper_boundary = max(2.0 * K, upper_boundary)

    dt = T / n_time
    asset_grid = np.linspace(0.0, upper_boundary, n_space + 1)
    time_grid = np.linspace(T, 0.0, n_time + 1)
    values = np.empty((n_space + 1, n_time + 1))
    values[:, 0] = _payoff(asset_grid, K, option_type)

    interior_indices = np.arange(1, n_space)
    diffusion = sigma**2 * interior_indices**2
    drift = r * interior_indices
    lower = 0.5 * dt * (diffusion - drift)
    middle = 1.0 - dt * (diffusion + r)
    upper = 0.5 * dt * (diffusion + drift)

    for time_index in range(1, n_time + 1):
        tau = time_index * dt
        previous_values = values[:, time_index - 1]
        current_values = previous_values.copy()
        current_values[1:-1] = (
            lower * previous_values[:-2]
            + middle * previous_values[1:-1]
            + upper * previous_values[2:]
        )
        current_values[0], current_values[-1] = _boundary_values(
            tau, upper_boundary, K, r, option_type
        )
        values[:, time_index] = current_values

    return PDESolution(asset_grid, time_grid, values, "explicit")


def _grid_domain(
    K: float,
    T: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType,
    S_max: float | None,
) -> float:
    """Validate grid-only inputs and return the upper asset boundary."""
    return _validate_inputs(
        max(K, 1.0), K, T, sigma, n_space, n_time, option_type, S_max
    )


def solve_implicit_grid(
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType = "call",
    S_max: float | None = None,
) -> PDESolution:
    """Solve the Black-Scholes PDE and return the complete implicit grid."""
    upper_boundary = _grid_domain(
        K, T, sigma, n_space, n_time, option_type, S_max
    )
    dt = T / n_time
    asset_grid = np.linspace(0.0, upper_boundary, n_space + 1)
    time_grid = np.linspace(T, 0.0, n_time + 1)
    values = np.empty((n_space + 1, n_time + 1))
    values[:, 0] = _payoff(asset_grid, K, option_type)

    interior_indices = np.arange(1, n_space)
    diffusion = sigma**2 * interior_indices**2
    drift = r * interior_indices
    lower = -0.5 * dt * (diffusion - drift)
    diagonal = 1.0 + dt * (diffusion + r)
    upper = -0.5 * dt * (diffusion + drift)
    banded_matrix = np.zeros((3, n_space - 1))
    banded_matrix[0, 1:] = upper[:-1]
    banded_matrix[1, :] = diagonal
    banded_matrix[2, :-1] = lower[1:]

    for time_index in range(1, n_time + 1):
        tau = time_index * dt
        previous_values = values[:, time_index - 1]
        boundary_left, boundary_right = _boundary_values(
            tau, upper_boundary, K, r, option_type
        )
        right_hand_side = previous_values[1:-1].copy()
        right_hand_side[0] -= lower[0] * boundary_left
        right_hand_side[-1] -= upper[-1] * boundary_right
        current_values = previous_values.copy()
        current_values[1:-1] = solve_banded(
            (1, 1), banded_matrix, right_hand_side
        )
        current_values[0], current_values[-1] = boundary_left, boundary_right
        values[:, time_index] = current_values

    return PDESolution(asset_grid, time_grid, values, "implicit")


def solve_crank_nicolson_grid(
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType = "call",
    S_max: float | None = None,
) -> PDESolution:
    """Solve the Black-Scholes PDE and return the complete CN grid."""
    upper_boundary = _grid_domain(
        K, T, sigma, n_space, n_time, option_type, S_max
    )
    dt = T / n_time
    asset_grid = np.linspace(0.0, upper_boundary, n_space + 1)
    time_grid = np.linspace(T, 0.0, n_time + 1)
    values = np.empty((n_space + 1, n_time + 1))
    values[:, 0] = _payoff(asset_grid, K, option_type)

    interior_indices = np.arange(1, n_space)
    diffusion = sigma**2 * interior_indices**2
    drift = r * interior_indices
    generator_lower = 0.5 * (diffusion - drift)
    generator_diagonal = -(diffusion + r)
    generator_upper = 0.5 * (diffusion + drift)

    matrix_lower = -0.5 * dt * generator_lower
    matrix_diagonal = 1.0 - 0.5 * dt * generator_diagonal
    matrix_upper = -0.5 * dt * generator_upper
    banded_matrix = np.zeros((3, n_space - 1))
    banded_matrix[0, 1:] = matrix_upper[:-1]
    banded_matrix[1, :] = matrix_diagonal
    banded_matrix[2, :-1] = matrix_lower[1:]

    rhs_lower = 0.5 * dt * generator_lower
    rhs_diagonal = 1.0 + 0.5 * dt * generator_diagonal
    rhs_upper = 0.5 * dt * generator_upper

    for time_index in range(1, n_time + 1):
        tau = time_index * dt
        previous_values = values[:, time_index - 1]
        boundary_left, boundary_right = _boundary_values(
            tau, upper_boundary, K, r, option_type
        )
        right_hand_side = (
            rhs_lower * previous_values[:-2]
            + rhs_diagonal * previous_values[1:-1]
            + rhs_upper * previous_values[2:]
        )
        right_hand_side[0] -= matrix_lower[0] * boundary_left
        right_hand_side[-1] -= matrix_upper[-1] * boundary_right
        current_values = previous_values.copy()
        current_values[1:-1] = solve_banded(
            (1, 1), banded_matrix, right_hand_side
        )
        current_values[0], current_values[-1] = boundary_left, boundary_right
        values[:, time_index] = current_values

    return PDESolution(asset_grid, time_grid, values, "crank-nicolson")


def solve_explicit(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType = "call",
    S_max: float | None = None,
) -> float:
    """Solve the Black-Scholes PDE with an explicit finite-difference scheme.

    Parameters
    ----------
    S : float
        Current underlying asset price at which the solution is evaluated.
    K : float
        Strike price.
    T : float
        Time to maturity in years.
    r : float
        Continuously compounded risk-free interest rate.
    sigma : float
        Constant volatility of the underlying asset.
    n_space : int
        Number of spatial grid intervals.
    n_time : int
        Number of time-step intervals.
    option_type : {"call", "put"}, default="call"
        European option payoff to solve.

    Returns
    -------
    numpy.ndarray
        The interpolated option price at the current asset price S.

    Notes
    -----
    The PDE is V_t + r S V_S + 0.5 sigma^2 S^2 V_SS - r V = 0.
    The explicit scheme computes each earlier-time value directly from
    values at the next time level and is subject to a stability condition.
    The asset domain is [0, S_max], with S_max defaulting to the larger of
    2K and 2S. The grid is uniform in the asset price and time.
    """
    upper_boundary = _validate_inputs(
        S, K, T, sigma, n_space, n_time, option_type, S_max
    )
    if T == 0:
        return float(max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0))

    dt = T / n_time
    asset_grid = np.linspace(0.0, upper_boundary, n_space + 1)
    values = _payoff(asset_grid, K, option_type)

    # Work backward from maturity. At each step, the new values use only
    # values from the later time level, so no linear system is required.
    for time_index in range(1, n_time + 1):
        tau = time_index * dt
        previous_values = values
        values = previous_values.copy()
        interior_indices = np.arange(1, n_space)

        diffusion = sigma**2 * interior_indices**2
        drift = r * interior_indices
        lower = 0.5 * dt * (diffusion - drift)
        middle = 1.0 - dt * (diffusion + r)
        upper = 0.5 * dt * (diffusion + drift)

        values[1:-1] = (
            lower * previous_values[:-2]
            + middle * previous_values[1:-1]
            + upper * previous_values[2:]
        )
        values[0], values[-1] = _boundary_values(
            tau, upper_boundary, K, r, option_type
        )

    return float(np.interp(S, asset_grid, values))


def solve_implicit(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType = "call",
    S_max: float | None = None,
) -> np.ndarray:
    """Solve the Black-Scholes PDE with an implicit finite-difference scheme.

    Parameters
    ----------
    S : float
        Current underlying asset price at which the solution is evaluated.
    K : float
        Strike price.
    T : float
        Time to maturity in years.
    r : float
        Continuously compounded risk-free interest rate.
    sigma : float
        Constant volatility of the underlying asset.
    n_space : int
        Number of spatial grid intervals.
    n_time : int
        Number of time-step intervals.
    option_type : {"call", "put"}, default="call"
        European option payoff to solve.

    Returns
    -------
    float
        The interpolated option price at the current asset price S.

    Notes
    -----
    The implicit scheme solves a tridiagonal linear system at every time step
    for the discretized PDE V_t + r S V_S + 0.5 sigma^2 S^2 V_SS - r V = 0.
    Unlike the explicit method, it is stable for large time steps, although
    accuracy still depends on the spatial and temporal grid resolutions.
    """
    upper_boundary = _validate_inputs(
        S, K, T, sigma, n_space, n_time, option_type, S_max
    )
    if T == 0:
        return float(max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0))

    dt = T / n_time
    asset_grid = np.linspace(0.0, upper_boundary, n_space + 1)
    values = _payoff(asset_grid, K, option_type)
    interior_indices = np.arange(1, n_space)
    diffusion = sigma**2 * interior_indices**2
    drift = r * interior_indices

    lower = -0.5 * dt * (diffusion - drift)
    diagonal = 1.0 + dt * (diffusion + r)
    upper = -0.5 * dt * (diffusion + drift)

    # solve_banded stores the three diagonals as:
    # [upper diagonal, main diagonal, lower diagonal].
    banded_matrix = np.zeros((3, n_space - 1))
    banded_matrix[0, 1:] = upper[:-1]
    banded_matrix[1, :] = diagonal
    banded_matrix[2, :-1] = lower[1:]

    for time_index in range(1, n_time + 1):
        tau = time_index * dt
        boundary_left, boundary_right = _boundary_values(
            tau, upper_boundary, K, r, option_type
        )
        right_hand_side = values[1:-1].copy()
        right_hand_side[0] -= lower[0] * boundary_left
        right_hand_side[-1] -= upper[-1] * boundary_right
        interior_values = solve_banded((1, 1), banded_matrix, right_hand_side)

        values[1:-1] = interior_values
        values[0], values[-1] = boundary_left, boundary_right

    return float(np.interp(S, asset_grid, values))


def solve_crank_nicolson(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    n_space: int,
    n_time: int,
    option_type: OptionType = "call",
    S_max: float | None = None,
) -> np.ndarray:
    """Solve the Black-Scholes PDE with the Crank-Nicolson scheme.

    Parameters
    ----------
    S : float
        Current underlying asset price at which the solution is evaluated.
    K : float
        Strike price.
    T : float
        Time to maturity in years.
    r : float
        Continuously compounded risk-free interest rate.
    sigma : float
        Constant volatility of the underlying asset.
    n_space : int
        Number of spatial grid intervals.
    n_time : int
        Number of time-step intervals.
    option_type : {"call", "put"}, default="call"
        European option payoff to solve.

    Returns
    -------
    float
        The interpolated option price at the current asset price S.

    Notes
    -----
    Crank-Nicolson averages the explicit and implicit spatial operators,
    giving second-order accuracy in both space and time for smooth solutions.
    It discretizes V_t + r S V_S + 0.5 sigma^2 S^2 V_SS - r V = 0.
    As with the implicit method, each time step requires a tridiagonal solve.
    """
    upper_boundary = _validate_inputs(
        S, K, T, sigma, n_space, n_time, option_type, S_max
    )
    if T == 0:
        return float(max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0))

    dt = T / n_time
    asset_grid = np.linspace(0.0, upper_boundary, n_space + 1)
    values = _payoff(asset_grid, K, option_type)
    interior_indices = np.arange(1, n_space)
    diffusion = sigma**2 * interior_indices**2
    drift = r * interior_indices

    generator_lower = 0.5 * (diffusion - drift)
    generator_diagonal = -(diffusion + r)
    generator_upper = 0.5 * (diffusion + drift)

    # The left-hand matrix is I - dt/2 * L.
    matrix_lower = -0.5 * dt * generator_lower
    matrix_diagonal = 1.0 - 0.5 * dt * generator_diagonal
    matrix_upper = -0.5 * dt * generator_upper
    banded_matrix = np.zeros((3, n_space - 1))
    banded_matrix[0, 1:] = matrix_upper[:-1]
    banded_matrix[1, :] = matrix_diagonal
    banded_matrix[2, :-1] = matrix_lower[1:]

    # The right-hand matrix is I + dt/2 * L.
    rhs_lower = 0.5 * dt * generator_lower
    rhs_diagonal = 1.0 + 0.5 * dt * generator_diagonal
    rhs_upper = 0.5 * dt * generator_upper

    for time_index in range(1, n_time + 1):
        tau = time_index * dt
        boundary_left, boundary_right = _boundary_values(
            tau, upper_boundary, K, r, option_type
        )
        right_hand_side = (
            rhs_lower * values[:-2]
            + rhs_diagonal * values[1:-1]
            + rhs_upper * values[2:]
        )
        right_hand_side[0] -= matrix_lower[0] * boundary_left
        right_hand_side[-1] -= matrix_upper[-1] * boundary_right
        interior_values = solve_banded((1, 1), banded_matrix, right_hand_side)

        values[1:-1] = interior_values
        values[0], values[-1] = boundary_left, boundary_right

    return float(np.interp(S, asset_grid, values))

