"""Quantum-inspired image encryption simulation package.

Implements an FRQI-inspired image encryption and decryption pipeline using
high-precision logistic chaos and quantum logistic maps, inspired by
Wang et al. (2022), Entropy 24(2), 251.
"""

from .chaos import (
    ChaosKey,
    compute_lyapunov_logistic,
    generate_logistic_sequence,
    generate_quantum_logistic_sequence,
)
from .cipher import EncryptionResult, DecryptionResult, decrypt_image, encrypt_image
from .frqi import FRQIState, decode_frqi_to_uint8, encode_frqi, prepare_image
from .metrics import (
    adjacent_correlation,
    chi_square_uniformity,
    compute_cipher_metrics,
    compute_recovery_metrics,
    information_entropy,
    mse,
    npcr_uaci,
    psnr,
    ssim,
)
from .samples import get_sample_image, list_sample_images

__all__ = [
    "ChaosKey",
    "DecryptionResult",
    "EncryptionResult",
    "FRQIState",
    "adjacent_correlation",
    "chi_square_uniformity",
    "compute_cipher_metrics",
    "compute_lyapunov_logistic",
    "compute_recovery_metrics",
    "decode_frqi_to_uint8",
    "decrypt_image",
    "encode_frqi",
    "encrypt_image",
    "generate_logistic_sequence",
    "generate_quantum_logistic_sequence",
    "get_sample_image",
    "information_entropy",
    "list_sample_images",
    "mse",
    "npcr_uaci",
    "prepare_image",
    "psnr",
    "ssim",
]
