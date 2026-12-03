from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "report"
RESULTS = json.loads((ROOT / "results" / "experiments.json").read_text())

CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def build_html() -> Path:
    pm = RESULTS["plaintext_metrics"]
    cm = RESULTS["cipher_metrics"]
    ex = RESULTS["experiments"]
    qm = RESULTS["quantum_logistic_mode"]
    sweep = ex["parameter_sweep"]

    sweep_rows_html = "\n".join(
        f"""<tr>
          <td>{row['r']:.3f}</td>
          <td>{row['lyapunov']:+.4f}</td>
          <td>{(0.0 if abs(row['keystream_entropy']) < 1e-9 else row['keystream_entropy']):.3f}</td>
          <td>{row['permuted_corr']:.4f}</td>
          <td>{row['entropy']:.4f}</td>
          <td>{row['chi_square']:.1f}</td>
        </tr>"""
        for row in sweep
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Quantum Image Encryption and Decryption — Project Report</title>
  <style>
    @page {{
      size: A4 portrait;
      margin: 0.65in 0.6in 0.68in 0.6in;
      @bottom-center {{
        content: "BML Munjal University · Quantum Mechanics and Quantum Computing · Page " counter(page);
        font-family: "Times New Roman", Georgia, serif;
        font-size: 8pt;
        color: #475569;
      }}
    }}
    @page :first {{
      margin: 0.72in 0.75in 0.7in 0.75in;
      @bottom-center {{
        content: none;
      }}
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      color: #0f172a;
      font-family: "Times New Roman", Georgia, serif;
      background: #ffffff;
    }}

    /* ================= COVER PAGE ================= */
    .cover-page {{
      page-break-after: always;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      padding-top: 0.15in;
    }}

    .cover-course {{
      font-size: 20pt;
      font-weight: 700;
      margin: 0 0 18pt;
      color: #111827;
    }}

    .cover-label {{
      font-size: 16.5pt;
      font-weight: 700;
      letter-spacing: 0.04em;
      margin: 0 0 18pt;
      color: #111827;
    }}

    .cover-title {{
      font-size: 24pt;
      font-weight: 700;
      line-height: 1.24;
      margin: 0 0 20pt;
      max-width: 5.5in;
      color: #0f172a;
    }}

    .cover-sub {{
      font-size: 12pt;
      margin: 0 0 18pt;
      color: #1f2937;
    }}

    .cover-by {{
      font-size: 12.5pt;
      font-weight: 700;
      margin: 0 0 10pt;
      color: #111827;
    }}

    .cover-table {{
      width: 92%;
      border-collapse: collapse;
      margin: 0 auto 24pt;
      font-size: 11.5pt;
      text-align: left;
    }}

    .cover-table th,
    .cover-table td {{
      border: 1px solid #1e293b;
      padding: 6.5pt 9pt;
    }}

    .cover-table th {{
      background-color: #e4edf7;
      font-weight: 700;
      color: #0f172a;
    }}

    .cover-logo {{
      width: 148px;
      height: auto;
      margin: 4pt auto 16pt;
      display: block;
    }}

    .cover-dept {{
      font-size: 13pt;
      font-weight: 700;
      margin: 0 0 5pt;
      color: #111827;
    }}

    .cover-univ {{
      font-size: 13pt;
      font-weight: 700;
      margin: 0 0 14pt;
      color: #111827;
    }}

    .cover-date {{
      font-size: 12pt;
      margin: 0;
      color: #1f2937;
    }}

    /* ================= IEEE PAPER FORMAT ================= */
    .ieee-header {{
      text-align: center;
      margin-bottom: 12pt;
      padding-bottom: 8pt;
      border-bottom: 1px solid #cbd5e1;
    }}

    .ieee-title {{
      font-size: 16.5pt;
      font-weight: 700;
      line-height: 1.22;
      margin: 0 0 8pt;
      color: #0f172a;
    }}

    .ieee-authors {{
      font-size: 10pt;
      font-weight: 600;
      margin: 0 0 3pt;
    }}

    .ieee-affil {{
      font-size: 9pt;
      font-style: italic;
      color: #334155;
      margin: 0 0 3pt;
    }}

    .ieee-url {{
      font-size: 8.5pt;
      font-family: ui-monospace, Menlo, monospace;
      color: #0369a1;
      margin: 0;
    }}

    .ieee-columns {{
      column-count: 2;
      column-gap: 0.24in;
      font-size: 9.3pt;
      line-height: 1.36;
      text-align: justify;
    }}

    .abstract-block {{
      margin-bottom: 8pt;
    }}

    .lead-in {{
      font-weight: 700;
      font-style: italic;
    }}

    h2.sec-head {{
      font-size: 10pt;
      font-weight: 700;
      text-align: center;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      margin: 11pt 0 5pt;
      break-after: avoid;
    }}

    h3.sub-head {{
      font-size: 9.3pt;
      font-weight: 700;
      font-style: italic;
      margin: 7pt 0 3pt;
      break-after: avoid;
    }}

    p {{
      margin: 0 0 6pt;
      text-indent: 1em;
    }}

    p.no-indent {{
      text-indent: 0;
    }}

    .eq-box {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin: 6pt 0;
      padding: 4pt 6pt;
      background: #f8fafc;
      border-left: 2.5px solid #0284c7;
      font-size: 9pt;
      break-inside: avoid;
    }}

    .eq-math {{
      flex: 1;
      text-align: center;
      font-style: italic;
    }}

    .eq-num {{
      font-style: normal;
      font-size: 8.5pt;
      color: #475569;
      margin-left: 6pt;
    }}

    .ieee-fig {{
      margin: 8pt 0;
      padding: 5pt;
      border: 1px solid #e2e8f0;
      border-radius: 4px;
      background: #ffffff;
      break-inside: avoid;
      text-align: center;
    }}

    .ieee-fig.span-all {{
      column-span: all;
      margin: 9pt 0;
    }}

    .ieee-fig img {{
      width: 100%;
      height: auto;
      display: block;
      margin: 0 auto;
    }}

    .ieee-fig figcaption {{
      margin-top: 4pt;
      font-size: 8pt;
      line-height: 1.28;
      color: #334155;
      text-align: left;
    }}

    .ieee-table-wrap {{
      margin: 8pt 0;
      break-inside: avoid;
    }}

    .ieee-table-wrap.span-all {{
      column-span: all;
    }}

    .table-cap {{
      font-size: 8.2pt;
      font-weight: 700;
      text-transform: uppercase;
      text-align: center;
      margin-bottom: 3pt;
      letter-spacing: 0.02em;
    }}

    table.ieee-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 7.8pt;
      line-height: 1.25;
      font-variant-numeric: tabular-nums;
    }}

    table.ieee-table th,
    table.ieee-table td {{
      padding: 3.2pt 4pt;
      border-bottom: 0.75px solid #cbd5e1;
      text-align: left;
    }}

    table.ieee-table thead th {{
      border-top: 1.4px solid #0f172a;
      border-bottom: 1.1px solid #0f172a;
      background: #f1f5f9;
      font-weight: 700;
    }}

    table.ieee-table tbody tr:last-child td {{
      border-bottom: 1.4px solid #0f172a;
    }}

    ul.compact-list {{
      margin: 3pt 0 6pt;
      padding-left: 14pt;
    }}

    ul.compact-list li {{
      margin-bottom: 2.5pt;
    }}

    .refs {{
      font-size: 8.2pt;
      line-height: 1.3;
      padding-left: 0;
      list-style: none;
      margin: 4pt 0 0;
    }}

    .refs li {{
      margin-bottom: 4pt;
      padding-left: 16pt;
      text-indent: -16pt;
    }}

    code {{
      font-family: ui-monospace, Menlo, monospace;
      font-size: 8.2pt;
      background: #f1f5f9;
      padding: 0.5pt 2.5pt;
      border-radius: 2px;
    }}
  </style>
