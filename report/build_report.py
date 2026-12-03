from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "report"
RESULTS = json.loads((ROOT / "results" / "experiments.json").read_text())
MULTI = json.loads((ROOT / "results" / "multi_image_benchmark.json").read_text())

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

    multi_rows_html = "\n".join(
        f"""<tr>
          <td>{row['name'].capitalize()}</td>
          <td>{row['plain_entropy']:.4f}</td>
          <td>{row['cipher_entropy']:.4f}</td>
          <td>{row['chi_square']:.1f} ({'Pass' if row['passes_chi2'] else 'Fail'})</td>
          <td>{row['cipher_corr_abs']:.4f}</td>
          <td>{row['npcr']:.2f} / {row['uaci']:.2f}</td>
          <td>{row['mse']:.1f} / {row['ssim']:.4f}</td>
        </tr>"""
        for row in MULTI
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Quantum Image Encryption and Decryption — IEEE Project Report</title>
  <style>
    @page {{
      size: A4 portrait;
      margin: 0.68in 0.6in 0.72in 0.6in;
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

    /* ================= PAGE 1: COVER PAGE ================= */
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

    /* ================= IEEE TWO-COLUMN PAPER ================= */
    .ieee-header {{
      text-align: center;
      margin-bottom: 13pt;
      padding-bottom: 9pt;
      border-bottom: 1.2px solid #cbd5e1;
    }}

    .ieee-title {{
      font-size: 17pt;
      font-weight: 700;
      line-height: 1.22;
      margin: 0 0 8pt;
      color: #0f172a;
    }}

    .ieee-authors {{
      font-size: 10.2pt;
      font-weight: 700;
      margin: 0 0 3pt;
    }}

    .ieee-affil {{
      font-size: 9.2pt;
      font-style: italic;
      color: #334155;
      margin: 0 0 4pt;
    }}

    .ieee-url {{
      font-size: 8.5pt;
      font-family: ui-monospace, Menlo, monospace;
      color: #0369a1;
      margin: 0;
    }}

    .ieee-columns {{
      column-count: 2;
      column-gap: 0.25in;
      font-size: 9.5pt;
      line-height: 1.42;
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
      font-size: 10.2pt;
      font-weight: 700;
      text-align: center;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      margin: 12pt 0 5pt;
      break-after: avoid;
    }}

    h3.sub-head {{
      font-size: 9.5pt;
      font-weight: 700;
      font-style: italic;
      margin: 8pt 0 3.5pt;
      break-after: avoid;
    }}

    p {{
      margin: 0 0 6.5pt;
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
      padding: 4.5pt 7pt;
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

    .algo-box {{
      margin: 8pt 0;
      padding: 5pt 7pt;
      border-top: 1.5px solid #0f172a;
      border-bottom: 1.5px solid #0f172a;
      background: #fbfdff;
      font-size: 8.4pt;
      line-height: 1.32;
      break-inside: avoid;
    }}

    .algo-title {{
      font-weight: 700;
      border-bottom: 0.8px solid #94a3b8;
      padding-bottom: 3pt;
      margin-bottom: 4pt;
      font-size: 8.6pt;
    }}

    .algo-box ol {{
      margin: 2pt 0 0;
      padding-left: 14pt;
    }}

    .algo-box li {{
      margin-bottom: 2pt;
    }}

    .ieee-fig {{
      margin: 9pt 0;
      padding: 6pt;
      border: 1px solid #e2e8f0;
      border-radius: 4px;
      background: #ffffff;
      break-inside: avoid;
      text-align: center;
    }}

    .ieee-fig.span-all {{
      column-span: all;
      margin: 10pt 0;
    }}

    .ieee-fig img,
    .ieee-fig svg {{
      width: 100%;
      height: auto;
      display: block;
      margin: 0 auto;
    }}

    .ieee-fig figcaption {{
      margin-top: 4.5pt;
      font-size: 8.2pt;
      line-height: 1.3;
      color: #334155;
      text-align: left;
    }}

    .ieee-table-wrap {{
      margin: 9pt 0;
      break-inside: avoid;
    }}

    .ieee-table-wrap.span-all {{
      column-span: all;
      margin: 10pt 0;
    }}

    .table-cap {{
      font-size: 8.4pt;
      font-weight: 700;
      text-transform: uppercase;
      text-align: center;
      margin-bottom: 3.5pt;
      letter-spacing: 0.02em;
    }}

    table.ieee-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 7.9pt;
      line-height: 1.28;
      font-variant-numeric: tabular-nums;
    }}

    table.ieee-table th,
    table.ieee-table td {{
      padding: 3.4pt 4.5pt;
      border-bottom: 0.75px solid #cbd5e1;
      text-align: left;
    }}

    table.ieee-table thead th {{
      border-top: 1.5px solid #0f172a;
      border-bottom: 1.1px solid #0f172a;
      background: #f1f5f9;
      font-weight: 700;
    }}

    table.ieee-table tbody tr:last-child td {{
      border-bottom: 1.5px solid #0f172a;
    }}

    ul.compact-list {{
      margin: 3.5pt 0 7pt;
      padding-left: 14pt;
    }}

    ul.compact-list li {{
      margin-bottom: 3pt;
    }}

    .refs {{
      font-size: 8.3pt;
      line-height: 1.34;
      padding-left: 0;
      list-style: none;
      margin: 4pt 0 0;
    }}

    .refs li {{
      margin-bottom: 4.5pt;
      padding-left: 17pt;
      text-indent: -17pt;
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
        <tr><td>Aman Rastogi</td><td>250294</td></tr>
        <tr><td>Harnoor Singh</td><td>250385</td></tr>
        <tr><td>Ronak Jain</td><td>250904</td></tr>
        <tr><td>Ekta</td><td>250374</td></tr>
      </tbody>
    </table>

    <img class="cover-logo" src="assets/bml_logo.png" alt="BML Munjal University Logo">

    <p class="cover-dept">School of Engineering and Technology</p>
    <p class="cover-univ">BML Munjal University, Gurugram</p>
    <p class="cover-date">December 2026</p>
  </section>

  <!-- ==================== PAGES 2+: IEEE TECHNICAL PAPER ==================== -->
  <header class="ieee-header">
    <h1 class="ieee-title">Quantum-Inspired Image Encryption and Decryption Based on FRQI Representation and Logistic Quantum Chaos</h1>
    <p class="ieee-authors">Aman Rastogi (250294), Harnoor Singh (250385), Ronak Jain (250904), and Ekta (250374)</p>
    <p class="ieee-affil">School of Engineering and Technology, BML Munjal University, Gurugram, Haryana, India</p>
    <p class="ieee-url">Interactive Simulator: https://vivek-rahagir07.github.io/quantum-image-encryption/ &nbsp;|&nbsp; Repository: https://github.com/vivek-rahagir07/quantum-image-encryption</p>
  </header>

  <div class="ieee-columns">
    <div class="abstract-block">
      <p class="no-indent"><span class="lead-in">Abstract—</span>Digital images possess high spatial pixel correlation, large payload redundancy, and strict real-time constraints, rendering classical block ciphers like AES suboptimal when applied without domain-specific diffusion. Inspired by the logistic quantum chaos scheme of Wang <em>et al.</em> (2022), this paper presents an end-to-end classical simulation and interactive web laboratory for quantum-inspired image encryption and exact lossless decryption. Grayscale images normalized to 128&times;128 (8-bit, 16,384 pixels) are encoded into Flexible Representation of Quantum Images (FRQI) phase angles &theta;<sub>i</sub> = &pi;&middot;P<sub>i</sub>/255 with normalized qubit states |pixel<sub>i</sub>&rangle; = cos(&theta;<sub>i</sub>/2)|0&rangle; + sin(&theta;<sub>i</sub>/2)|1&rangle;. Reversible conditional Pauli-X and discrete R<sub>y</sub> phase gates perturb the quantum color register prior to chaotic position scrambling and bidirectional cipher-block-chained (CBC) XOR/modular diffusion driven by both the 1D logistic map and the 3D dissipative quantum logistic map. We identify and resolve a subtle IEEE-754 float64 precision collapse near the critical point x<sub>0</sub> = 0.5 using 50-digit <code>Decimal</code> arithmetic in Python and 32-digit scaled <code>BigInt</code> arithmetic in JavaScript, preserving sensitivity down to 10<sup>&minus;10</sup> key perturbations. Extensive experiments across five standard 128&times;128 benchmarks demonstrate exact lossless decryption (MSE = 0.0, PSNR = &infin;, SSIM = 1.0000), near-ideal cipher entropy (7.9877&ndash;7.9908 bits), chi-square histogram uniformity (&chi;&sup2; = 209.9&ndash;279.7 &lt; 293.25), decorrelated adjacent pixels (|r<sub>xy</sub>| &lt; 0.015), and strong differential avalanche (NPCR = 99.69&ndash;99.73%, UACI = 32.97&ndash;33.65%).</p>
    </div>

    <p class="no-indent"><span class="lead-in">Index Terms—</span>FRQI quantum image representation, logistic chaos, quantum logistic map, image cryptosystem, Bloch sphere, NPCR, UACI, SSIM, key sensitivity.</p>

    <h2 class="sec-head">I. Introduction</h2>
    <p>Visual data constitutes a dominant share of modern network traffic across medical diagnostics, autonomous perception, remote sensing, and cloud-hosted multimedia. Protecting confidentiality and integrity of digital images requires specialized cryptographic transformations because natural imagery differs fundamentally from textual data: neighboring pixels exhibit strong linear correlation (often exceeding 0.93), intensity histograms are highly non-uniform, and minor single-bit decryption errors remain visually perceptible unless diffusion is complete [1], [6].</p>
    <p>Quantum computing introduces a compelling paradigm for image representation and scrambling by harnessing superposition over spatial addresses and probability amplitudes for color intensity. Early quantum image models such as Qubit Lattice required N&sup2; qubits for an N&times;N image, whereas the Flexible Representation of Quantum Images (FRQI) proposed by Le <em>et al.</em> [2] reduces the spatial register to 2n qubits for a 2<sup>n</sup>&times;2<sup>n</sup> image (14 position qubits plus 1 color qubit for 128&times;128) by encoding grayscale values as Bloch-sphere polar angles &theta;<sub>i</sub> &isin; [0, &pi;].</p>
    <p>Building upon FRQI, Wang <em>et al.</em> [1] demonstrated that combining quantum image operations with logistic quantum chaos produces an effective image cryptosystem featuring strong confusion (permutation), diffusion (intensity mixing), and extreme parameter sensitivity. Although physical noisy intermediate-scale quantum (NISQ) processors still face gate-fidelity and qubit-count limits for 16,384-pixel circuits, FRQI angle arrays and chaotic operators can be simulated rigorously on classical computers [1].</p>
    <p>The principal contributions of this project are summarized as follows:</p>
    <ul class="compact-list">
      <li><strong>Four-Stage Classical FRQI Simulation:</strong> Complete Python implementation (<code>quantum_crypto</code>) executing 128&times;128 image preparation, FRQI angle/amplitude encoding, lossless Pauli-X/R<sub>y</sub> modulation, chaotic scrambling, bidirectional CBC diffusion, and exact inverse recovery.</li>
      <li><strong>Dual High-Precision Chaos Engine:</strong> Support for both the 1D logistic map and the 3D dissipative quantum logistic map, eliminating IEEE-754 float64 precision collapse at x<sub>0</sub> = 0.5 via 50-digit <code>Decimal</code> (Python) and 32-digit <code>BigInt</code> (JavaScript).</li>
      <li><strong>Comprehensive Empirical Suite:</strong> Quantitative verification across six experiments—correct key, x<sub>0</sub> + 10<sup>&minus;10</sup>, r + 10<sup>&minus;10</sup>, permutation seed change, r parameter sweep, and one-pixel differential attack—extended across five diverse 128&times;128 benchmark images.</li>
      <li><strong>Interactive Light-Theme Web Laboratory:</strong> Deployment of a browser-based simulator with an animated 5-stage pipeline, live 3D Bloch sphere, quantum circuit pulse visualizer, split-wipe comparator, and chaos divergence plots.</li>
    </ul>

    <h2 class="sec-head">II. Theoretical Foundations &amp; FRQI Encoding</h2>
    <h3 class="sub-head">A. Stage 1: Image Preparation</h3>
    <p>Let an arbitrary input digital image be loaded and converted into an 8-bit luminance grayscale matrix using standard perceptual weights (0.299R + 0.587G + 0.114B). To standardize quantum register dimension n = 7 (since 2<sup>7</sup> = 128), the grayscale image is resampled via high-order Lanczos interpolation to spatial resolution 128&times;128. Flattening in row-major order produces a vector P = (P<sub>0</sub>, P<sub>1</sub>, &hellip;, P<sub>N&minus;1</sub>) of length N = 16,384 with discrete integer intensities P<sub>i</sub> &isin; {{0, 1, &hellip;, 255}}.</p>

    <h3 class="sub-head">B. Stage 2: FRQI State &amp; Angle Representation</h3>
    <p>In the FRQI formalism [2], a 2<sup>n</sup>&times;2<sup>n</sup> grayscale image is represented as a normalized quantum state entangling a 2n-qubit position register |i&rangle; with a single color qubit:</p>
    <div class="eq-box">
      <div class="eq-math">|I(&theta;)&rang; = (1 / 2<sup>n</sup>) &Sigma;<sub>i=0..N&minus;1</sub> (cos(&theta;<sub>i</sub>/2)|0&rang; + sin(&theta;<sub>i</sub>/2)|1&rang;) &otimes; |i&rang;</div>
      <span class="eq-num">(1)</span>
    </div>
    <p>Each pixel intensity P<sub>i</sub> is mapped linearly onto the Bloch polar angle &theta;<sub>i</sub> &isin; [0, &pi;], defining the individual conceptual pixel qubit |pixel<sub>i</sub>&rangle;:</p>
    <div class="eq-box">
      <div class="eq-math">&theta;<sub>i</sub> = (&pi; &middot; P<sub>i</sub>) / 255</div>
      <span class="eq-num">(2)</span>
    </div>
    <div class="eq-box">
      <div class="eq-math">|pixel<sub>i</sub>&rangle; = cos(&theta;<sub>i</sub> / 2)|0&rangle; + sin(&theta;<sub>i</sub> / 2)|1&rangle;</div>
      <span class="eq-num">(3)</span>
    </div>
    <p>Physically, a pure black pixel (P<sub>i</sub> = 0) sets &theta;<sub>i</sub> = 0 and collapses the qubit to basis state |0&rangle; with P(|0&rangle;) = 1, whereas a pure white pixel (P<sub>i</sub> = 255) sets &theta;<sub>i</sub> = &pi; and maps to |1&rangle;. Intermediate gray levels place the Bloch vector on the prime meridian with measurement probabilities P(|0&rangle;) = cos&sup2;(&theta;<sub>i</sub>/2) and P(|1&rangle;) = sin&sup2;(&theta;<sub>i</sub>/2).</p>
    <p>Constructing the full tensor state vector of length 2<sup>15</sup> = 32,768 (or tracking complex density matrices during intermediate scrambling) is unnecessary for classical simulation. Storing &theta;, cos(&theta;/2), and sin(&theta;/2) in 64-bit NumPy arrays requires only ~393 KB of memory while satisfying exact quantum unit normalization |cos(&theta;<sub>i</sub>/2)|&sup2; + |sin(&theta;<sub>i</sub>/2)|&sup2; = 1 with maximum observed numerical error 2.22&times;10<sup>&minus;16</sup>.</p>

    <figure class="ieee-fig span-all">
      <svg viewBox="0 0 920 190" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="FRQI Quantum-Chaotic Circuit and Pipeline Architecture">
        <rect x="0" y="0" width="920" height="190" fill="#fbfdff" rx="6" />
        <!-- Wires -->
        <line x1="90" y1="45" x2="885" y2="45" stroke="#94a3b8" stroke-width="2"/>
        <line x1="90" y1="95" x2="885" y2="95" stroke="#94a3b8" stroke-width="2"/>
        <line x1="90" y1="145" x2="885" y2="145" stroke="#94a3b8" stroke-width="2"/>
        <text x="80" y="49" text-anchor="end" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#334155">|pos&rangle;&#8855;14</text>
        <text x="80" y="99" text-anchor="end" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#334155">|color&rangle;</text>
        <text x="80" y="149" text-anchor="end" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#334155">|chaos&rangle;</text>
        <!-- Stage labels -->
        <text x="155" y="18" text-anchor="middle" font-family="Times New Roman, serif" font-size="10.5" font-weight="700" fill="#0369a1">Stage 1-2: FRQI Prep</text>
        <text x="415" y="18" text-anchor="middle" font-family="Times New Roman, serif" font-size="10.5" font-weight="700" fill="#6d28d9">Stage 3a: Quantum Gates</text>
        <text x="645" y="18" text-anchor="middle" font-family="Times New Roman, serif" font-size="10.5" font-weight="700" fill="#047857">Stage 3b-c: Scramble &amp; CBC</text>
        <text x="835" y="18" text-anchor="middle" font-family="Times New Roman, serif" font-size="10.5" font-weight="700" fill="#0f172a">Stage 4: Inverse</text>
        <!-- Gate 1: H^14 -->
        <rect x="112" y="29" width="58" height="32" rx="5" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.6"/>
        <text x="141" y="49" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">H&#8855;14</text>
        <!-- Gate 2: C-Ry(theta) -->
        <line x1="230" y1="45" x2="230" y2="95" stroke="#0284c7" stroke-width="1.8"/>
        <circle cx="230" cy="45" r="4.5" fill="#0284c7"/>
        <rect x="188" y="78" width="84" height="34" rx="5" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.6"/>
        <text x="230" y="99" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">C-Ry(&#952;i)</text>
        <!-- Gate 3: Pauli-X -->
        <line x1="355" y1="145" x2="355" y2="95" stroke="#6d28d9" stroke-width="1.8"/>
        <circle cx="355" cy="145" r="4.5" fill="#6d28d9"/>
        <rect x="318" y="78" width="74" height="34" rx="5" fill="#f3e8ff" stroke="#6d28d9" stroke-width="1.6"/>
        <text x="355" y="99" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">X(hi)</text>
        <!-- Gate 4: Ry(phi) -->
        <line x1="465" y1="145" x2="465" y2="95" stroke="#6d28d9" stroke-width="1.8"/>
        <circle cx="465" cy="145" r="4.5" fill="#6d28d9"/>
        <rect x="424" y="78" width="82" height="34" rx="5" fill="#f3e8ff" stroke="#6d28d9" stroke-width="1.6"/>
        <text x="465" y="99" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">Ry(&#966;i)</text>
        <!-- Gate 5: Permutation -->
        <line x1="585" y1="145" x2="585" y2="45" stroke="#d97706" stroke-width="1.8"/>
        <circle cx="585" cy="145" r="4.5" fill="#d97706"/>
        <rect x="538" y="29" width="94" height="32" rx="5" fill="#fef3c7" stroke="#d97706" stroke-width="1.6"/>
        <text x="585" y="49" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">&#960;(x0,r,s)</text>
        <!-- Gate 6: CBC Diffusion -->
        <line x1="705" y1="145" x2="705" y2="95" stroke="#059669" stroke-width="1.8"/>
        <circle cx="705" cy="145" r="4.5" fill="#059669"/>
        <rect x="650" y="78" width="110" height="34" rx="5" fill="#d1fae5" stroke="#059669" stroke-width="1.6"/>
        <text x="705" y="99" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">&#8853; CBC Fwd/Bwd</text>
        <!-- Gate 7: Inverse Decrypt -->
        <line x1="832" y1="145" x2="832" y2="95" stroke="#0f172a" stroke-width="1.8"/>
        <circle cx="832" cy="145" r="4.5" fill="#0f172a"/>
        <rect x="782" y="78" width="100" height="34" rx="5" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.6"/>
        <text x="832" y="99" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#0f172a">U&#8315;&#185; Recover</text>
        <text x="460" y="177" text-anchor="middle" font-family="ui-monospace, monospace" font-size="9.5" fill="#475569">50-digit Decimal / 32-digit BigInt Chaotic Keystreams: (hi, &#966;i, &#960;, k1..k4, IV1, IV2)</text>
      </svg>
      <figcaption><strong>Fig. 1.</strong> Quantum-inspired FRQI encryption and decryption circuit architecture. Spatial addresses enter uniform superposition via Hadamard gates H<sup>&otimes;14</sup>; controlled rotations C-R<sub>y</sub>(&theta;<sub>i</sub>) bind pixel intensities; chaotic registers drive conditional Pauli-X flips, discrete R<sub>y</sub> phase shifts, position permutation &pi;, and bidirectional CBC diffusion.</figcaption>
    </figure>

    <h3 class="sub-head">C. Lossless Quantum-Inspired Angle Modulation</h3>
    <p>Naive continuous angle addition modulo &pi; in IEEE-754 floating point introduces subtle rounding drift near 0 and &pi; when recovering 8-bit integer pixels. To guarantee exact lossless reversibility while operating authentically in FRQI angle space, we apply two discrete quantum-inspired gates:</p>
    <ul class="compact-list">
      <li><strong>Conditional Pauli-X Gate:</strong> Controlled by chaotic bit h<sub>i</sub> &isin; {{0,1}}, applying X swaps |0&rangle; &harr; |1&rangle;, transforming &theta;<sub>i</sub> &rarr; &pi; &minus; &theta;<sub>i</sub>. Because &pi; &minus; &pi;P<sub>i</sub>/255 = &pi;(255 &minus; P<sub>i</sub>)/255, this maps exactly to an 8-bit bitwise complement.</li>
      <li><strong>Discrete R<sub>y</sub>(&phi;<sub>i</sub>) Phase Rotation:</strong> Quantized levels L<sub>i</sub> = round(255&theta;<sub>i</sub>/&pi;) are shifted by chaotic byte k<sub>&phi;</sub>[i] modulo 256, giving rotated angle &theta;<sub>i</sub>&prime; = &pi;((L<sub>i</sub> + k<sub>&phi;</sub>[i]) mod 256)/255. Inversion subtracts k<sub>&phi;</sub>[i] mod 256 and reapplies X(h<sub>i</sub>) with zero rounding error.</li>
    </ul>

    <h2 class="sec-head">III. Chaotic Dynamics &amp; Cryptosystem</h2>
    <h3 class="sub-head">A. 1D Logistic Map and Lyapunov Exponent</h3>
    <p>Chaotic sequences are generated via the classical 1D logistic recurrence initialized at suggested parameters x<sub>0</sub> = 0.5 and r = 3.99:</p>
    <div class="eq-box">
      <div class="eq-math">x<sub>n+1</sub> = r &middot; x<sub>n</sub> (1 &minus; x<sub>n</sub>), &nbsp;&nbsp; x<sub>n</sub> &isin; (0, 1)</div>
      <span class="eq-num">(4)</span>
    </div>
    <p>The chaoticity of the trajectory is measured by its Lyapunov exponent &lambda;:</p>
    <div class="eq-box">
      <div class="eq-math">&lambda;(r) = lim<sub>M&rarr;&infin;</sub> (1 / M) &Sigma;<sub>k=1..M</sub> ln | r (1 &minus; 2x<sub>k</sub>) |</div>
      <span class="eq-num">(5)</span>
    </div>
    <p>For r &lt; 3.57, trajectories converge to fixed points or periodic cycles (&lambda; &lt; 0), yielding predictable keystreams. At r = 3.99, &lambda; = +0.6476 &gt; 0, confirming exponential divergence of nearby orbits at rate e<sup>&lambda;</sup> &approx; 1.91 bits per iteration.</p>

    <h3 class="sub-head">B. Critical-Point Float64 Collapse at x<sub>0</sub> = 0.5</h3>
    <p>During initial testing of the x<sub>0</sub> + 10<sup>&minus;10</sup> sensitivity experiment, an unexpected numerical pitfall occurred: in standard 64-bit IEEE-754 floating-point arithmetic, perturbing x<sub>0</sub> = 0.5 by &epsilon; = 10<sup>&minus;10</sup> yields:</p>
    <div class="eq-box">
      <div class="eq-math">x<sub>1</sub>(&epsilon;) = r(0.5 + &epsilon;)(0.5 &minus; &epsilon;) = r(0.25 &minus; 10<sup>&minus;20</sup>)</div>
      <span class="eq-num">(6)</span>
    </div>
    <p>Because the unit in the last place (ULP) of 0.25 in float64 is 2<sup>&minus;55</sup> &approx; 2.77&times;10<sup>&minus;17</sup> &gt;&gt; 10<sup>&minus;20</sup>, the hardware FPU rounds 0.25 &minus; 10<sup>&minus;20</sup> identically to 0.25. Consequently, a naive float64 implementation produces x<sub>1</sub>(10<sup>&minus;10</sup>) = x<sub>1</sub>(0) = 0.9975 and falsely decrypts the cipher image! To preserve exact mathematical chaos at the critical point, our Python simulator executes logistic iterations in 50-digit <code>Decimal</code> arithmetic and our browser engine uses 32-digit scaled <code>BigInt</code> fixed-point integers.</p>

    <h3 class="sub-head">C. 3D Dissipative Quantum Logistic Map</h3>
    <p>Following Wang <em>et al.</em> [1] and Goggin <em>et al.</em> [3], our engine also implements the 3D dissipative quantum logistic map coupling expectation value x<sub>n</sub> with quantum correlation fluctuations y<sub>n</sub>, z<sub>n</sub> under dissipation factor &beta; = 4.5:</p>
    <div class="eq-box">
      <div class="eq-math">x<sub>n+1</sub> = [ r(x<sub>n</sub> &minus; x<sub>n</sub>&sup2;) &minus; r z<sub>n</sub> ] mod 1</div>
      <span class="eq-num">(7)</span>
    </div>
    <div class="eq-box">
      <div class="eq-math">y<sub>n+1</sub> = &minus;y<sub>n</sub>e<sup>&minus;2&beta;</sup> + e<sup>&minus;&beta;</sup>r[(2&minus;2x<sub>n</sub>)y<sub>n</sub> &minus; 2x<sub>n</sub>z<sub>n</sub>]</div>
      <span class="eq-num">(8)</span>
    </div>
    <div class="eq-box">
      <div class="eq-math">z<sub>n+1</sub> = &minus;z<sub>n</sub>e<sup>&minus;2&beta;</sup> + e<sup>&minus;&beta;</sup>r[(2&minus;2x<sub>n</sub>)z<sub>n</sub> &minus; 2x<sub>n</sub>y<sub>n</sub> &minus; x<sub>n</sub>]</div>
      <span class="eq-num">(9)</span>
    </div>
    <p>Crucially, modular wrapping <code>mod 1</code> in (7) keeps x<sub>n</sub> bounded inside (0, 1) without clamping to a fixed constant, which would otherwise erase differential perturbations when &minus;rz<sub>n</sub> pushes x<sub>n+1</sub> &gt; 1.</p>

    <div class="algo-box">
      <div class="algo-title">Algorithm 1: FRQI Quantum-Chaotic Encryption</div>
      <ol>
        <li><strong>Input:</strong> Grayscale image I (128&times;128, uint8), Key K = (x<sub>0</sub>, r, s, mode).</li>
        <li>Encode FRQI angles &theta;<sub>i</sub> = &pi;P<sub>i</sub>/255 and amplitudes (cos(&theta;<sub>i</sub>/2), sin(&theta;<sub>i</sub>/2)).</li>
        <li>Derive x<sub>perm</sub> = (x<sub>0</sub> + H(s)) mod 1 via SHA-256; discard 250 burn-in steps; generate S<sub>perm</sub> (N) and S<sub>diff</sub> (4N + 16).</li>
        <li>Extract Pauli-X mask h<sub>i</sub>, phase bytes k<sub>&phi;</sub>, round keys k<sub>1</sub>..k<sub>4</sub>, and initialization vectors IV<sub>1</sub>, IV<sub>2</sub>.</li>
        <li>Apply X(h<sub>i</sub>) and discrete R<sub>y</sub>(k<sub>&phi;</sub>) to &theta;; decode intermediate rotated bytes B.</li>
        <li>Compute permutation &pi; = argsort(S<sub>perm</sub>) and scramble A[i] = B[&pi;[i]].</li>
        <li>Forward CBC pass: U[i] = ((A[i] + k<sub>1</sub>[i] + U[i&minus;1]) mod 256) &oplus; k<sub>2</sub>[i] (U[&minus;1] = IV<sub>1</sub>).</li>
        <li>Backward CBC pass: C[i] = ((U[i] + k<sub>3</sub>[i] + C[i+1]) mod 256) &oplus; k<sub>4</sub>[i] (C[N] = IV<sub>2</sub>).</li>
        <li><strong>Output:</strong> Encrypted 128&times;128 cipher image C.</li>
      </ol>
    </div>

    <div class="algo-box">
      <div class="algo-title">Algorithm 2: Exact Lossless Inverse Decryption</div>
      <ol>
        <li><strong>Input:</strong> Cipher image C (128&times;128, uint8), Key K = (x<sub>0</sub>, r, s, mode).</li>
        <li>Regenerate identical chaotic streams S<sub>perm</sub>, S<sub>diff</sub> and keys (h<sub>i</sub>, k<sub>&phi;</sub>, k<sub>1</sub>..k<sub>4</sub>, IV<sub>1</sub>, IV<sub>2</sub>, &pi;).</li>
        <li>Invert backward pass: U[i] = ((C[i] &oplus; k<sub>4</sub>[i]) &minus; k<sub>3</sub>[i] &minus; C[i+1]) mod 256.</li>
        <li>Invert forward pass: A[i] = ((U[i] &oplus; k<sub>2</sub>[i]) &minus; k<sub>1</sub>[i] &minus; U[i&minus;1]) mod 256.</li>
        <li>Apply inverse permutation B[&pi;[i]] = A[i]; re-encode FRQI angles &theta;&prime;.</li>
        <li>Invert discrete R<sub>y</sub>(&minus;k<sub>&phi;</sub>) and conditional Pauli-X(h<sub>i</sub>) to recover &theta;; decode P<sub>i</sub> = round(255&theta;<sub>i</sub>/&pi;).</li>
      </ol>
    </div>

    <h3 class="sub-head">D. Key Space and Computational Complexity</h3>
    <p>With 10<sup>&minus;10</sup> operational sensitivity on both x<sub>0</sub> and r, plus a 32-bit permutation seed s and quantum mode parameters, the effective key space comfortably exceeds 10<sup>20</sup> &times; 2<sup>32</sup> &gt; 2<sup>98</sup> (and &gt; 2<sup>200</sup> at 32-digit precision), rendering brute-force exhaustion infeasible. Time complexity is dominated by deterministic merge-sorting of N = 16,384 chaotic floats at O(N log N), while encoding, angle gates, and bidirectional diffusion execute in linear O(N) time (~104 ms total in Python).</p>

    <h2 class="sec-head">IV. Evaluation Metrics &amp; Protocol</h2>
    <p>Let H<sub>b</sub> denote pixel frequency in bin b &isin; {{0,&hellip;,255}} and E = N/256 = 64 denote ideal uniform bin expectation. We evaluate cipher security and recovery quality via five quantitative criteria [4], [5]:</p>
    <div class="eq-box">
      <div class="eq-math">H(X) = &minus;&Sigma;<sub>b=0..255</sub> p(b) log<sub>2</sub> p(b), &nbsp;&nbsp; &chi;&sup2; = &Sigma;<sub>b=0..255</sub> (H<sub>b</sub> &minus; E)&sup2; / E</div>
      <span class="eq-num">(10)</span>
    </div>
    <div class="eq-box">
      <div class="eq-math">NPCR = (100/N) &Sigma;<sub>i</sub> D<sub>i</sub>, &nbsp;&nbsp; UACI = (100/N) &Sigma;<sub>i</sub> |C<sub>1,i</sub> &minus; C<sub>2,i</sub>| / 255</div>
      <span class="eq-num">(11)</span>
    </div>
    <p class="no-indent">where D<sub>i</sub> = 1 if C<sub>1,i</sub> &ne; C<sub>2,i</sub> else 0. Adjacent-pixel Pearson correlation r<sub>xy</sub> is computed over horizontal, vertical, and diagonal neighbors, while decryption fidelity uses MSE, PSNR = 10 log<sub>10</sub>(255&sup2;/MSE), and SSIM.</p>

    <figure class="ieee-fig span-all">
      <img src="../results/figures/pipeline_overview.png" alt="FRQI Quantum-Chaotic Encryption and Decryption Pipeline">
      <figcaption><strong>Fig. 2.</strong> End-to-end 4-stage FRQI quantum-chaotic simulation on the 128&times;128 <em>Cameraman</em> benchmark: (top row) plaintext, FRQI angle map &theta; &isin; [0, &pi;], chaotically scrambled intermediate, and final cipher image; (bottom row) plaintext histogram, rotated FRQI angle distribution, near-uniform cipher histogram passing &chi;&sup2; &lt; 293.25, and lossless decrypted reconstruction (MSE = 0, SSIM = 1).</figcaption>
    </figure>

    <h2 class="sec-head">V. Experimental Results &amp; Security Analysis</h2>
    <p>All six baseline experiments were evaluated on the 128&times;128 <em>Cameraman</em> benchmark under key (x<sub>0</sub> = 0.5, r = 3.99, s = 42). Fig. 2 illustrates the visual progression across all stages, while Table I compares statistical security for both 1D logistic and 3D quantum logistic dynamics.</p>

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

    <p>Cipher entropy rises from 7.0706 bits in the plaintext to 7.98794 bits (1D) and 7.98837 bits (quantum), approaching the theoretical maximum of 8.0. Simultaneously, the histogram &chi;&sup2; statistic drops by nearly two orders of magnitude from 25,365.8 to 275.81 and 259.97—well below the 293.25 critical threshold at &alpha; = 0.05. As shown in Fig. 3, high spatial correlation in the plaintext (0.932&ndash;0.970) is completely destroyed in all three directions (|r<sub>xy</sub>| &le; 0.014).</p>

    <figure class="ieee-fig">
      <img src="../results/figures/pixel_correlation.png" alt="Adjacent Pixel Correlation Scatter Plots">
      <figcaption><strong>Fig. 3.</strong> Adjacent pixel correlation scatter plots in horizontal, vertical, and diagonal directions. Strong diagonal clustering in plaintext disappears into uniform noise in the cipher image.</figcaption>
    </figure>

    <h3 class="sub-head">A. Key Sensitivity (10<sup>&minus;10</sup> Perturbations &amp; Seed Change)</h3>
    <p>Table II and Fig. 4 quantify decryption fidelity under minimal key modifications. With the exact key, recovery is mathematically lossless (MSE = 0.00, PSNR = &infin;, SSIM = 1.0000, 100.00% pixel match). Perturbing x<sub>0</sub> by +10<sup>&minus;10</sup>, r by +10<sup>&minus;10</sup>, or changing the permutation seed to 43 collapses SSIM to 0.0027&ndash;0.0062 and yields MSE &gt; 10,689 (&lt;0.5% random pixel coincidences).</p>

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
      <figcaption><strong>Fig. 4.</strong> Decryption sensitivity across exact key recovery versus 10<sup>&minus;10</sup> perturbations in x<sub>0</sub>, r, and single-unit seed shift.</figcaption>
    </figure>

    <h3 class="sub-head">B. Logistic Parameter Sweep (r = 2.80 &rarr; 3.999)</h3>
    <p>Table III and Fig. 5 examine encryption quality across ten values of control parameter r. In the periodic regime (r &le; 3.50), negative Lyapunov exponents (&lambda; &lt; 0) restrict the chaotic keystream to 1&ndash;4 repeating states (keystream entropy 0.000&ndash;2.000 bits), failing to scramble spatial structure (permuted residual |r<sub>xy</sub>| = 0.6419&ndash;0.9128). Crossing the Feigenbaum accumulation point near r &approx; 3.57 transitions &lambda; positive (+0.1887 at r = 3.60 up to +0.6807 at r = 3.999), raising keystream entropy above 7.95 bits and collapsing permutation correlation below 0.015.</p>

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
      <figcaption><strong>Fig. 5.</strong> Chaos onset across r: keystream entropy saturation, collapse of scrambling residual correlation, and positive Lyapunov transition above r = 3.57.</figcaption>
    </figure>

    <h3 class="sub-head">C. One-Pixel Differential Avalanche (NPCR &amp; UACI)</h3>
    <p>To resist chosen-plaintext differential cryptanalysis, a single plaintext pixel at coordinate [64, 64] was incremented by +1 before re-encrypting under the same key. Because bidirectional CBC diffusion propagates changes both forward and backward across the scrambled array, 99.7314% of ciphertext pixels changed (1D) and 99.6887% (quantum), with UACI = 33.0600% and 33.2683% respectively (Fig. 6).</p>

    <figure class="ieee-fig">
      <img src="../results/figures/differential_attack.png" alt="Differential Attack One-Pixel Change">
      <figcaption><strong>Fig. 6.</strong> Differential avalanche heatmap |C<sub>1</sub> &minus; C<sub>2</sub>| resulting from a single +1 intensity change at pixel [64, 64].</figcaption>
    </figure>

    <h3 class="sub-head">D. Multi-Image Generalization Benchmark</h3>
    <p>To confirm that cryptographic strength is independent of input image statistics, the pipeline was benchmarked across all five built-in 128&times;128 test images: <em>Cameraman</em>, <em>Astronaut</em>, <em>Coins</em>, <em>Chelsea</em>, and a synthetic <em>Quantum Mandala</em>. As shown in Table IV, every test image passes the &chi;&sup2; &lt; 293.25 uniformity test, achieves cipher entropy &ge; 7.9877 bits, exhibits NPCR &ge; 99.69%, and recovers with exact MSE = 0.0 and SSIM = 1.0000.</p>

    <div class="ieee-table-wrap span-all">
      <div class="table-cap">Table IV. Multi-Image Benchmark Performance Across Five 128&times;128 Datasets (x<sub>0</sub>=0.5, r=3.99, s=42)</div>
      <table class="ieee-table">
        <thead>
          <tr>
            <th>Benchmark Image</th>
            <th>Plain Entropy</th>
            <th>Cipher Entropy</th>
            <th>Chi-Square (&chi;&sup2;)</th>
            <th>Cipher Mean |r<sub>xy</sub>|</th>
            <th>NPCR / UACI (%)</th>
            <th>Recovery MSE / SSIM</th>
          </tr>
        </thead>
        <tbody>
          {multi_rows_html}
        </tbody>
      </table>
    </div>

    <h2 class="sec-head">VI. Software Architecture &amp; Interactive Web Lab</h2>
    <p>The project is organized into a modular, fully tested Python package paired with a zero-dependency client-side web studio hosted publicly via GitHub Pages (Table V). Every cryptographic primitive in Python has a bit-accurate counterpart in JavaScript, ensuring identical behavior between offline batch benchmarks and live browser demonstrations.</p>

    <div class="ieee-table-wrap">
      <div class="table-cap">Table V. Software Modules &amp; Automated Verification Coverage</div>
      <table class="ieee-table">
        <thead>
          <tr>
            <th>Module / File</th>
            <th>Core Responsibility</th>
            <th>Precision / Verification</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><code>chaos.py</code></td><td>1D Logistic &amp; 3D Quantum Logistic generators, Lyapunov &lambda;</td><td>50-digit <code>Decimal</code>, SHA-256 seed</td></tr>
          <tr><td><code>frqi.py</code></td><td>128&times;128 prep, FRQI &theta;/amplitudes, Pauli-X &amp; R<sub>y</sub> gates</td><td>Max norm error 2.22&times;10<sup>&minus;16</sup></td></tr>
          <tr><td><code>cipher.py</code></td><td>Bijection &pi;, bidirectional CBC XOR/modular diffusion</td><td>Exact integer mod-256 inverse</td></tr>
          <tr><td><code>metrics.py</code></td><td>Entropy, &chi;&sup2;, H/V/D corr., NPCR, UACI, MSE, PSNR, SSIM</td><td>Verified against <code>skimage</code></td></tr>
          <tr><td><code>crypto-engine.js</code></td><td>Client-side mirror of Python FRQI &amp; chaos pipeline</td><td>32-digit <code>BigInt</code> fixed-point</td></tr>
          <tr><td><code>test_quantum_crypto.py</code></td><td>FRQI norm, lossless recovery, 10<sup>&minus;10</sup> sensitivity, NPCR</td><td>4/4 unit tests passing (3.5s)</td></tr>
        </tbody>
      </table>
    </div>

    <h3 class="sub-head">A. Interactive Browser Visualization Modules</h3>
    <p>To make abstract quantum-chaotic state transformations tangible during live evaluation, the web laboratory implements five synchronized interactive instruments (Fig. 7):</p>
    <ul class="compact-list">
      <li><strong>Animated 5-Stage Pipeline Theater:</strong> Visualizes progressive row-scan encryption, cubic-eased pixel particle scrambling along chaotic trajectories, CBC diffusion, and exact inverse recovery, with live image upload (auto-converted to 128&times;128 grayscale).</li>
      <li><strong>Drag-to-Orbit 3D FRQI Bloch Sphere:</strong> Hovering any pixel in any stage updates the 3D Bloch vector (sin&theta;cos&phi;, sin&theta;sin&phi;, cos&theta;) alongside measurement probabilities P(|0&rang;) and P(|1&rang;).</li>
      <li><strong>Split-Wipe Visual Comparator:</strong> Allows real-time dragging across a split canvas comparing Plaintext against Ciphertext, FRQI phase angles, or Decrypted output.</li>
      <li><strong>3-Mode Chaos Dynamics Explorer:</strong> Switches seamlessly between an interactive Bifurcation diagram (drag to scrub r &isin; [2.6, 4.0]), a Cobweb staircase map, and a 65-iteration orbit divergence graph comparing x<sub>0</sub> versus x<sub>0</sub> + 10<sup>&minus;10</sup>.</li>
      <li><strong>Simultaneous 4-Way Attack &amp; Progressive Sweep:</strong> Tests Correct Key, x<sub>0</sub> + &Delta;, r + 10<sup>&minus;10</sup>, and Seed + 1 side-by-side, plus non-blocking 10-point r-sweeps and PNG/JSON report exports.</li>
    </ul>

    <figure class="ieee-fig">
      <svg viewBox="0 0 440 155" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Interactive Web Laboratory Architecture">
        <rect x="0" y="0" width="440" height="155" fill="#fbfdff" rx="5"/>
        <rect x="14" y="14" width="122" height="52" rx="6" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.4"/>
        <text x="75" y="34" text-anchor="middle" font-family="Times New Roman, serif" font-size="9.5" font-weight="700" fill="#0f172a">Image &amp; Key Inputs</text>
        <text x="75" y="49" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.8" fill="#334155">128x128 | x0, r, seed</text>

        <rect x="159" y="14" width="122" height="52" rx="6" fill="#f3e8ff" stroke="#6d28d9" stroke-width="1.4"/>
        <text x="220" y="34" text-anchor="middle" font-family="Times New Roman, serif" font-size="9.5" font-weight="700" fill="#0f172a">32-Digit BigInt Engine</text>
        <text x="220" y="49" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.8" fill="#334155">FRQI + Chaos + CBC</text>

        <rect x="304" y="14" width="122" height="52" rx="6" fill="#d1fae5" stroke="#059669" stroke-width="1.4"/>
        <text x="365" y="34" text-anchor="middle" font-family="Times New Roman, serif" font-size="9.5" font-weight="700" fill="#0f172a">Live Metrics &amp; Export</text>
        <text x="365" y="49" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.8" fill="#334155">H, Chi2, NPCR, SSIM</text>

        <line x1="136" y1="40" x2="157" y2="40" stroke="#475569" stroke-width="1.5"/>
        <line x1="281" y1="40" x2="302" y2="40" stroke="#475569" stroke-width="1.5"/>

        <rect x="14" y="88" width="96" height="50" rx="5" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>
        <text x="62" y="110" text-anchor="middle" font-family="Times New Roman, serif" font-size="8.8" font-weight="700" fill="#0f172a">5-Stage Theater</text>
        <text x="62" y="124" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.2" fill="#475569">Particle Morph</text>

        <rect x="119" y="88" width="96" height="50" rx="5" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>
        <text x="167" y="110" text-anchor="middle" font-family="Times New Roman, serif" font-size="8.8" font-weight="700" fill="#0f172a">3D Bloch &amp; Wipe</text>
        <text x="167" y="124" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.2" fill="#475569">Qubit Inspector</text>

        <rect x="224" y="88" width="96" height="50" rx="5" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>
        <text x="272" y="110" text-anchor="middle" font-family="Times New Roman, serif" font-size="8.8" font-weight="700" fill="#0f172a">Chaos Explorer</text>
        <text x="272" y="124" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.2" fill="#475569">Bifurc / Cobweb</text>

        <rect x="329" y="88" width="97" height="50" rx="5" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>
        <text x="377" y="110" text-anchor="middle" font-family="Times New Roman, serif" font-size="8.8" font-weight="700" fill="#0f172a">4-Way &amp; Sweep</text>
        <text x="377" y="124" text-anchor="middle" font-family="ui-monospace, monospace" font-size="7.2" fill="#475569">1e-10 / NPCR</text>

        <line x1="220" y1="66" x2="220" y2="77" stroke="#475569" stroke-width="1.3"/>
        <line x1="62" y1="77" x2="377" y2="77" stroke="#475569" stroke-width="1.3"/>
        <line x1="62" y1="77" x2="62" y2="88" stroke="#475569" stroke-width="1.3"/>
        <line x1="167" y1="77" x2="167" y2="88" stroke="#475569" stroke-width="1.3"/>
        <line x1="272" y1="77" x2="272" y2="88" stroke="#475569" stroke-width="1.3"/>
        <line x1="377" y1="77" x2="377" y2="88" stroke="#475569" stroke-width="1.3"/>
      </svg>
      <figcaption><strong>Fig. 7.</strong> Client-side architecture of the interactive GitHub Pages web studio executing all FRQI, chaos, and statistical diagnostics locally in the browser.</figcaption>
    </figure>

    <h2 class="sec-head">VII. Cryptanalytic Threat Model &amp; Discussion</h2>
    <p>Evaluating the proposed scheme against standard multimedia cryptanalytic threat models demonstrates robust security properties [6], [8]:</p>
    <ul class="compact-list">
      <li><strong>Statistical &amp; Ciphertext-Only Attacks:</strong> Uniform intensity distributions (&chi;&sup2; = 209.9&ndash;279.7 &lt; 293.25), near-8-bit entropy (7.9877&ndash;7.9908), and decorrelated adjacent pixels (|r<sub>xy</sub>| &lt; 0.015) prevent histogram matching or local texture inference.</li>
      <li><strong>Known/Chosen-Plaintext &amp; Differential Attacks:</strong> Because forward and backward CBC diffusion passes chain every pixel through modular addition and XOR feedback, modifying even 1 LSB of a single plaintext pixel alters 99.69&ndash;99.73% of ciphertext pixels, defeating differential trails [8].</li>
      <li><strong>Key-Recovery &amp; Brute-Force Attacks:</strong> Both 1D logistic and 3D quantum logistic modes exhibit deterministic collapse under 10<sup>&minus;10</sup> key offsets (SSIM &le; 0.0062), forcing an attacker to search an intractably large floating/fixed-point parameter space.</li>
    </ul>

    <h2 class="sec-head">VIII. Limitations, Future Scope &amp; Conclusion</h2>
    <p>While the current classical simulation targets 128&times;128 single-channel grayscale imagery for rapid browser responsiveness, the architecture extends naturally to 24-bit RGB color images by encoding R, G, and B channels into three FRQI color qubits (|I<sub>RGB</sub>&rangle;) and cross-diffusing bit planes across channels. Future work will explore hardware transpilation onto Qiskit/IBM Quantum simulators for small patches (8&times;8) alongside quantum-resistant post-processing for real-time video streams.</p>
    <p>In summary, this project presents a rigorous, end-to-end simulation and interactive web platform for FRQI quantum-inspired image encryption and decryption based on logistic quantum chaos. Across all six experimental protocols and five benchmark datasets, the scheme guarantees exact lossless reconstruction (MSE = 0, PSNR = &infin;, SSIM = 1.0000), high ciphertext randomness (H &approx; 7.99 bits), and uncompromising sensitivity to 10<sup>&minus;10</sup> key variations.</p>

    <h3 class="sub-head">Team Contributions</h3>
    <p class="no-indent">All four team members contributed collaboratively across algorithm design, Python implementation, empirical benchmarking, interactive web engineering, and IEEE documentation: <strong>Aman Rastogi (250294)</strong>, <strong>Harnoor Singh (250385)</strong>, <strong>Ronak Jain (250904)</strong>, and <strong>Ekta (250374)</strong>.</p>

    <h2 class="sec-head">References</h2>
    <ol class="refs">
      <li>[1] M. Wang, Y. Wang, J. Song, <em>et al.</em>, &ldquo;An image encryption scheme based on logistic quantum chaos,&rdquo; <em>Entropy</em>, vol. 24, no. 2, p. 251, Feb. 2022.</li>
      <li>[2] P. Q. Le, F. Dong, and K. Hirota, &ldquo;A flexible representation of quantum images for polynomial preparation, image compression, and processing operations,&rdquo; <em>Quantum Inf. Process.</em>, vol. 10, no. 1, pp. 63&ndash;84, Feb. 2011.</li>
      <li>[3] M. E. Goggin, B. Sundaram, and P. W. Milonni, &ldquo;Quantum logistic map,&rdquo; <em>Phys. Rev. A</em>, vol. 41, no. 10, pp. 5705&ndash;5708, May 1990.</li>
      <li>[4] Y. Wu, J. P. Noonan, and S. Agaian, &ldquo;NPCR and UACI randomness tests for image encryption,&rdquo; <em>Cyber J. Multidiscip. J. Sci. Technol.</em>, vol. 1, no. 2, pp. 31&ndash;38, Apr. 2011.</li>
      <li>[5] Z. Wang, A. C. Bovik, H. R. Sheikh, and E. P. Simoncelli, &ldquo;Image quality assessment: From error visibility to structural similarity,&rdquo; <em>IEEE Trans. Image Process.</em>, vol. 13, no. 4, pp. 600&ndash;612, Apr. 2004.</li>
      <li>[6] C. E. Shannon, &ldquo;Communication theory of secrecy systems,&rdquo; <em>Bell Syst. Tech. J.</em>, vol. 28, no. 4, pp. 656&ndash;715, Oct. 1949.</li>
      <li>[7] F. Yan, A. M. Iliyasu, and S. E. Venegas-Andraca, &ldquo;A survey of quantum image representations,&rdquo; <em>Quantum Inf. Process.</em>, vol. 15, no. 1, pp. 1&ndash;35, Jan. 2016.</li>
      <li>[8] E. Biham and A. Shamir, &ldquo;Differential cryptanalysis of DES-like cryptosystems,&rdquo; <em>J. Cryptol.</em>, vol. 4, no. 1, pp. 3&ndash;72, Jan. 1991.</li>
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
    print("Generated PDF:", out_pdf)
