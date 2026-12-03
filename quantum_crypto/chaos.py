"""High-precision chaotic sequence generators for quantum-inspired encryption.

Uses 50-digit arbitrary-precision Decimal arithmetic for the 1D logistic map
to prevent IEEE-754 float64 precision collapse near the critical point x0 = 0.5
(where f'(0.5) = 0 turns a 1e-10 perturbation into a 1e-20 quadratic term).
Also implements the 3D dissipative quantum logistic map used in Wang et al.
(2022), Entropy 24(2), 251.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal, localcontext
from typing import Literal

import numpy as np


ChaosMode = Literal["logistic", "quantum_logistic"]


@dataclass(frozen=True)
class ChaosKey:
    """Cryptographic key parameters for the chaotic FRQI cipher."""

    x0: float | str = 0.5
    r: float | str = 3.99
    seed: int = 42
    mode: ChaosMode = "logistic"
    beta: float = 4.5
    burn_in: int = 250

    def with_delta(
        self,
        *,
        dx0: str | float = 0.0,
        dr: str | float = 0.0,
        seed: int | None = None,
    ) -> "ChaosKey":
        """Return a perturbed copy of this key with exact Decimal addition."""
        with localcontext() as ctx:
            ctx.prec = 50
            new_x0 = str(Decimal(str(self.x0)) + Decimal(str(dx0)))
            new_r = str(Decimal(str(self.r)) + Decimal(str(dr)))
        return ChaosKey(
            x0=new_x0,
            r=new_r,
            seed=self.seed if seed is None else seed,
            mode=self.mode,
            beta=self.beta,
            burn_in=self.burn_in,
        )


def _to_decimal(val: float | str) -> Decimal:
    return Decimal(str(val))


def _seed_to_decimal_offset(seed: int) -> Decimal:
    digest = hashlib.sha256(f"frqi-perm-seed:{seed}".encode("utf-8")).digest()
    frac = Decimal(int.from_bytes(digest[:12], "big")) / Decimal(1 << 96)
    return frac * Decimal("0.37") + Decimal("0.03125")


def generate_logistic_sequence(
    length: int,
    x0: float | str = 0.5,
    r: float | str = 3.99,
    burn_in: int = 250,
    precision: int = 50,
) -> np.ndarray:
    """Generate a sequence from x_{n+1} = r * x_n * (1 - x_n) in high precision."""
    if length <= 0:
        raise ValueError("length must be positive")

    with localcontext() as ctx:
        ctx.prec = precision
        x = _to_decimal(x0)
        r_dec = _to_decimal(r)
        one = Decimal(1)

        for _ in range(burn_in):
            x = r_dec * x * (one - x)

        out = np.empty(length, dtype=np.float64)
        for i in range(length):
            x = r_dec * x * (one - x)
            out[i] = float(x)
    return out


def generate_quantum_logistic_sequence(
    length: int,
    x0: float | str = 0.5,
    r: float | str = 3.99,
    beta: float = 4.5,
    burn_in: int = 250,
    precision: int = 50,
) -> np.ndarray:
    """Generate a sequence from the 3D quantum logistic map (Wang et al. 2022).

    Coupled equations with quantum correlation fluctuations y_n, z_n and
    dissipation parameter beta:
        x_{n+1} = r (x_n - x_n^2) - r * z_n
        y_{n+1} = -y_n * e^{-2*beta} + e^{-beta} * r * ((2 - 2*x_n)*y_n - 2*x_n*z_n)
        z_{n+1} = -z_n * e^{-2*beta} + e^{-beta} * r * ((2 - 2*x_n)*z_n - 2*x_n*y_n - x_n)
    """
    if length <= 0:
        raise ValueError("length must be positive")

    with localcontext() as ctx:
        ctx.prec = precision
        x = _to_decimal(x0)
        r_dec = _to_decimal(r)
        beta_dec = _to_decimal(beta)
        e_neg_b = (-beta_dec).exp()
        e_neg_2b = (-Decimal(2) * beta_dec).exp()

        y = Decimal("0.00125")
        z = Decimal("0.00075")
        two = Decimal(2)

        def step(xv: Decimal, yv: Decimal, zv: Decimal) -> tuple[Decimal, Decimal, Decimal]:
            nx = r_dec * (xv - xv * xv) - r_dec * zv
            ny = -yv * e_neg_2b + e_neg_b * r_dec * ((two - two * xv) * yv - two * xv * zv)
            nz = -zv * e_neg_2b + e_neg_b * r_dec * ((two - two * xv) * zv - two * xv * yv - xv)
            # Keep bounded in (0, 1) if extreme r is explored during sweeps
            nx = max(Decimal("1e-12"), min(Decimal("0.999999999999"), nx))
            return nx, ny, nz

        for _ in range(burn_in):
            x, y, z = step(x, y, z)

        out = np.empty(length, dtype=np.float64)
        for i in range(length):
            x, y, z = step(x, y, z)
            out[i] = float(x)
    return out


def generate_keystreams(n_pixels: int, key: ChaosKey) -> tuple[np.ndarray, np.ndarray]:
    """Generate independent permutation and diffusion chaotic sequences.

    Both streams depend sensitively on x0 and r; the permutation stream also
    incorporates `key.seed` so changing the permutation seed alters scrambling
    even when (x0, r) remain fixed.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        x0_dec = _to_decimal(key.x0)
        perm_x0 = (x0_dec + _seed_to_decimal_offset(key.seed)) % Decimal(1)
        if perm_x0 <= Decimal("0.01") or perm_x0 >= Decimal("0.99") or abs(perm_x0 - Decimal("0.5")) < Decimal("1e-4"):
            perm_x0 = (perm_x0 + Decimal("0.13719")) % Decimal("0.95") + Decimal("0.02")

    gen_fn = (
        generate_logistic_sequence
        if key.mode == "logistic"
        else lambda length, x0, r, burn_in: generate_quantum_logistic_sequence(
            length, x0=x0, r=r, beta=key.beta, burn_in=burn_in
        )
    )

    perm_seq = gen_fn(n_pixels, str(perm_x0), key.r, key.burn_in)
    diff_seq = gen_fn(4 * n_pixels + 16, key.x0, key.r, key.burn_in)
    return perm_seq, diff_seq


def compute_lyapunov_logistic(r: float, n_steps: int = 2000, burn_in: int = 300) -> float:
    """Compute the Lyapunov exponent lambda = mean(ln|r * (1 - 2x)|) for logistic map."""
    x = 0.371
    for _ in range(burn_in):
        x = r * x * (1.0 - x)
    total = 0.0
    for _ in range(n_steps):
        x = r * x * (1.0 - x)
        deriv = abs(r * (1.0 - 2.0 * x))
        total += np.log(max(deriv, 1e-15))
    return float(total / n_steps)
