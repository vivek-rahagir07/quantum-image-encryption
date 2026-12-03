"""Unit tests for quantum-inspired FRQI image encryption and decryption."""

from __future__ import annotations

import math
import unittest

import numpy as np

from quantum_crypto import (
    ChaosKey,
    compute_cipher_metrics,
    compute_recovery_metrics,
    decrypt_image,
    encode_frqi,
    encrypt_image,
    get_sample_image,
    npcr_uaci,
)

class TestQuantumImageEncryption(unittest.TestCase):
    def setUp(self) -> None:
        self.img = get_sample_image("cameraman")
        self.key = ChaosKey(x0=0.5, r=3.99, seed=42, mode="logistic")

    def test_frqi_encoding_normalization(self) -> None:
        state = encode_frqi(self.img)
        self.assertEqual(state.shape, (128, 128))
        self.assertLess(state.max_norm_error(), 1e-15)
        self.assertAlmostEqual(float(np.min(state.theta)), 0.0, delta=0.1)
        self.assertLessEqual(float(np.max(state.theta)), math.pi + 1e-12)

    def test_lossless_correct_key_recovery(self) -> None:
        for mode in ("logistic", "quantum_logistic"):
            k = ChaosKey(x0=0.5, r=3.99, seed=42, mode=mode)
            enc = encrypt_image(self.img, k)
            dec = decrypt_image(enc.cipher, k)
            rec = compute_recovery_metrics(self.img, dec.decrypted)
            self.assertTrue(rec["exact_match"])
            self.assertEqual(rec["mse"], 0.0)
            self.assertTrue(math.isinf(rec["psnr"]))
            self.assertAlmostEqual(rec["ssim"], 1.0, places=6)

    def test_key_sensitivity_failures(self) -> None:
        for mode in ("logistic", "quantum_logistic"):
            base_key = ChaosKey(x0=0.5, r=3.99, seed=42, mode=mode)
            enc = encrypt_image(self.img, base_key)

            for label, bad_key in [
                (f"{mode}:x0+1e-10", base_key.with_delta(dx0="1e-10")),
                (f"{mode}:r+1e-10", base_key.with_delta(dr="1e-10")),
                (f"{mode}:seed43", base_key.with_delta(seed=43)),
            ]:
                with self.subTest(case=label):
                    dec = decrypt_image(enc.cipher, bad_key)
                    rec = compute_recovery_metrics(self.img, dec.decrypted)
                    self.assertFalse(rec["exact_match"])
                    self.assertGreater(rec["mse"], 5000.0)
                    self.assertLess(abs(rec["ssim"]), 0.1)

    def test_cipher_statistical_security_and_avalanche(self) -> None:
        enc1 = encrypt_image(self.img, self.key)
        cm = compute_cipher_metrics(enc1.cipher)
        self.assertGreater(cm["entropy"], 7.97)
        self.assertLess(cm["correlation"]["mean_abs"], 0.03)
        self.assertTrue(cm["uniformity"]["passes_alpha_0_05"])

        mod = self.img.copy()
        mod[64, 64] = np.uint8((int(mod[64, 64]) + 1) % 256)
        enc2 = encrypt_image(mod, self.key)
        diff = npcr_uaci(enc1.cipher, enc2.cipher)
        self.assertGreater(diff["npcr"], 99.0)
        self.assertGreater(diff["uaci"], 31.0)
        self.assertLess(diff["uaci"], 36.0)

if __name__ == "__main__":
    unittest.main()
