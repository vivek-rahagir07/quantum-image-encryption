"""Built-in 128x128 grayscale test images for experiments and demos."""

from __future__ import annotations

import numpy as np
from skimage import data

from .frqi import prepare_image


def _generate_quantum_mandala(size: int = 128) -> np.ndarray:
    """Generate a high-contrast synthetic interference & geometric benchmark image."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)
    cx = (x - size / 2.0) / (size / 2.0)
    cy = (y - size / 2.0) / (size / 2.0)
    r = np.sqrt(cx * cx + cy * cy)
    ang = np.arctan2(cy, cx)
    rings = 0.5 + 0.5 * np.cos(14.0 * r) * np.cos(6.0 * ang)
    checker = ((x // 16 + y // 16) % 2) * 0.25
    grad = 0.25 * (x / size)
    img = np.clip((0.65 * rings + checker + grad) * 255.0, 0, 255)
    return img.astype(np.uint8)


_SAMPLE_LOADERS = {
    "cameraman": lambda: prepare_image(data.camera()),
    "astronaut": lambda: prepare_image(data.astronaut()),
    "coins": lambda: prepare_image(data.coins()),
    "chelsea": lambda: prepare_image(data.chelsea()),
    "mandala": lambda: _generate_quantum_mandala(128),
}


def list_sample_images() -> list[str]:
    """Return available built-in sample image names."""
    return list(_SAMPLE_LOADERS.keys())


def get_sample_image(name: str = "cameraman") -> np.ndarray:
    """Return a 128x128 uint8 grayscale benchmark image by name."""
    key = name.lower().strip()
    if key not in _SAMPLE_LOADERS:
        raise ValueError(f"Unknown sample '{name}'. Available: {list_sample_images()}")
    return _SAMPLE_LOADERS[key]()