</head>
<body>

  <!-- ==================== PAGE 1: COVER PAGE ==================== -->
  <section class="cover-page">
    <p class="cover-course">Quantum Mechanics and Quantum Computing</p>
    <p class="cover-label">PROJECT REPORT</p>
    <h1 class="cover-title">Quantum Image Encryption and Decryption</h1>
    <p class="cover-sub">Submitted in partial fulfilment of the requirements of the course</p>
    <p class="cover-by">Submitted by</p>

    <table class="cover-table">
      <thead>
        <tr>
          <th style="width: 52%;">Name</th>
          <th style="width: 48%;">Enrolment Number</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>Aman</td><td>250294</td></tr>
        <tr><td>Harnoor</td><td>250385</td></tr>
        <tr><td>Ronak</td><td>250904</td></tr>
        <tr><td>Ekta</td><td>250374</td></tr>
      </tbody>
    </table>

    <img class="cover-logo" src="assets/bml_logo.png" alt="BML Munjal University Logo">

    <p class="cover-dept">School of Engineering and Technology</p>
    <p class="cover-univ">BML Munjal University, Gurugram</p>
    <p class="cover-date">December 2026</p>
  </section>

  <!-- ==================== PAGES 2+: IEEE PAPER ==================== -->
  <header class="ieee-header">
    <h1 class="ieee-title">Quantum-Inspired Image Encryption and Decryption Based on FRQI Representation and Logistic Quantum Chaos</h1>
    <p class="ieee-authors">Aman (250294), Harnoor (250385), Ronak (250904), and Ekta (250374)</p>
    <p class="ieee-affil">School of Engineering and Technology, BML Munjal University, Gurugram, Haryana, India</p>
    <p class="ieee-url">Interactive Web Laboratory: https://vivek-rahagir07.github.io/quantum-image-encryption/</p>
  </header>

  <div class="ieee-columns">
    <div class="abstract-block">
      <p class="no-indent"><span class="lead-in">Abstract—</span>Digital images exhibit strong inter-pixel spatial redundancy and high data volume, limiting the direct suitability of conventional text ciphers. Inspired by Wang <em>et al.</em> (2022), this paper presents a classical simulation framework and interactive web laboratory for quantum-inspired image encryption and lossless decryption. Grayscale images resized to 128&times;128 (8-bit, 16,384 pixels) are encoded via a Flexible Representation of Quantum Images (FRQI) phase mapping, &theta;<sub>i</sub> = &pi;&middot;pixel<sub>i</sub>/255, with unit-normalized qubit amplitudes |pixel<sub>i</sub>&rangle; = cos(&theta;<sub>i</sub>/2)|0&rangle; + sin(&theta;<sub>i</sub>/2)|1&rangle;. Conditional Pauli-X and discrete R<sub>y</sub> angle gates perturb the quantum color register before chaotic position permutation and bidirectional cipher-block-chained (CBC) XOR/modular diffusion driven by both the 1D logistic map and the 3D dissipative quantum logistic map. Critically, 50-digit arbitrary-precision arithmetic (Python <code>Decimal</code>) and 32-digit fixed-point arithmetic (JavaScript <code>BigInt</code>) prevent IEEE-754 float64 precision collapse near the critical point x<sub>0</sub> = 0.5. Experimental evaluation on the 128&times;128 <em>Cameraman</em> benchmark confirms exact lossless recovery (MSE = 0.0, PSNR = &infin;, SSIM = 1.0000), near-ideal cipher entropy (7.98794 bits), uniform histogram (&chi;&sup2; = 275.81 &lt; 293.25), near-zero adjacent correlation (0.0064 / &minus;0.0142 / 0.0090), high differential sensitivity (NPCR = 99.7314%, UACI = 33.0600%), and complete decryption failure under 10<sup>&minus;10</sup> key perturbations.</p>
    </div>

    <p class="no-indent"><span class="lead-in">Index Terms—</span>FRQI quantum image representation, logistic chaos, quantum logistic map, image encryption, NPCR, UACI, SSIM.</p>

    <h2 class="sec-head">I. Introduction</h2>
    <p>With the rapid expansion of cloud storage, telemedicine, and satellite imaging, securing visual media against statistical, brute-force, and differential attacks has become essential. Unlike text payloads, natural images display severe correlation among adjacent pixels and skewed intensity histograms. Classical block ciphers such as AES treat pixels as independent bitstreams without exploiting spatial scrambling or chaotic sensitivity.</p>
    <p>Quantum image processing addresses these challenges by encoding spatial coordinates and grayscale intensities into quantum superpositions. In particular, the Flexible Representation of Quantum Images (FRQI) [2] represents an N&times;N image using only O(log N) position qubits and one color qubit. Combining FRQI encoding with chaotic dynamical systems—such as the logistic quantum chaos scheme introduced by Wang <em>et al.</em> [1]—yields extreme sensitivity to initial keys and high-entropy ciphertext distributions.</p>
    <p>Because universal fault-tolerant quantum hardware remains constrained in qubit count and gate depth, FRQI and chaotic quantum-inspired operations can be simulated deterministically on classical hardware using NumPy angle arrays. In this project, we implement a complete four-stage quantum-inspired encryption/decryption pipeline in Python, conduct six quantitative security experiments, and deploy a real-time animated web laboratory on GitHub Pages.</p>

    <h2 class="sec-head">II. FRQI Quantum Image Representation</h2>
    <h3 class="sub-head">A. Stage 1: Image Preparation</h3>
    <p>An input image is converted to single-channel 8-bit grayscale and resampled via Lanczos filtering to 128&times;128 pixels, yielding N = 16,384 pixel intensities P<sub>i</sub> &isin; {{0, 1, &hellip;, 255}}.</p>

    <h3 class="sub-head">B. Stage 2: FRQI Angle &amp; Qubit State Encoding</h3>
    <p>Each 8-bit intensity P<sub>i</sub> is mapped onto a Bloch-sphere polar angle &theta;<sub>i</sub> &isin; [0, &pi;] and encoded into a conceptual single-qubit superposition:</p>
    <div class="eq-box">
      <div class="eq-math">&theta;<sub>i</sub> = (&pi; &middot; P<sub>i</sub>) / 255</div>
      <span class="eq-num">(1)</span>
    </div>
    <div class="eq-box">
      <div class="eq-math">|pixel<sub>i</sub>&rangle; = cos(&theta;<sub>i</sub> / 2)|0&rangle; + sin(&theta;<sub>i</sub> / 2)|1&rangle;</div>
      <span class="eq-num">(2)</span>
    </div>
    <p>Rather than materializing a 2<sup>15</sup>-dimensional tensor state vector, the simulation stores &theta;, cos(&theta;/2), and sin(&theta;/2) directly in 64-bit NumPy arrays. Across all 16,384 pixels, unit normalization |cos(&theta;<sub>i</sub>/2)|&sup2; + |sin(&theta;<sub>i</sub>/2)|&sup2; = 1 holds within IEEE-754 machine precision (maximum observed norm error: {RESULTS['frqi_max_norm_error']:.2e}).</p>

    <h3 class="sub-head">C. Quantum-Inspired Angle Modulation</h3>
    <p>To transform pixel intensities directly in quantum angle space without introducing floating-point rounding drift during decryption, two lossless operations are applied using chaotic control bits h<sub>i</sub> &isin; {{0,1}} and phase bytes k<sub>&phi;</sub>[i] &isin; {{0,&hellip;,255}}:</p>
    <ul class="compact-list">
      <li><strong>Conditional Pauli-X Gate:</strong> When h<sub>i</sub> = 1, |0&rangle; &harr; |1&rangle; swaps the qubit amplitudes, mapping &theta;<sub>i</sub> &rarr; &pi; &minus; &theta;<sub>i</sub> (exact complement 255 &minus; P<sub>i</sub>).</li>
      <li><strong>Discrete R<sub>y</sub> Phase Shift:</strong> Angle levels are rotated modulo 256 in discrete 8-bit phase space, &theta;<sub>i</sub>&prime; = &pi;&middot;((L<sub>i</sub> + k<sub>&phi;</sub>[i]) mod 256)/255, preserving exact invertibility.</li>
    </ul>

    <h2 class="sec-head">III. Logistic Chaos &amp; Cryptosystem Design</h2>
    <h3 class="sub-head">A. Chaotic Sequences and Precision Preservation</h3>
    <p>The primary chaotic keystream is generated using the 1D logistic map initialized with suggested parameters x<sub>0</sub> = 0.5, r = 3.99, and permutation seed s = 42:</p>
    <div class="eq-box">
      <div class="eq-math">x<sub>n+1</sub> = r &middot; x<sub>n</sub>(1 &minus; x<sub>n</sub>)</div>
      <span class="eq-num">(3)</span>
    </div>
    <p>An important numerical discovery emerged during key-sensitivity testing: because x<sub>0</sub> = 0.5 is the parabolic extremum where f&prime;(0.5) = 0, a key perturbation of &Delta;x<sub>0</sub> = 10<sup>&minus;10</sup> produces a quadratic first-step difference of r&middot;(10<sup>&minus;10</sup>)&sup2; &approx; 3.99&times;10<sup>&minus;20</sup>. In standard 64-bit floating-point arithmetic, 0.25 &minus; 10<sup>&minus;20</sup> rounds identically to 0.25, causing float64 simulations to falsely succeed when x<sub>0</sub> + 10<sup>&minus;10</sup> is tested. We resolved this by executing logistic iterations in 50-digit <code>Decimal</code> precision in Python and 32-digit scaled <code>BigInt</code> arithmetic in JavaScript.</p>
    <p>In addition, the engine supports the 3D dissipative quantum logistic map [1], [3] coupling classical mean x<sub>n</sub> with quantum fluctuation terms y<sub>n</sub>, z<sub>n</sub> under dissipation &beta; = 4.5, using modular unit wrapping to prevent boundary clamping from erasing differential sensitivity.</p>

    <figure class="ieee-fig span-all">
      <img src="../results/figures/pipeline_overview.png" alt="FRQI Quantum-Chaotic Encryption and Decryption Pipeline">
      <figcaption><strong>Fig. 1.</strong> End-to-end 4-stage FRQI quantum-chaotic simulation on the 128&times;128 <em>Cameraman</em> benchmark: (top) plaintext, FRQI angle representation &theta;, chaotic permutation, and final cipher image; (bottom) plaintext histogram, rotated FRQI angle distribution, near-uniform cipher histogram, and lossless decrypted output (MSE = 0, SSIM = 1).</figcaption>
    </figure>

    <h3 class="sub-head">B. Stage 3 &amp; Stage 4: Permutation, Diffusion &amp; Recovery</h3>
    <p>After discarding 250 transient burn-in iterations, the chaotic generator yields a permutation stream (seeded by SHA-256 mixing of s into x<sub>0</sub>) and a diffusion stream:</p>
    <ol style="margin: 3pt 0 6pt; padding-left: 15pt;">
      <li><strong>Chaotic Scrambling:</strong> Sorting the permutation stream defines a bijection &pi; over all 16,384 qubit positions.</li>
      <li><strong>Bidirectional CBC Diffusion:</strong> A forward pass (i = 0 &rarr; N&minus;1) followed by a backward pass (i = N&minus;1 &rarr; 0) combines modular addition and bitwise XOR with chaotic round keys (k<sub>1</sub>&ndash;k<sub>4</sub>) and feedback chaining so that flipping a single plaintext pixel propagates across the entire cipher image.</li>
      <li><strong>Decryption:</strong> Reversing backward diffusion, forward diffusion, inverse permutation &pi;<sup>&minus;1</sup>, inverse R<sub>y</sub>/Pauli-X angle gates, and decoding round(255&theta;/&pi;) recovers the exact original image.</li>
    </ol>

    <h2 class="sec-head">IV. Evaluation Metrics</h2>
    <p>Cipher security and recovery fidelity are quantified using standard cryptographic metrics [4], [5]:</p>
    <ul class="compact-list">
      <li><strong>Shannon Entropy H(X):</strong> Ideal 8-bit cipher approaches 8.0 bits/pixel.</li>
      <li><strong>Chi-Square Uniformity (&chi;&sup2;):</strong> Tests uniform bin expectation (64 pixels/bin); passing threshold at df = 255, &alpha; = 0.05 is &chi;&sup2; &lt; 293.25.</li>
      <li><strong>Adjacent Correlation (r<sub>xy</sub>):</strong> Pearson correlation across horizontal, vertical, and diagonal pairs (ideal &approx; 0).</li>
      <li><strong>NPCR &amp; UACI:</strong> Measures percentage of changed cipher pixels and average intensity shift after a +1 single-pixel plaintext modification (ideal &approx; 99.61% and 33.46%).</li>
      <li><strong>Recovery Fidelity:</strong> MSE (ideal 0), PSNR (ideal &infin;), SSIM (ideal 1.0), and pixel-by-pixel equality.</li>
    </ul>

    <h2 class="sec-head">V. Experimental Results and Analysis</h2>
    <p>All six project experiments were executed in Python on the 128&times;128 <em>Cameraman</em> image using default key (x<sub>0</sub> = 0.5, r = 3.99, seed = 42). Table I summarizes cipher statistics across both chaotic modes.</p>

    <div class="ieee-table-wrap">
      <div class="table-cap">Table I. Plaintext vs. Cipher Statistical Security Metrics</div>
      <table class="ieee-table">
        <thead>
          <tr>
            <th>Metric</th>
            <th>Plaintext</th>
            <th>Cipher (1D)</th>
            <th>Cipher (Quantum)</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Entropy (bits)</td><td>{pm['entropy']:.4f}</td><td>{cm['entropy']:.5f}</td><td>{qm['cipher_metrics']['entropy']:.5f}</td></tr>
          <tr><td>Chi-Square (&chi;&sup2;)</td><td>{pm['uniformity']['chi_square']:.1f}</td><td>{cm['uniformity']['chi_square']:.2f} (Pass)</td><td>{qm['cipher_metrics']['uniformity']['chi_square']:.2f} (Pass)</td></tr>
          <tr><td>Corr. Horizontal</td><td>{pm['correlation']['horizontal']:.4f}</td><td>{cm['correlation']['horizontal']:.4f}</td><td>{qm['cipher_metrics']['correlation']['horizontal']:.4f}</td></tr>
          <tr><td>Corr. Vertical</td><td>{pm['correlation']['vertical']:.4f}</td><td>{cm['correlation']['vertical']:.4f}</td><td>{qm['cipher_metrics']['correlation']['vertical']:.4f}</td></tr>
          <tr><td>Corr. Diagonal</td><td>{pm['correlation']['diagonal']:.4f}</td><td>{cm['correlation']['diagonal']:.4f}</td><td>{qm['cipher_metrics']['correlation']['diagonal']:.4f}</td></tr>
          <tr><td>NPCR / UACI (%)</td><td>&mdash;</td><td>{ex['one_pixel_change']['npcr']:.2f} / {ex['one_pixel_change']['uaci']:.2f}</td><td>{qm['one_pixel_change']['npcr']:.2f} / {qm['one_pixel_change']['uaci']:.2f}</td></tr>
          <tr><td>Enc. Time (ms)</td><td>&mdash;</td><td>{cm['time_ms']:.2f} ms</td><td>{qm['cipher_metrics']['time_ms']:.2f} ms</td></tr>
        </tbody>
      </table>
    </div>

    <figure class="ieee-fig">
      <img src="../results/figures/pixel_correlation.png" alt="Adjacent Pixel Correlation Scatter Plots">
      <figcaption><strong>Fig. 2.</strong> Adjacent pixel correlation distributions across horizontal, vertical, and diagonal directions. Plaintext pixels cluster tightly along the diagonal (r &gt; 0.93), whereas cipher pixels scatter uniformly across [0, 255]&sup2; (|r| &lt; 0.015).</figcaption>
    </figure>

    <h3 class="sub-head">A. Key Sensitivity (10<sup>&minus;10</sup> Perturbations &amp; Seed Change)</h3>
    <p>As detailed in Table II and illustrated in Fig. 3, decrypting with the exact key yields exact pixel-by-pixel equality (MSE = 0, PSNR = &infin;, SSIM = 1.0000). Perturbing x<sub>0</sub> by 10<sup>&minus;10</sup>, r by 10<sup>&minus;10</sup>, or changing the permutation seed from 42 to 43 produces unintelligible noise with SSIM &le; 0.0062 and &lt;0.5% matching pixels.</p>

    <div class="ieee-table-wrap">
      <div class="table-cap">Table II. Decryption &amp; Key Sensitivity Experiments</div>
      <table class="ieee-table">
        <thead>
          <tr>
            <th>Test Case</th>
            <th>MSE</th>
            <th>PSNR (dB)</th>
            <th>SSIM</th>
            <th>Match %</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Correct Key</td><td>{ex['correct_key']['mse']:.2f}</td><td>&infin;</td><td>{ex['correct_key']['ssim']:.4f}</td><td>{ex['correct_key']['matching_pixels_pct']:.2f}%</td></tr>
          <tr><td>Wrong x<sub>0</sub> + 10<sup>&minus;10</sup></td><td>{ex['wrong_x0_plus_1e_10']['mse']:.1f}</td><td>{ex['wrong_x0_plus_1e_10']['psnr']:.2f}</td><td>{ex['wrong_x0_plus_1e_10']['ssim']:.4f}</td><td>{ex['wrong_x0_plus_1e_10']['matching_pixels_pct']:.2f}%</td></tr>
          <tr><td>Wrong r + 10<sup>&minus;10</sup></td><td>{ex['wrong_r_plus_1e_10']['mse']:.1f}</td><td>{ex['wrong_r_plus_1e_10']['psnr']:.2f}</td><td>{ex['wrong_r_plus_1e_10']['ssim']:.4f}</td><td>{ex['wrong_r_plus_1e_10']['matching_pixels_pct']:.2f}%</td></tr>
          <tr><td>Seed = 43</td><td>{ex['different_seed_43']['mse']:.1f}</td><td>{ex['different_seed_43']['psnr']:.2f}</td><td>{ex['different_seed_43']['ssim']:.4f}</td><td>{ex['different_seed_43']['matching_pixels_pct']:.2f}%</td></tr>
        </tbody>
      </table>
    </div>

    <figure class="ieee-fig span-all">
      <img src="../results/figures/key_sensitivity.png" alt="Key Sensitivity Failure Modes">
      <figcaption><strong>Fig. 3.</strong> Key sensitivity comparison showing exact recovery under the original key versus complete visual destruction under x<sub>0</sub> + 10<sup>&minus;10</sup>, r + 10<sup>&minus;10</sup>, and permutation seed = 43.</figcaption>
    </figure>

    <h3 class="sub-head">B. Logistic Parameter Sweep &amp; One-Pixel Avalanche</h3>
    <p>Sweeping r from 2.80 to 3.999 (Table III, Fig. 4) reveals the phase transition at r &approx; 3.57. For r &le; 3.50, the Lyapunov exponent is negative (&lambda; &lt; 0), limiting keystream entropy to 0&ndash;2 bits and leaving high residual spatial correlation after permutation (0.64&ndash;0.91). Above r = 3.60, &lambda; turns positive, keystream entropy exceeds 7.95 bits, and permutation residual correlation collapses below 0.015.</p>

    <div class="ieee-table-wrap">
      <div class="table-cap">Table III. Parameter Sweep Across Control Parameter r</div>
      <table class="ieee-table">
        <thead>
          <tr>
            <th>r</th>
            <th>Lyapunov &lambda;</th>
            <th>Key Ent.</th>
            <th>Perm |Corr|</th>
            <th>Cipher Ent.</th>
            <th>&chi;&sup2;</th>
          </tr>
        </thead>
        <tbody>
          {sweep_rows_html}
        </tbody>
      </table>
    </div>

    <figure class="ieee-fig">
      <img src="../results/figures/parameter_sweep.png" alt="Parameter Sweep Results">
      <figcaption><strong>Fig. 4.</strong> Parameter sweep across r showing the sharp onset of chaos (&lambda; &gt; 0), keystream entropy saturation near 8 bits, and collapse of permuted residual correlation above r = 3.57.</figcaption>
    </figure>

    <figure class="ieee-fig">
      <img src="../results/figures/differential_attack.png" alt="Differential Attack One-Pixel Change">
      <figcaption><strong>Fig. 5.</strong> Differential avalanche test: incrementing pixel [64, 64] by +1 alters 99.7314% of ciphertext pixels (UACI = 33.0600%).</figcaption>
    </figure>

    <h2 class="sec-head">VI. Interactive Web Laboratory</h2>
    <p>To enable browser-based experimentation without installing Python dependencies, we developed a light-theme interactive web application hosted via GitHub Pages (<code>https://vivek-rahagir07.github.io/quantum-image-encryption/</code>). The client-side engine mirrors the Python implementation using 32-digit <code>BigInt</code> fixed-point chaos, providing an animated 5-stage pipeline, an interactive 3D FRQI Bloch sphere, a split-wipe comparator, live bifurcation/cobweb/10<sup>&minus;10</sup>-divergence plots, a 4-way sensitivity grid, and real-time NPCR/UACI and r-sweep analysis.</p>

    <h2 class="sec-head">VII. Conclusion</h2>
    <p>This work demonstrates an end-to-end classical simulation of FRQI quantum-inspired image encryption paired with high-precision logistic and quantum logistic chaos. All four stages—image preparation, FRQI qubit encoding, chaotic scrambling with bidirectional CBC diffusion, and exact inverse decryption—were validated through unit tests and six empirical benchmarks. The system achieves lossless reconstruction (MSE = 0, PSNR = &infin;, SSIM = 1.0000), strong statistical uniformity (&chi;&sup2; = 275.81, entropy = 7.98794 bits), robust differential avalanche (NPCR = 99.7314%, UACI = 33.0600%), and strict resistance against 10<sup>&minus;10</sup> key-perturbation attacks.</p>

    <h2 class="sec-head">References</h2>
    <ol class="refs">
      <li>[1] M. Wang, Y. Wang, J. Song, <em>et al.</em>, &ldquo;An image encryption scheme based on logistic quantum chaos,&rdquo; <em>Entropy</em>, vol. 24, no. 2, p. 251, Feb. 2022.</li>
      <li>[2] P. Q. Le, F. Dong, and K. Hirota, &ldquo;A flexible representation of quantum images for polynomial preparation, image compression, and processing operations,&rdquo; <em>Quantum Inf. Process.</em>, vol. 10, no. 1, pp. 63&ndash;84, Feb. 2011.</li>
      <li>[3] M. E. Goggin, B. Sundaram, and P. W. Milonni, &ldquo;Quantum logistic map,&rdquo; <em>Phys. Rev. A</em>, vol. 41, no. 10, pp. 5705&ndash;5708, May 1990.</li>
      <li>[4] Y. Wu, J. P. Noonan, and S. Agaian, &ldquo;NPCR and UACI randomness tests for image encryption,&rdquo; <em>Cyber J. Multidiscip. J. Sci. Technol.</em>, vol. 1, no. 2, pp. 31&ndash;38, Apr. 2011.</li>
      <li>[5] Z. Wang, A. C. Bovik, H. R. Sheikh, and E. P. Simoncelli, &ldquo;Image quality assessment: From error visibility to structural similarity,&rdquo; <em>IEEE Trans. Image Process.</em>, vol. 13, no. 4, pp. 600&ndash;612, Apr. 2004.</li>
    </ol>
  </div>
</body>
</html>
"""
    html_path = REPORT_DIR / "Quantum_Image_Encryption_Report.html"
    html_path.write_text(html)
    return html_path


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    subprocess.run(
        [
            CHROME_BIN,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
    )


if __name__ == "__main__":
    html_file = build_html()
    out_pdf = REPORT_DIR / "Quantum_Image_Encryption_Report.pdf"
    root_pdf = ROOT / "Quantum_Image_Encryption_Report.pdf"
    render_pdf(html_file, out_pdf)
    root_pdf.write_bytes(out_pdf.read_bytes())
    print("Generated PDF:", out_pdf, "and", root_pdf)
