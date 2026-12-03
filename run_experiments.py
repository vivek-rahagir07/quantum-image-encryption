"""Comprehensive experimental suite for Quantum-Inspired Image Encryption.

Runs all experiments specified in the project scope:
  1. Correct key recovery (MSE, PSNR, SSIM, pixel-by-pixel equality)
  2. Wrong initial value (x0 + 1e-10)
  3. Wrong chaos parameter (r + 1e-10)
  4. Different permutation seed
  5. Parameter sweep across logistic r values
  6. One-pixel change differential attack (NPCR, UACI)

Generates publication-ready figures in results/figures/ and JSON summary in
results/experiments.json.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from quantum_crypto import (
    ChaosKey,
    compute_cipher_metrics,
    compute_lyapunov_logistic,
    compute_recovery_metrics,
    decrypt_image,
    encrypt_image,
    get_sample_image,
    npcr_uaci,
)


RESULTS_DIR = Path(__file__).parent / "results"
FIGURES_DIR = RESULTS_DIR / "figures"


def _json_safe(obj):
    if isinstance(obj, float):
        if math.isinf(obj):
            return "inf"
        if math.isnan(obj):
            return "nan"
        return obj
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


def run_all_experiments(sample_name: str = "cameraman") -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    img = get_sample_image(sample_name)
    base_key = ChaosKey(x0=0.5, r=3.99, seed=42, mode="logistic")

    # Encrypt baseline
    enc = encrypt_image(img, base_key)
    plain_metrics = compute_cipher_metrics(img)
    cipher_metrics = compute_cipher_metrics(enc.cipher, elapsed_ms=enc.elapsed_ms)

    # Experiment 1: Correct key
    dec_ok = decrypt_image(enc.cipher, base_key)
    rec_ok = compute_recovery_metrics(img, dec_ok.decrypted, elapsed_ms=dec_ok.elapsed_ms)

    # Experiment 2: Wrong x0 (+1e-10)
    key_bad_x0 = base_key.with_delta(dx0="1e-10")
    dec_bad_x0 = decrypt_image(enc.cipher, key_bad_x0)
    rec_bad_x0 = compute_recovery_metrics(img, dec_bad_x0.decrypted, elapsed_ms=dec_bad_x0.elapsed_ms)

    # Experiment 3: Wrong r (+1e-10)
    key_bad_r = base_key.with_delta(dr="1e-10")
    dec_bad_r = decrypt_image(enc.cipher, key_bad_r)
    rec_bad_r = compute_recovery_metrics(img, dec_bad_r.decrypted, elapsed_ms=dec_bad_r.elapsed_ms)

    # Experiment 4: Different permutation seed
    key_bad_seed = base_key.with_delta(seed=43)
    dec_bad_seed = decrypt_image(enc.cipher, key_bad_seed)
    rec_bad_seed = compute_recovery_metrics(img, dec_bad_seed.decrypted, elapsed_ms=dec_bad_seed.elapsed_ms)

    # Experiment 5: Parameter sweep across r values
    r_values = [2.80, 3.20, 3.50, 3.60, 3.70, 3.80, 3.90, 3.95, 3.99, 3.999]
    sweep_results = []
    sweep_ciphers = {}
    for rv in r_values:
        k_r = ChaosKey(x0=0.5, r=rv, seed=42, mode="logistic")
        enc_r = encrypt_image(img, k_r)
        cm = compute_cipher_metrics(enc_r.cipher, elapsed_ms=enc_r.elapsed_ms)
        pm_perm = compute_cipher_metrics(enc_r.permuted)
        # Measure chaotic keystream diversity (quantized 8-bit sequence entropy)
        from quantum_crypto.chaos import generate_logistic_sequence
        from quantum_crypto.metrics import information_entropy
        ks_bytes = (np.floor(generate_logistic_sequence(4096, 0.5, rv, 250) * 1e9).astype(np.int64) % 256).astype(np.uint8)
        ks_entropy = information_entropy(ks_bytes)
        lyap = compute_lyapunov_logistic(rv)
        sweep_results.append({
            "r": rv,
            "lyapunov": lyap,
            "keystream_entropy": ks_entropy,
            "permuted_corr": pm_perm["correlation"]["mean_abs"],
            "entropy": cm["entropy"],
            "chi_square": cm["uniformity"]["chi_square"],
            "passes_chi2": cm["uniformity"]["passes_alpha_0_05"],
            "corr_h": cm["correlation"]["horizontal"],
            "corr_v": cm["correlation"]["vertical"],
            "corr_d": cm["correlation"]["diagonal"],
            "corr_mean_abs": cm["correlation"]["mean_abs"],
            "time_ms": cm["time_ms"],
        })
        sweep_ciphers[rv] = enc_r.cipher

    # Experiment 6: One-pixel change differential attack
    img_mod = img.copy()
    img_mod[64, 64] = np.uint8((int(img_mod[64, 64]) + 1) % 256)
    enc_mod = encrypt_image(img_mod, base_key)
    diff_metrics = npcr_uaci(enc.cipher, enc_mod.cipher)

    # Also test Quantum Logistic Map mode (Wang et al. 2022)
    q_key = ChaosKey(x0=0.5, r=3.99, seed=42, mode="quantum_logistic", beta=4.5)
    q_enc = encrypt_image(img, q_key)
    q_dec = decrypt_image(q_enc.cipher, q_key)
    q_cipher_metrics = compute_cipher_metrics(q_enc.cipher, elapsed_ms=q_enc.elapsed_ms)
    q_rec_metrics = compute_recovery_metrics(img, q_dec.decrypted, elapsed_ms=q_dec.elapsed_ms)

    summary = {
        "sample_image": sample_name,
        "image_shape": list(img.shape),
        "frqi_max_norm_error": enc.frqi_initial.max_norm_error(),
        "plaintext_metrics": plain_metrics,
        "cipher_metrics": cipher_metrics,
        "experiments": {
            "correct_key": rec_ok,
            "wrong_x0_plus_1e_10": rec_bad_x0,
            "wrong_r_plus_1e_10": rec_bad_r,
            "different_seed_43": rec_bad_seed,
            "one_pixel_change": diff_metrics,
            "parameter_sweep": sweep_results,
        },
        "quantum_logistic_mode": {
            "cipher_metrics": q_cipher_metrics,
            "recovery_metrics": q_rec_metrics,
        },
    }

    (RESULTS_DIR / "experiments.json").write_text(json.dumps(_json_safe(summary), indent=2))

    # Generate publication figures
    _plot_pipeline_and_histograms(img, enc, dec_ok)
    _plot_key_sensitivity(img, dec_ok, dec_bad_x0, dec_bad_r, dec_bad_seed, rec_ok, rec_bad_x0, rec_bad_r, rec_bad_seed)
    _plot_correlations(img, enc.cipher)
    _plot_parameter_sweep(sweep_results)
    _plot_differential_attack(enc.cipher, enc_mod.cipher, diff_metrics)

    return summary


def _plot_pipeline_and_histograms(img, enc, dec_ok):
    fig, axes = plt.subplots(2, 4, figsize=(15, 7.5))
    stages = [
        (img, "1. Plaintext (128x128)"),
        (enc.frqi_initial.theta, "2. FRQI Angles θ ∈ [0, π]"),
        (enc.permuted, "3. Chaotic Permuted + Rotated"),
        (enc.cipher, "4. Diffused Cipher Image"),
    ]
    for col, (arr, title) in enumerate(stages):
        cmap = "twilight" if col == 1 else "gray"
        axes[0, col].imshow(arr, cmap=cmap)
        axes[0, col].set_title(title, fontsize=11, fontweight="bold")
        axes[0, col].axis("off")

    axes[1, 0].hist(img.ravel(), bins=256, range=(0, 255), color="#38bdf8", alpha=0.85)
    axes[1, 0].set_title("Plaintext Histogram")
    axes[1, 1].hist(enc.frqi_rotated.theta.ravel(), bins=64, color="#a855f7", alpha=0.85)
    axes[1, 1].set_title("Rotated FRQI Angle Dist.")
    axes[1, 2].hist(enc.cipher.ravel(), bins=256, range=(0, 255), color="#10b981", alpha=0.85)
    axes[1, 2].axhline(img.size / 256.0, color="#ef4444", linestyle="--", linewidth=1.2, label="Ideal Uniform")
    axes[1, 2].legend(fontsize=8)
    axes[1, 2].set_title("Cipher Histogram (Uniform)")
    axes[1, 3].imshow(dec_ok.decrypted, cmap="gray")
    axes[1, 3].set_title("5. Decrypted (MSE=0, SSIM=1)", fontsize=11, fontweight="bold")
    axes[1, 3].axis("off")

    fig.suptitle("FRQI Quantum-Chaotic Encryption & Decryption Pipeline", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "pipeline_overview.png", dpi=180)
    plt.close(fig)


def _plot_key_sensitivity(img, d_ok, d_x0, d_r, d_seed, r_ok, r_x0, r_r, r_seed):
    fig, axes = plt.subplots(1, 4, figsize=(15, 4))
    cases = [
        (d_ok.decrypted, f"Correct Key\nMSE={r_ok['mse']:.1f}, SSIM={r_ok['ssim']:.4f}"),
        (d_x0.decrypted, f"x0 + 1e-10\nMSE={r_x0['mse']:.1f}, SSIM={r_x0['ssim']:.4f}"),
        (d_r.decrypted, f"r + 1e-10\nMSE={r_r['mse']:.1f}, SSIM={r_r['ssim']:.4f}"),
        (d_seed.decrypted, f"Seed = 43\nMSE={r_seed['mse']:.1f}, SSIM={r_seed['ssim']:.4f}"),
    ]
    for ax, (arr, title) in zip(axes, cases):
        ax.imshow(arr, cmap="gray")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.axis("off")
    fig.suptitle("Key Sensitivity Experiments (10⁻¹⁰ Perturbation & Seed Change)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "key_sensitivity.png", dpi=180)
    plt.close(fig)


def _plot_correlations(img, cipher):
    rng = np.random.default_rng(0)
    idx = rng.choice(img[:-1, :-1].size, size=2500, replace=False)

    fig, axes = plt.subplots(2, 3, figsize=(13, 8))
    pairs = [
        ("Horizontal", img[:, :-1].ravel(), img[:, 1:].ravel(), cipher[:, :-1].ravel(), cipher[:, 1:].ravel()),
        ("Vertical", img[:-1, :].ravel(), img[1:, :].ravel(), cipher[:-1, :].ravel(), cipher[1:, :].ravel()),
        ("Diagonal", img[:-1, :-1].ravel(), img[1:, 1:].ravel(), cipher[:-1, :-1].ravel(), cipher[1:, 1:].ravel()),
    ]
    for col, (name, px, py, cx, cy) in enumerate(pairs):
        axes[0, col].scatter(px[idx], py[idx], s=3, alpha=0.45, color="#0284c7")
        axes[0, col].set_title(f"Plaintext {name}")
        axes[0, col].set_xlim(0, 255)
        axes[0, col].set_ylim(0, 255)

        axes[1, col].scatter(cx[idx], cy[idx], s=3, alpha=0.45, color="#10b981")
        axes[1, col].set_title(f"Cipher {name}")
        axes[1, col].set_xlim(0, 255)
        axes[1, col].set_ylim(0, 255)

    fig.suptitle("Adjacent Pixel Correlation: Plaintext vs Encrypted", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "pixel_correlation.png", dpi=180)
    plt.close(fig)


def _plot_parameter_sweep(sweep):
    rs = [row["r"] for row in sweep]
    ks_ents = [row["keystream_entropy"] for row in sweep]
    perm_corrs = [row["permuted_corr"] for row in sweep]
    lyaps = [row["lyapunov"] for row in sweep]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    axes[0].plot(rs, ks_ents, marker="o", color="#6366f1", linewidth=2, label="Keystream Entropy")
    axes[0].axhline(8.0, color="#ef4444", linestyle="--", label="Ideal (8.0)")
    axes[0].set_title("Chaotic Keystream Entropy vs r")
    axes[0].set_xlabel("r")
    axes[0].set_ylabel("Entropy (bits)")
    axes[0].legend()

    axes[1].plot(rs, perm_corrs, marker="s", color="#0ea5e9", linewidth=2, label="Permuted |Corr|")
    axes[1].axhline(0.0, color="#10b981", linestyle="--", label="Ideal (0.0)")
    axes[1].set_title("Scrambling Residual |Correlation| vs r")
    axes[1].set_xlabel("r")
    axes[1].set_ylabel("Mean |r_xy|")
    axes[1].legend()

    axes[2].plot(rs, lyaps, marker="^", color="#f59e0b", linewidth=2, label="Lyapunov λ")
    axes[2].axhline(0.0, color="#ef4444", linestyle="--", label="Chaos boundary λ=0")
    axes[2].set_title("Lyapunov Exponent λ vs r")
    axes[2].set_xlabel("r")
    axes[2].set_ylabel("λ")
    axes[2].legend()

    fig.suptitle("Logistic Parameter r Sweep: Chaos Onset & Scrambling Quality", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "parameter_sweep.png", dpi=180)
    plt.close(fig)


def _plot_differential_attack(c1, c2, diff_metrics):
    diff = np.abs(c1.astype(np.int32) - c2.astype(np.int32))
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    axes[0].imshow(c1, cmap="gray")
    axes[0].set_title("Cipher C1 (Original)")
    axes[0].axis("off")

    axes[1].imshow(c2, cmap="gray")
    axes[1].set_title("Cipher C2 (+1 at pixel [64,64])")
    axes[1].axis("off")

    axes[2].imshow(diff, cmap="inferno")
    axes[2].set_title(f"|C1 - C2| Differential Map\nNPCR={diff_metrics['npcr']:.2f}%, UACI={diff_metrics['uaci']:.2f}%")
    axes[2].axis("off")

    fig.suptitle("One-Pixel Change Differential Attack (Avalanche Test)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "differential_attack.png", dpi=180)
    plt.close(fig)


def print_report(summary: dict) -> None:
    print("=" * 72)
    print("QUANTUM-INSPIRED FRQI IMAGE ENCRYPTION & DECRYPTION REPORT")
    print("=" * 72)
    print(f"Sample: {summary['sample_image']} {tuple(summary['image_shape'])}")
    print(f"FRQI Max Normalization Error |cos^2 + sin^2 - 1|: {summary['frqi_max_norm_error']:.2e}")
    cm = summary["cipher_metrics"]
    pm = summary["plaintext_metrics"]
    print("\n--- Cipher Image Security Metrics ---")
    print(f"Entropy        : Plain={pm['entropy']:.4f}  ->  Cipher={cm['entropy']:.5f} (ideal 8.0)")
    print(
        f"Chi-Square     : Plain={pm['uniformity']['chi_square']:.1f}  ->  "
        f"Cipher={cm['uniformity']['chi_square']:.2f} (uniform pass < 293.25: {cm['uniformity']['passes_alpha_0_05']})"
    )
    print(
        f"Correlation H/V/D: Plain=({pm['correlation']['horizontal']:.4f}, {pm['correlation']['vertical']:.4f}, {pm['correlation']['diagonal']:.4f})  ->  "
        f"Cipher=({cm['correlation']['horizontal']:.4f}, {cm['correlation']['vertical']:.4f}, {cm['correlation']['diagonal']:.4f})"
    )
    print(f"Encrypt Time   : {cm['time_ms']:.2f} ms")

    ex = summary["experiments"]
    print("\n--- Decryption & Key Sensitivity Experiments ---")
    for name in ["correct_key", "wrong_x0_plus_1e_10", "wrong_r_plus_1e_10", "different_seed_43"]:
        r = ex[name]
        print(
            f"{name:22s} | MSE={r['mse']:10.2f} | PSNR={str(r['psnr']):>8s} | "
            f"SSIM={r['ssim']:.4f} | Exact={r['exact_match']} ({r['matching_pixels_pct']:.2f}%)"
        )

    diff = ex["one_pixel_change"]
    print("\n--- One-Pixel Change Differential Attack ---")
    print(f"NPCR = {diff['npcr']:.4f}% (ideal ~99.61%), UACI = {diff['uaci']:.4f}% (ideal ~33.46%)")

    print("\n--- Parameter Sweep (r) ---")
    for row in ex["parameter_sweep"]:
        print(
            f"r={row['r']:<6.3f} | λ={row['lyapunov']:+.4f} | KeyEnt={row['keystream_entropy']:.3f} | "
            f"Perm|Corr|={row['permuted_corr']:.4f} | CipherEnt={row['entropy']:.4f} | Chi2={row['chi_square']:.1f}"
        )

    qm = summary["quantum_logistic_mode"]
    print("\n--- 3D Quantum Logistic Map Mode (Wang et al. 2022) ---")
    print(
        f"Entropy={qm['cipher_metrics']['entropy']:.5f} | "
        f"Chi2={qm['cipher_metrics']['uniformity']['chi_square']:.2f} | "
        f"Exact Recovery={qm['recovery_metrics']['exact_match']} (MSE={qm['recovery_metrics']['mse']})"
    )
    print("=" * 72)


if __name__ == "__main__":
    res = run_all_experiments("cameraman")
    print_report(res)
