# Quantum-Inspired Image Encryption & Decryption (FRQI + Logistic Chaos)

**Live Interactive Web Lab:** https://vivek-rahagir07.github.io/quantum-image-encryption/

Classical simulation of **Flexible Representation of Quantum Images (FRQI)** combined with high-precision **Logistic & 3D Quantum Logistic Chaos**, inspired by Wang et al. (2022), *An Image Encryption Scheme Based on Logistic Quantum Chaos* (*Entropy* 24(2), 251).

## Project Structure

- `quantum_crypto/` — Core Python simulation package:
  - `chaos.py` — 50-digit `Decimal` 1D Logistic Map & 3D Quantum Logistic Map + Lyapunov exponent calculation.
  - `frqi.py` — Stage 1 (grayscale 128×128 8-bit prep) & Stage 2 (FRQI angle encoding `theta_i = pi * P_i / 255`, `|pixel_i> = cos(theta_i/2)|0> + sin(theta_i/2)|1>`, reversible Pauli-X & Ry phase operations).
  - `cipher.py` — Stage 3 (chaotic permutation + bidirectional CBC XOR/modular diffusion) & Stage 4 (exact inverse decryption).
  - `metrics.py` — Entropy, Histogram chi-square uniformity, Horizontal/Vertical/Diagonal correlation, NPCR, UACI, MSE, PSNR, SSIM, and pixel-by-pixel equality.
  - `samples.py` — Built-in 128×128 grayscale benchmarks (`cameraman`, `astronaut`, `coins`, `chelsea`, `mandala`).
- `run_experiments.py` — Runs all 6 experiments (`correct key`, `x0 + 1e-10`, `r + 1e-10`, `seed change`, `r` parameter sweep, `1-pixel` differential attack) and saves JSON + Matplotlib figures into `results/`.
- `tests/test_quantum_crypto.py` — Unit tests for FRQI normalization, lossless recovery, key sensitivity, and avalanche statistics.
- `web/` + `server.py` — Interactive animated light-theme web lab (`http://127.0.0.1:8765/` locally or live on GitHub Pages).

## Quick Start

### 1. Run Unit Tests & Python Experiments
```bash
python3 -m unittest discover -s tests -v
python3 run_experiments.py
```

### 2. Launch the Interactive Animated Website Locally
```bash
python3 server.py --open
```
Then open `http://127.0.0.1:8765/` in your browser (or visit the live GitHub Pages URL above).
