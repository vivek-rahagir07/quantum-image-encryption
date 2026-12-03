/* ==========================================================================
   Quantum-Inspired FRQI Image Encryption Engine (Client-Side Simulation)
   Mirrors the Python 50-digit Decimal engine using 32-digit BigInt fixed-point
   arithmetic so 1e-10 perturbations at x0 = 0.5 never collapse in float64.
   ========================================================================== */

(function (global) {
  "use strict";

  const SCALE_DIGITS = 32;
  const SCALE = 10n ** BigInt(SCALE_DIGITS);
  const SCALE2 = SCALE * SCALE;
  const IMG_W = 128;
  const IMG_H = 128;
  const N_PIXELS = IMG_W * IMG_H;

  function parseDecimalScaled(val) {
    let s = String(val).trim().toLowerCase();
    if (!s) return 0n;
    let neg = false;
    if (s.startsWith("-")) {
      neg = true;
      s = s.slice(1);
    } else if (s.startsWith("+")) {
      s = s.slice(1);
    }
    let exp = 0;
    const eIdx = s.indexOf("e");
    if (eIdx !== -1) {
      exp = parseInt(s.slice(eIdx + 1), 10);
      s = s.slice(0, eIdx);
    }
    const dotIdx = s.indexOf(".");
    let intPart = dotIdx === -1 ? s : s.slice(0, dotIdx);
    let fracPart = dotIdx === -1 ? "" : s.slice(dotIdx + 1);
    let digits = (intPart + fracPart).replace(/^0+/, "") || "0";
    let shift = SCALE_DIGITS + exp - fracPart.length;
    if (shift >= 0) {
      digits = digits + "0".repeat(shift);
    } else {
      const cut = digits.length + shift;
      digits = cut > 0 ? digits.slice(0, cut) : "0";
    }
    const bi = BigInt(digits);
    return neg ? -bi : bi;
  }

  function addDecimalStrings(a, b) {
    const sum = parseDecimalScaled(a) + parseDecimalScaled(b);
    const neg = sum < 0n;
    const abs = neg ? -sum : sum;
    const str = abs.toString().padStart(SCALE_DIGITS + 1, "0");
    const intPart = str.slice(0, str.length - SCALE_DIGITS);
    const fracPart = str.slice(str.length - SCALE_DIGITS).replace(/0+$/, "");
    return (neg ? "-" : "") + intPart + (fracPart ? "." + fracPart : "");
  }

  function seedToOffsetScaled(seed) {
    // Deterministic 64-bit mixing -> fraction in [0.03125, 0.40125]
    let h = 0xcbf29ce484222325n;
    const str = "frqi-perm-seed:" + String(seed);
    for (let i = 0; i < str.length; i++) {
      h ^= BigInt(str.charCodeAt(i));
      h = (h * 0x100000001b3n) & 0xffffffffffffffffn;
    }
    h ^= h >> 30n;
    h = (h * 0xbf58476d1ce4e5b9n) & 0xffffffffffffffffn;
    h ^= h >> 27n;
    const fracScaled = (h * SCALE) / 0x10000000000000000n;
    return (fracScaled * 37n) / 100n + (SCALE * 3125n) / 100000n;
  }

  function generateLogisticSequence(length, x0Str, rStr, burnIn = 220) {
    let x = parseDecimalScaled(x0Str);
    const r = parseDecimalScaled(rStr);
    for (let i = 0; i < burnIn; i++) {
      x = (r * x * (SCALE - x)) / SCALE2;
    }
    const out = new Float64Array(length);
    const inv1e12 = 1e-12;
    const divFactor = 10n ** BigInt(SCALE_DIGITS - 12);
    for (let i = 0; i < length; i++) {
      x = (r * x * (SCALE - x)) / SCALE2;
      out[i] = Number(x / divFactor) * inv1e12;
    }
    return out;
  }

  function generateQuantumLogisticSequence(length, x0Str, rStr, beta = 4.5, burnIn = 220) {
    let x = parseDecimalScaled(x0Str);
    const r = parseDecimalScaled(rStr);
    const eNegB = parseDecimalScaled(Math.exp(-beta).toFixed(16));
    const eNeg2B = parseDecimalScaled(Math.exp(-2 * beta).toFixed(16));
    let y = parseDecimalScaled("0.00125");
    let z = parseDecimalScaled("0.00075");
    const two = 2n * SCALE;
    const minB = 10n ** BigInt(SCALE_DIGITS - 12);
    const maxB = SCALE - minB;

    function step() {
      const x2 = (x * x) / SCALE;
      let nx = (r * (x - x2)) / SCALE - (r * z) / SCALE;
      const twoX = 2n * x;
      const factor = two - twoX;
      const ny = -(y * eNeg2B) / SCALE + (eNegB * r * ((factor * y) / SCALE - (twoX * z) / SCALE)) / SCALE2;
      const nz = -(z * eNeg2B) / SCALE + (eNegB * r * ((factor * z) / SCALE - (twoX * y) / SCALE - x)) / SCALE2;
      if (nx < minB) nx = minB;
      if (nx > maxB) nx = maxB;
      x = nx;
      y = ny;
      z = nz;
    }

    for (let i = 0; i < burnIn; i++) step();
    const out = new Float64Array(length);
    const divFactor = 10n ** BigInt(SCALE_DIGITS - 12);
    for (let i = 0; i < length; i++) {
      step();
      out[i] = Number(x / divFactor) * 1e-12;
    }
    return out;
  }

  function generateKeystreams(nPixels, key) {
    const x0Scaled = parseDecimalScaled(key.x0);
    let permX0 = (x0Scaled + seedToOffsetScaled(key.seed)) % SCALE;
    const lo = SCALE / 100n;
    const hi = (SCALE * 99n) / 100n;
    const half = SCALE / 2n;
    const eps = SCALE / 10000n;
    if (permX0 <= lo || permX0 >= hi || (permX0 > half - eps && permX0 < half + eps)) {
      permX0 = ((permX0 + parseDecimalScaled("0.13719")) % parseDecimalScaled("0.95")) + parseDecimalScaled("0.02");
    }
    const permStr = "0." + permX0.toString().padStart(SCALE_DIGITS, "0");
    const burnIn = key.burnIn ?? 220;
    const gen =
      key.mode === "quantum_logistic"
        ? (len, x0) => generateQuantumLogisticSequence(len, x0, key.r, key.beta ?? 4.5, burnIn)
        : (len, x0) => generateLogisticSequence(len, x0, key.r, burnIn);

    const permSeq = gen(nPixels, permStr);
    const diffSeq = gen(4 * nPixels + 16, key.x0);
    return { permSeq, diffSeq };
  }

  function encodeFRQI(pixels) {
    const n = pixels.length;
    const theta = new Float64Array(n);
    const cosHalf = new Float64Array(n);
    const sinHalf = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const t = (Math.PI * pixels[i]) / 255.0;
      theta[i] = t;
      cosHalf[i] = Math.cos(t * 0.5);
      sinHalf[i] = Math.sin(t * 0.5);
    }
    return { theta, cosHalf, sinHalf };
  }

  function decodeFRQIToUint8(theta) {
    const out = new Uint8Array(theta.length);
    for (let i = 0; i < theta.length; i++) {
      let v = Math.round((theta[i] * 255.0) / Math.PI);
      if (v < 0) v = 0;
      if (v > 255) v = 255;
      out[i] = v;
    }
    return out;
  }

  function deriveKeys(diffSeq, n) {
    const pauliMask = new Uint8Array(n);
    const ryPhase = new Uint8Array(n);
    const k1 = new Uint8Array(n);
    const k2 = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      pauliMask[i] = Math.floor(diffSeq[i] * 1e6) & 1;
      ryPhase[i] = Math.floor(diffSeq[n + i] * 1e9) & 255;
      k1[i] = Math.floor(diffSeq[2 * n + i] * 1e9) & 255;
      k2[i] = Math.floor(diffSeq[3 * n + i] * 1e9) & 255;
    }
    const k3 = new Uint8Array(n);
    const k4 = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      const k2Roll = k2[(i - 7 + n) % n];
      const k1Roll = k1[(i - 13 + n) % n];
      k3[i] = (k1[i] ^ k2Roll) & 255;
      k4[i] = (k2[i] + k1Roll) & 255;
    }
    const iv1 = Math.floor(diffSeq[4 * n] * 1e9) & 255;
    const iv2 = Math.floor(diffSeq[4 * n + 1] * 1e9) & 255;
    return { pauliMask, ryPhase, k1, k2, k3, k4, iv1, iv2 };
  }

  function argsortFloat64(arr) {
    const idx = new Int32Array(arr.length);
    for (let i = 0; i < arr.length; i++) idx[i] = i;
    idx.sort((a, b) => arr[a] - arr[b]);
    return idx;
  }

  function encryptImage(pixels, key) {
    const t0 = performance.now();
    const n = pixels.length;
    const frqiInitial = encodeFRQI(pixels);
    const { permSeq, diffSeq } = generateKeystreams(n, key);
    const { pauliMask, ryPhase, k1, k2, k3, k4, iv1, iv2 } = deriveKeys(diffSeq, n);

    // Quantum-inspired Pauli-X + Ry rotation on FRQI angles
    const rotatedTheta = new Float64Array(n);
    const rotatedBytes = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      let t = frqiInitial.theta[i];
      if (pauliMask[i]) t = Math.PI - t;
      const lvl = Math.round((t * 255.0) / Math.PI);
      const rotLvl = (lvl + ryPhase[i]) & 255;
      rotatedBytes[i] = rotLvl;
      rotatedTheta[i] = (Math.PI * rotLvl) / 255.0;
    }

    // Chaotic permutation
    const perm = argsortFloat64(permSeq);
    const permuted = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      permuted[i] = rotatedBytes[perm[i]];
    }

    // Forward + Backward bidirectional chaotic diffusion
    const pass1 = new Uint8Array(n);
    let prev = iv1;
    for (let i = 0; i < n; i++) {
      const val = ((permuted[i] + k1[i] + prev) & 255) ^ k2[i];
      pass1[i] = val;
      prev = val;
    }
    const cipher = new Uint8Array(n);
    let nxt = iv2;
    for (let i = n - 1; i >= 0; i--) {
      const val = ((pass1[i] + k3[i] + nxt) & 255) ^ k4[i];
      cipher[i] = val;
      nxt = val;
    }

    const elapsedMs = performance.now() - t0;
    return {
      plaintext: pixels,
      frqiInitial,
      frqiRotatedTheta: rotatedTheta,
      rotatedBytes,
      permuted,
      cipher,
      perm,
      permSeq,
      diffSeq,
      elapsedMs,
    };
  }

  function decryptImage(cipher, key) {
    const t0 = performance.now();
    const n = cipher.length;
    const { permSeq, diffSeq } = generateKeystreams(n, key);
    const { pauliMask, ryPhase, k1, k2, k3, k4, iv1, iv2 } = deriveKeys(diffSeq, n);

    // Reverse backward diffusion
    const pass1 = new Uint8Array(n);
    let nxt = iv2;
    for (let i = n - 1; i >= 0; i--) {
      const cur = cipher[i];
      pass1[i] = ((cur ^ k4[i]) - k3[i] - nxt) & 255;
      nxt = cur;
    }

    // Reverse forward diffusion
    const undiffused = new Uint8Array(n);
    let prev = iv1;
    for (let i = 0; i < n; i++) {
      const cur = pass1[i];
      undiffused[i] = ((cur ^ k2[i]) - k1[i] - prev) & 255;
      prev = cur;
    }

    // Inverse permutation
    const perm = argsortFloat64(permSeq);
    const unpermuted = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      unpermuted[perm[i]] = undiffused[i];
    }

    // Invert Ry + Pauli-X on FRQI angles
    const recoveredTheta = new Float64Array(n);
    const decrypted = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      const unrotLvl = (unpermuted[i] - ryPhase[i]) & 255;
      let t = (Math.PI * unrotLvl) / 255.0;
      if (pauliMask[i]) t = Math.PI - t;
      recoveredTheta[i] = t;
      let p = Math.round((t * 255.0) / Math.PI);
      if (p < 0) p = 0;
      if (p > 255) p = 255;
      decrypted[i] = p;
    }

    const elapsedMs = performance.now() - t0;
    return {
      cipher,
      undiffused,
      unpermuted,
      recoveredTheta,
      decrypted,
      elapsedMs,
    };
  }

  function histogram(pixels) {
    const bins = new Int32Array(256);
    for (let i = 0; i < pixels.length; i++) bins[pixels[i]]++;
    return bins;
  }

  function informationEntropy(pixels) {
    const bins = histogram(pixels);
    const n = pixels.length;
    let h = 0;
    for (let i = 0; i < 256; i++) {
      if (bins[i] > 0) {
        const p = bins[i] / n;
        h -= p * Math.log2(p);
      }
    }
    return h;
  }

  function chiSquareUniformity(pixels) {
    const bins = histogram(pixels);
    const expected = pixels.length / 256;
    let chi2 = 0;
    for (let i = 0; i < 256; i++) {
      const d = bins[i] - expected;
      chi2 += (d * d) / expected;
    }
    return { chiSquare: chi2, passes: chi2 < 293.2478 };
  }

  function pairCorr(xs, ys) {
    const n = xs.length;
    let sx = 0, sy = 0;
    for (let i = 0; i < n; i++) {
      sx += xs[i];
      sy += ys[i];
    }
    const mx = sx / n, my = sy / n;
    let num = 0, dx2 = 0, dy2 = 0;
    for (let i = 0; i < n; i++) {
      const dx = xs[i] - mx;
      const dy = ys[i] - my;
      num += dx * dy;
      dx2 += dx * dx;
      dy2 += dy * dy;
    }
    const denom = Math.sqrt(dx2 * dy2);
    return denom === 0 ? 0 : num / denom;
  }

  function adjacentCorrelation(pixels, w = IMG_W, h = IMG_H) {
    const hx = [], hy = [], vx = [], vy = [], dx = [], dy = [];
    for (let r = 0; r < h; r++) {
      for (let c = 0; c < w; c++) {
        const idx = r * w + c;
        if (c + 1 < w) {
          hx.push(pixels[idx]);
          hy.push(pixels[idx + 1]);
        }
        if (r + 1 < h) {
          vx.push(pixels[idx]);
          vy.push(pixels[idx + w]);
        }
        if (c + 1 < w && r + 1 < h) {
          dx.push(pixels[idx]);
          dy.push(pixels[idx + w + 1]);
        }
      }
    }
    const horizontal = pairCorr(hx, hy);
    const vertical = pairCorr(vx, vy);
    const diagonal = pairCorr(dx, dy);
    return {
      horizontal,
      vertical,
      diagonal,
      meanAbs: (Math.abs(horizontal) + Math.abs(vertical) + Math.abs(diagonal)) / 3,
    };
  }

  function npcrUaci(c1, c2) {
    const n = c1.length;
    let diffCount = 0;
    let diffSum = 0;
    for (let i = 0; i < n; i++) {
      if (c1[i] !== c2[i]) diffCount++;
      diffSum += Math.abs(c1[i] - c2[i]) / 255.0;
    }
    return {
      npcr: (diffCount / n) * 100,
      uaci: (diffSum / n) * 100,
    };
  }

  function computeRecoveryMetrics(orig, dec, w = IMG_W, h = IMG_H) {
    const n = orig.length;
    let sq = 0;
    let eq = 0;
    for (let i = 0; i < n; i++) {
      if (orig[i] === dec[i]) eq++;
      const d = orig[i] - dec[i];
      sq += d * d;
    }
    const mse = sq / n;
    const psnr = mse === 0 ? Infinity : 10 * Math.log10((255 * 255) / mse);

    // Blockwise 8x8 SSIM (matching Wang et al. formula)
    const c1 = (0.01 * 255) ** 2;
    const c2 = (0.03 * 255) ** 2;
    let ssimSum = 0;
    let blocks = 0;
    for (let r = 0; r < h; r += 8) {
      for (let c = 0; c < w; c += 8) {
        let m1 = 0, m2 = 0;
        for (let br = 0; br < 8; br++) {
          for (let bc = 0; bc < 8; bc++) {
            const idx = (r + br) * w + (c + bc);
            m1 += orig[idx];
            m2 += dec[idx];
          }
        }
        m1 /= 64;
        m2 /= 64;
        let v1 = 0, v2 = 0, cov = 0;
        for (let br = 0; br < 8; br++) {
          for (let bc = 0; bc < 8; bc++) {
            const idx = (r + br) * w + (c + bc);
            const d1 = orig[idx] - m1;
            const d2 = dec[idx] - m2;
            v1 += d1 * d1;
            v2 += d2 * d2;
            cov += d1 * d2;
          }
        }
        v1 /= 63;
        v2 /= 63;
        cov /= 63;
        const val = ((2 * m1 * m2 + c1) * (2 * cov + c2)) / ((m1 * m1 + m2 * m2 + c1) * (v1 + v2 + c2));
        ssimSum += val;
        blocks++;
      }
    }
    return {
      mse,
      psnr,
      ssim: ssimSum / blocks,
      exactMatch: eq === n,
      matchingPct: (eq / n) * 100,
    };
  }

  function computeLyapunov(r) {
    let x = 0.371;
    for (let i = 0; i < 300; i++) x = r * x * (1 - x);
    let sum = 0;
    for (let i = 0; i < 1500; i++) {
      x = r * x * (1 - x);
      sum += Math.log(Math.max(Math.abs(r * (1 - 2 * x)), 1e-15));
    }
    return sum / 1500;
  }

  function decodeBase64Sample(b64) {
    const bin = atob(b64);
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return arr;
  }

  global.QuantumCrypto = {
    IMG_W,
    IMG_H,
    N_PIXELS,
    addDecimalStrings,
    encryptImage,
    decryptImage,
    histogram,
    informationEntropy,
    chiSquareUniformity,
    adjacentCorrelation,
    npcrUaci,
    computeRecoveryMetrics,
    computeLyapunov,
    decodeBase64Sample,
    generateLogisticSequence,
  };
})(window);
