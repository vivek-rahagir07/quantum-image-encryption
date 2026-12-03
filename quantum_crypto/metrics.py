"""Cryptographic and image-recovery evaluation metrics."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from skimage.metrics import structural_similarity as skimage_ssim


def information_entropy(image: np.ndarray) -> float:
    """Compute 8-bit Shannon information entropy H(X) in bits/pixel (ideal = 8.0)."""
    hist = np.bincount(image.ravel(), minlength=256).astype(np.float64)
    probs = hist / hist.sum()
    probs = probs[probs > 0]
    return float(-np.sum(probs * np.log2(probs)))


def chi_square_uniformity(image: np.ndarray) -> dict[str, float]:
    """Compute histogram chi-square uniformity statistic against uniform distribution."""
    hist = np.bincount(image.ravel(), minlength=256).astype(np.float64)
    expected = image.size / 256.0
    chi2 = float(np.sum(((hist - expected) ** 2) / expected))
    hist_std = float(np.std(hist))
    return {
        "chi_square": chi2,
        "expected_bin_count": expected,
        "histogram_std": hist_std,
        # Critical value for df=255 at alpha=0.05 is ~293.25
        "passes_alpha_0_05": bool(chi2 < 293.2478),
    }


def _pair_correlation(x: np.ndarray, y: np.ndarray) -> float:
    xf = x.astype(np.float64)
    yf = y.astype(np.float64)
    dx = xf - xf.mean()
    dy = yf - yf.mean()
    denom = np.sqrt(np.sum(dx * dx) * np.sum(dy * dy))
    if denom == 0.0:
        return 0.0
    return float(np.sum(dx * dy) / denom)


def adjacent_correlation(image: np.ndarray) -> dict[str, float]:
    """Compute adjacent-pixel Pearson correlation in Horizontal, Vertical, Diagonal directions."""
    img = np.asarray(image)
    h = _pair_correlation(img[:, :-1].ravel(), img[:, 1:].ravel())
    v = _pair_correlation(img[:-1, :].ravel(), img[1:, :].ravel())
    d = _pair_correlation(img[:-1, :-1].ravel(), img[1:, 1:].ravel())
    return {
        "horizontal": h,
        "vertical": v,
        "diagonal": d,
        "mean_abs": float((abs(h) + abs(v) + abs(d)) / 3.0),
    }


def npcr_uaci(cipher1: np.ndarray, cipher2: np.ndarray) -> dict[str, float]:
    """Compute NPCR (%) and UACI (%) between two cipher images."""
    c1 = cipher1.astype(np.int32)
    c2 = cipher2.astype(np.int32)
    diff = np.abs(c1 - c2)
    npcr = float(np.mean(c1 != c2) * 100.0)
    uaci = float(np.mean(diff / 255.0) * 100.0)
    return {"npcr": npcr, "uaci": uaci}


def mse(original: np.ndarray, recovered: np.ndarray) -> float:
    """Mean Squared Error between two 8-bit images."""
    diff = original.astype(np.float64) - recovered.astype(np.float64)
    return float(np.mean(diff * diff))


def psnr(original: np.ndarray, recovered: np.ndarray) -> float:
    """Peak Signal-to-Noise Ratio in dB (returns math.inf when MSE == 0)."""
    err = mse(original, recovered)
    if err == 0.0:
        return math.inf
    return float(10.0 * np.log10((255.0 ** 2) / err))


def ssim(original: np.ndarray, recovered: np.ndarray) -> float:
    """Structural Similarity Index (SSIM) for 8-bit grayscale images."""
    return float(skimage_ssim(original, recovered, data_range=255))


def compute_cipher_metrics(cipher: np.ndarray, elapsed_ms: float | None = None) -> dict[str, Any]:
    """Bundle all cipher-image quality metrics."""
    out: dict[str, Any] = {
        "entropy": information_entropy(cipher),
        "uniformity": chi_square_uniformity(cipher),
        "correlation": adjacent_correlation(cipher),
    }
    if elapsed_ms is not None:
        out["time_ms"] = elapsed_ms
    return out


def compute_recovery_metrics(
    original: np.ndarray,
    recovered: np.ndarray,
    elapsed_ms: float | None = None,
) -> dict[str, Any]:
    """Bundle all decrypted-image fidelity metrics."""
    err = mse(original, recovered)
    exact = bool(np.array_equal(original, recovered))
    matching_pct = float(np.mean(original == recovered) * 100.0)
    out: dict[str, Any] = {
        "mse": err,
        "psnr": psnr(original, recovered),
        "ssim": ssim(original, recovered),
        "exact_match": exact,
        "matching_pixels_pct": matching_pct,
    }
    if elapsed_ms is not None:
        out["time_ms"] = elapsed_ms
    return out
