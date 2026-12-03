"""Stages 3 & 4: Quantum-chaotic encryption and lossless decryption pipeline."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from .chaos import ChaosKey, generate_keystreams
from .frqi import (
    FRQIState,
    apply_quantum_angle_transform,
    decode_frqi_to_uint8,
    encode_frqi,
    invert_quantum_angle_transform,
)


@dataclass
class EncryptionResult:
    """Artifacts and timing captured across all encryption stages."""

    plaintext: np.ndarray
    frqi_initial: FRQIState
    frqi_rotated: FRQIState
    permuted: np.ndarray
    cipher: np.ndarray
    permutation: np.ndarray
    key: ChaosKey
    elapsed_ms: float


@dataclass
class DecryptionResult:
    """Artifacts and timing captured across all decryption stages."""

    cipher: np.ndarray
    undiffused: np.ndarray
    unpermuted: np.ndarray
    frqi_recovered: FRQIState
    decrypted: np.ndarray
    key: ChaosKey
    elapsed_ms: float


def _seq_to_bytes(seq: np.ndarray) -> np.ndarray:
    """Extract 8-bit keystream bytes from chaotic floats in (0, 1)."""
    # Use mid-mantissa scaling to whiten bits while remaining sensitive to r
    return (np.floor(seq * 1e9).astype(np.int64) % 256).astype(np.int32)


def _derive_diffusion_keys(
    diff_seq: np.ndarray, n: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, int, int]:
    """Slice chaotic sequence into quantum gate keys and diffusion round keys."""
    pauli_mask = (np.floor(diff_seq[0:n] * 1e6).astype(np.int64) % 2).astype(np.uint8)
    ry_phase = _seq_to_bytes(diff_seq[n : 2 * n])
    k1 = _seq_to_bytes(diff_seq[2 * n : 3 * n])
    k2 = _seq_to_bytes(diff_seq[3 * n : 4 * n])
    # Derive second-pass round keys from shifted window so forward & backward passes differ
    k3 = (k1 ^ np.roll(k2, 7)).astype(np.int32)
    k4 = ((k2 + np.roll(k1, 13)) % 256).astype(np.int32)
    tail = _seq_to_bytes(diff_seq[4 * n : 4 * n + 4])
    iv1 = int(tail[0])
    iv2 = int(tail[1])
    return pauli_mask, ry_phase, k1, k2, k3, k4, iv1, iv2


def _forward_diffuse(arr: np.ndarray, k1: np.ndarray, k2: np.ndarray, iv: int) -> np.ndarray:
    n = arr.size
    out = np.empty(n, dtype=np.int32)
    prev = iv
    for i in range(n):
        val = ((int(arr[i]) + int(k1[i]) + prev) & 0xFF) ^ int(k2[i])
        out[i] = val
        prev = val
    return out


def _inverse_forward_diffuse(
    arr: np.ndarray, k1: np.ndarray, k2: np.ndarray, iv: int
) -> np.ndarray:
    n = arr.size
    out = np.empty(n, dtype=np.int32)
    prev = iv
    for i in range(n):
        cur = int(arr[i])
        out[i] = ((cur ^ int(k2[i])) - int(k1[i]) - prev) & 0xFF
        prev = cur
    return out


def _backward_diffuse(arr: np.ndarray, k3: np.ndarray, k4: np.ndarray, iv: int) -> np.ndarray:
    n = arr.size
    out = np.empty(n, dtype=np.int32)
    nxt = iv
    for i in range(n - 1, -1, -1):
        val = ((int(arr[i]) + int(k3[i]) + nxt) & 0xFF) ^ int(k4[i])
        out[i] = val
        nxt = val
    return out


def _inverse_backward_diffuse(
    arr: np.ndarray, k3: np.ndarray, k4: np.ndarray, iv: int
) -> np.ndarray:
    n = arr.size
    out = np.empty(n, dtype=np.int32)
    nxt = iv
    for i in range(n - 1, -1, -1):
        cur = int(arr[i])
        out[i] = ((cur ^ int(k4[i])) - int(k3[i]) - nxt) & 0xFF
        nxt = cur
    return out


def encrypt_image(image: np.ndarray, key: ChaosKey | None = None) -> EncryptionResult:
    """Encrypt a 128x128 uint8 grayscale image through all 4 FRQI-chaos stages."""
    if key is None:
        key = ChaosKey()
    plaintext = np.asarray(image, dtype=np.uint8)
    h, w = plaintext.shape
    n = h * w

    t0 = time.perf_counter()

    # Stage 2: FRQI-like angle encoding
    frqi_initial = encode_frqi(plaintext)

    # Stage 3a: Generate chaotic trajectories
    perm_seq, diff_seq = generate_keystreams(n, key)
    pauli_mask, ry_phase, k1, k2, k3, k4, iv1, iv2 = _derive_diffusion_keys(diff_seq, n)

    # Stage 3b: Quantum-inspired Pauli-X & Ry angle rotation
    frqi_rotated = apply_quantum_angle_transform(frqi_initial, pauli_mask, ry_phase)
    rotated_bytes = decode_frqi_to_uint8(frqi_rotated).ravel()

    # Stage 3c: Chaotic pixel/qubit permutation
    perm = np.argsort(perm_seq, kind="mergesort")
    permuted_flat = rotated_bytes[perm]

    # Stage 3d: Bidirectional XOR/modular diffusion (full 1-pixel avalanche)
    pass1 = _forward_diffuse(permuted_flat, k1, k2, iv1)
    cipher_flat = _backward_diffuse(pass1, k3, k4, iv2).astype(np.uint8)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return EncryptionResult(
        plaintext=plaintext,
        frqi_initial=frqi_initial,
        frqi_rotated=frqi_rotated,
        permuted=permuted_flat.reshape(h, w).astype(np.uint8),
        cipher=cipher_flat.reshape(h, w),
        permutation=perm,
        key=key,
        elapsed_ms=elapsed_ms,
    )


def decrypt_image(cipher: np.ndarray, key: ChaosKey | None = None) -> DecryptionResult:
    """Decrypt a 128x128 cipher image by reversing every FRQI & chaos step."""
    if key is None:
        key = ChaosKey()
    cipher_u8 = np.asarray(cipher, dtype=np.uint8)
    h, w = cipher_u8.shape
    n = h * w

    t0 = time.perf_counter()

    # Regenerate identical chaotic trajectories from key
    perm_seq, diff_seq = generate_keystreams(n, key)
    pauli_mask, ry_phase, k1, k2, k3, k4, iv1, iv2 = _derive_diffusion_keys(diff_seq, n)

    # Stage 4a: Reverse backward & forward diffusion
    pass1 = _inverse_backward_diffuse(cipher_u8.ravel(), k3, k4, iv2)
    undiffused_flat = _inverse_forward_diffuse(pass1, k1, k2, iv1).astype(np.uint8)

    # Stage 4b: Inverse chaotic permutation
    perm = np.argsort(perm_seq, kind="mergesort")
    inv_perm = np.empty(n, dtype=np.int64)
    inv_perm[perm] = np.arange(n, dtype=np.int64)
    unpermuted_flat = undiffused_flat[inv_perm]

    # Stage 4c: Reconstruct rotated FRQI angles & invert Pauli-X / Ry gates
    rotated_state = encode_frqi(unpermuted_flat.reshape(h, w))
    frqi_recovered = invert_quantum_angle_transform(rotated_state, pauli_mask, ry_phase)
    decrypted = decode_frqi_to_uint8(frqi_recovered)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return DecryptionResult(
        cipher=cipher_u8,
        undiffused=undiffused_flat.reshape(h, w),
        unpermuted=unpermuted_flat.reshape(h, w),
        frqi_recovered=frqi_recovered,
        decrypted=decrypted,
        key=key,
        elapsed_ms=elapsed_ms,
    )
