"""Stage 1 & 2: Image preparation and FRQI quantum-inspired representation.

Implements:
    - Grayscale conversion and 128x128 resizing into 8-bit uint8 pixels [0, 255].
    - FRQI angle encoding: theta_i = (pi * pixel_i) / 255
    - Conceptual qubit state: |pixel_i> = cos(theta_i / 2)|0> + sin(theta_i / 2)|1>
    - Lossless quantum-inspired operations on FRQI angles (conditional Pauli-X
      gate flipping |0> <-> |1> via theta -> pi - theta, and discrete Ry
      angle modulation).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Union

import numpy as np
from PIL import Image


IMAGE_SIZE = (128, 128)


@dataclass(frozen=True)
class FRQIState:
    """NumPy-backed FRQI-like representation of a 128x128 grayscale image."""

    theta: np.ndarray  # shape (H, W), values in [0, pi]
    cos_half: np.ndarray  # cos(theta / 2), amplitude of |0>
    sin_half: np.ndarray  # sin(theta / 2), amplitude of |1>

    @property
    def shape(self) -> tuple[int, int]:
        return self.theta.shape

    def probability_one(self) -> np.ndarray:
        """Probability P(|1>) = sin^2(theta / 2) for each pixel qubit."""
        return self.sin_half ** 2

    def max_norm_error(self) -> float:
        """Verify |cos(theta/2)|^2 + |sin(theta/2)|^2 == 1 across all pixels."""
        norms = self.cos_half ** 2 + self.sin_half ** 2
        return float(np.max(np.abs(norms - 1.0)))


def prepare_image(
    source: Union[str, Path, Image.Image, np.ndarray],
    size: tuple[int, int] = IMAGE_SIZE,
) -> np.ndarray:
    """Load an image, convert to 8-bit grayscale, and resize to 128x128."""
    if isinstance(source, np.ndarray):
        arr = source
        if arr.ndim == 3:
            pil_img = Image.fromarray(arr.astype(np.uint8)).convert("L")
        else:
            pil_img = Image.fromarray(arr.astype(np.uint8), mode="L")
    elif isinstance(source, Image.Image):
        pil_img = source.convert("L")
    else:
        pil_img = Image.open(source).convert("L")

    if pil_img.size != size:
        pil_img = pil_img.resize(size, Image.Resampling.LANCZOS)

    return np.asarray(pil_img, dtype=np.uint8)


def encode_frqi(pixels: np.ndarray) -> FRQIState:
    """Encode 8-bit grayscale pixels into FRQI angles and qubit amplitudes.

    theta_i = (pi * pixel_i) / 255
    |pixel_i> = cos(theta_i / 2)|0> + sin(theta_i / 2)|1>
    """
    pixels_f = np.asarray(pixels, dtype=np.float64)
    theta = (np.pi * pixels_f) / 255.0
    half = theta * 0.5
    return FRQIState(
        theta=theta,
        cos_half=np.cos(half),
        sin_half=np.sin(half),
    )


def decode_frqi_to_uint8(state_or_theta: FRQIState | np.ndarray) -> np.ndarray:
    """Recover exact 8-bit pixel intensities from FRQI angle array."""
    theta = state_or_theta.theta if isinstance(state_or_theta, FRQIState) else state_or_theta
    recovered = np.rint((theta * 255.0) / np.pi)
    return np.clip(recovered, 0, 255).astype(np.uint8)


def apply_quantum_angle_transform(
    state: FRQIState,
    pauli_x_mask: np.ndarray,
    ry_phase_bytes: np.ndarray,
) -> FRQIState:
    """Apply lossless quantum-inspired Pauli-X and Ry rotation to FRQI qubits.

    - Where pauli_x_mask == 1: apply X gate (|0> <-> |1>, so theta -> pi - theta).
    - Apply modular Ry phase shift quantized to the 256-level color circle so
      decryption recovers the exact original angle without floating-point drift.
    """
    flat_theta = state.theta.ravel().copy()
    mask = pauli_x_mask.astype(bool).ravel()

    # Conditional Pauli-X gate: theta -> pi - theta
    flat_theta[mask] = np.pi - flat_theta[mask]

    # Exact discrete Ry rotation in 8-bit color phase space
    levels = np.rint((flat_theta * 255.0) / np.pi).astype(np.int32)
    rotated_levels = (levels + ry_phase_bytes.astype(np.int32).ravel()) % 256
    rotated_theta = ((np.pi * rotated_levels.astype(np.float64)) / 255.0).reshape(state.shape)
    half = rotated_theta * 0.5
    return FRQIState(
        theta=rotated_theta,
        cos_half=np.cos(half),
        sin_half=np.sin(half),
    )


def invert_quantum_angle_transform(
    state: FRQIState,
    pauli_x_mask: np.ndarray,
    ry_phase_bytes: np.ndarray,
) -> FRQIState:
    """Invert the quantum-inspired Ry rotation and conditional Pauli-X gate."""
    levels = np.rint((state.theta.ravel() * 255.0) / np.pi).astype(np.int32)
    unrotated_levels = (levels - ry_phase_bytes.astype(np.int32).ravel()) % 256
    theta = (np.pi * unrotated_levels.astype(np.float64)) / 255.0

    mask = pauli_x_mask.astype(bool).ravel()
    theta[mask] = np.pi - theta[mask]

    theta = theta.reshape(state.shape)
    half = theta * 0.5
    return FRQIState(
        theta=theta,
        cos_half=np.cos(half),
        sin_half=np.sin(half),
    )
