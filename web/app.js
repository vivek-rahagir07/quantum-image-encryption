(function () {
  "use strict";

  const QC = window.QuantumCrypto;
  const W = QC.IMG_W;
  const H = QC.IMG_H;
  const N = QC.N_PIXELS;

  let currentPlain = new Uint8Array(N);
  let lastEnc = null;
  let lastDec = null;
  let lastDiff = null;
  let lastSweep = null;
  let inspectedIdx = 64 * W + 64;
  let blochSpinAngle = 0.4;
  let blochPitch = 0.35;
  let isDraggingBloch = false;
  let isDraggingWipe = false;
  let isDraggingChaos = false;
  let dragLastX = 0;
  let dragLastY = 0;
  let circuitPhase = 0;
  let activeStageIdx = -1;
  let chaosView = "bifurcation";
  let motionPaused = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let activeAnimToken = 0;
  let sweepToken = 0;
  let bifurcationBitmap = null;

  const els = {
    bgCanvas: document.getElementById("quantum-bg-canvas"),
    circuitCanvas: document.getElementById("circuit-canvas"),
    motionBtn: document.getElementById("motion-toggle-btn"),
    sampleSelect: document.getElementById("sample-select"),
    imageUpload: document.getElementById("image-upload"),
    chaosMode: document.getElementById("chaos-mode"),
    keyX0: document.getElementById("key-x0"),
    keyR: document.getElementById("key-r"),
    keySeed: document.getElementById("key-seed"),
    runAnimBtn: document.getElementById("run-animated-btn"),
    runInstantBtn: document.getElementById("run-instant-btn"),
    resetKeyBtn: document.getElementById("reset-key-btn"),
    exportJsonBtn: document.getElementById("export-json-btn"),
    dlCipherBtn: document.getElementById("dl-cipher-btn"),
    dlDecryptedBtn: document.getElementById("dl-decrypted-btn"),
    speedSlider: document.getElementById("anim-speed"),
    speedReadout: document.getElementById("speed-readout"),
    statusPill: document.getElementById("engine-status"),
    stageLabel: document.getElementById("pipeline-stage-label"),
    progress: document.getElementById("pipeline-progress"),
    cPlain: document.getElementById("canvas-plain"),
    cFrqi: document.getElementById("canvas-frqi"),
    cPerm: document.getElementById("canvas-permuted"),
    cCipher: document.getElementById("canvas-cipher"),
    cDecrypted: document.getElementById("canvas-decrypted"),
    cipherQuickStat: document.getElementById("cipher-quick-stat"),
    decryptQuickStat: document.getElementById("decrypt-quick-stat"),
    blochCanvas: document.getElementById("bloch-canvas"),
    wipeCanvas: document.getElementById("wipe-canvas"),
    wipeMode: document.getElementById("wipe-mode"),
    wipeSlider: document.getElementById("wipe-slider"),
    wipePct: document.getElementById("wipe-pct"),
    chaosCanvas: document.getElementById("chaos-canvas"),
    chaosBadge: document.getElementById("chaos-lyapunov-badge"),
    chaosDesc: document.getElementById("chaos-view-desc"),
    inspCoord: document.getElementById("inspector-coord"),
    ketFormula: document.getElementById("ket-formula"),
    inspPlain: document.getElementById("insp-plain"),
    inspTheta: document.getElementById("insp-theta"),
    inspProbs: document.getElementById("insp-probs"),
    inspCipher: document.getElementById("insp-cipher"),
    barP0: document.getElementById("bar-p0"),
    barP1: document.getElementById("bar-p1"),
    customDeltaSelect: document.getElementById("custom-delta-select"),
    rerunSensBtn: document.getElementById("rerun-sens-btn"),
    sensCA: document.getElementById("sens-c-a"),
    sensCB: document.getElementById("sens-c-b"),
    sensCC: document.getElementById("sens-c-c"),
    sensCD: document.getElementById("sens-c-d"),
    metA: document.getElementById("met-a"),
    metB: document.getElementById("met-b"),
    metC: document.getElementById("met-c"),
    metD: document.getElementById("met-d"),
    titleB: document.getElementById("title-b"),
    titleD: document.getElementById("title-d"),
    diffC1: document.getElementById("diff-c1"),
    diffC2: document.getElementById("diff-c2"),
    diffC2Title: document.getElementById("diff-c2-title"),
    diffMap: document.getElementById("diff-map"),
    kpiNpcr: document.getElementById("kpi-npcr"),
    kpiUaci: document.getElementById("kpi-uaci"),
    kpiChanged: document.getElementById("kpi-changed"),
    flipPixelBtn: document.getElementById("flip-pixel-btn"),
    flipRandBtn: document.getElementById("flip-random-btn"),
    runSweepBtn: document.getElementById("run-sweep-btn"),
    sweepCanvas: document.getElementById("sweep-chart-canvas"),
    sweepThumbs: document.getElementById("sweep-thumbs"),
    histCanvas: document.getElementById("hist-canvas"),
    histChiBadge: document.getElementById("hist-chi-badge"),
    corrCanvas: document.getElementById("corr-canvas"),
    corrDirSelect: document.getElementById("corr-dir-select"),
    resultsTbody: document.getElementById("results-tbody"),
  };

  const C = {
    bg: "#ffffff",
    surface: "#f8fafc",
    text: "#0f172a",
    muted: "#64748b",
    border: "#e2e8f0",
    grid: "rgba(15,23,42,0.09)",
    cyan: "#0284c7",
    violet: "#6d28d9",
    emerald: "#059669",
    amber: "#d97706",
    rose: "#e11d48",
  };

  function sanitizeKeyInputs() {
    let x0Num = parseFloat(els.keyX0.value);
    if (!Number.isFinite(x0Num) || x0Num <= 0 || x0Num >= 1) {
      els.keyX0.value = "0.5";
    }
    let rNum = parseFloat(els.keyR.value);
    if (!Number.isFinite(rNum) || rNum < 2.0 || rNum > 4.0) {
      els.keyR.value = "3.99";
    }
    const seedNum = parseInt(els.keySeed.value, 10);
    if (!Number.isFinite(seedNum)) {
      els.keySeed.value = "42";
    }
  }

  function getKey() {
    sanitizeKeyInputs();
    return {
      x0: els.keyX0.value.trim() || "0.5",
      r: els.keyR.value.trim() || "3.99",
      seed: parseInt(els.keySeed.value, 10) || 42,
      mode: els.chaosMode.value,
      beta: 4.5,
      burnIn: 220,
    };
  }

  function genActiveSeq(length, x0Str, rStr, burnIn, mode) {
    if (mode === "quantum_logistic") {
      return QC.generateQuantumLogisticSequence(length, x0Str, rStr, 4.5, burnIn);
    }
    return QC.generateLogisticSequence(length, x0Str, rStr, burnIn);
  }

  function phaseColor(tNorm) {
    const a = tNorm * Math.PI * 2;
    const r = Math.round(128 + 110 * Math.cos(a + 0.5));
    const g = Math.round(120 + 95 * Math.sin(a * 0.8 + 1.1));
    const b = Math.round(150 + 100 * Math.sin(a + 2.2));
    return [
      Math.max(0, Math.min(255, r)),
      Math.max(0, Math.min(255, g)),
      Math.max(0, Math.min(255, b)),
    ];
  }

  function drawGrayscale(canvas, bytes) {
    const ctx = canvas.getContext("2d");
    const imgData = ctx.createImageData(W, H);
    const d = imgData.data;
    for (let i = 0; i < N; i++) {
      const v = bytes[i];
      const o = i * 4;
      d[o] = v;
      d[o + 1] = v;
      d[o + 2] = v;
      d[o + 3] = 255;
    }
    ctx.putImageData(imgData, 0, 0);
  }

  function drawFRQITheta(canvas, thetaArr) {
    const ctx = canvas.getContext("2d");
    const imgData = ctx.createImageData(W, H);
    const d = imgData.data;
    for (let i = 0; i < N; i++) {
      const [r, g, b] = phaseColor(thetaArr[i] / Math.PI);
      const o = i * 4;
      d[o] = r;
      d[o + 1] = g;
      d[o + 2] = b;
      d[o + 3] = 255;
    }
    ctx.putImageData(imgData, 0, 0);
  }

  function drawHeatmap(canvas, diffBytes) {
    const ctx = canvas.getContext("2d");
    const imgData = ctx.createImageData(W, H);
    const d = imgData.data;
    for (let i = 0; i < N; i++) {
      const v = diffBytes[i] / 255;
      const r = Math.round(Math.min(255, v * 2.2 * 255));
      const g = Math.round(Math.min(255, Math.max(0, (v - 0.35) * 1.9 * 255)));
      const b = Math.round(Math.min(255, Math.sin(v * Math.PI) * 160));
      const o = i * 4;
      d[o] = r;
      d[o + 1] = g;
      d[o + 2] = b;
      d[o + 3] = 255;
    }
    ctx.putImageData(imgData, 0, 0);
  }

  function setStageState(activeIndex, doneCount) {
    activeStageIdx = activeIndex;
    document.querySelectorAll(".stage-card").forEach((card, idx) => {
      card.classList.toggle("is-active", idx === activeIndex);
      card.classList.toggle("is-done", idx < doneCount && idx !== activeIndex);
    });
  }

  function animateRows(canvas, drawFullFn, durationMs, token) {
    return new Promise((resolve) => {
      if (motionPaused) {
        drawFullFn(canvas);
        resolve();
        return;
      }
      const ctx = canvas.getContext("2d");
      const off = document.createElement("canvas");
      off.width = W;
      off.height = H;
      drawFullFn(off);
      ctx.fillStyle = "#f1f5f9";
      ctx.fillRect(0, 0, W, H);

      const start = performance.now();
      function frame(now) {
        if (token !== activeAnimToken) return resolve();
        const t = Math.min(1, (now - start) / durationMs);
        const rows = Math.max(1, Math.floor(t * H));
        ctx.drawImage(off, 0, 0, W, rows, 0, 0, W, rows);
        if (t < 1) {
          ctx.fillStyle = "rgba(2, 132, 199, 0.85)";
          ctx.fillRect(0, Math.min(H - 1, rows), W, 2);
          requestAnimationFrame(frame);
        } else {
          ctx.drawImage(off, 0, 0);
          resolve();
        }
      }
      requestAnimationFrame(frame);
    });
  }

  function animateScrambleMorph(canvas, srcBytes, perm, durationMs, token) {
    return new Promise((resolve) => {
      if (motionPaused) {
        const permuted = new Uint8Array(N);
        for (let i = 0; i < N; i++) permuted[i] = srcBytes[perm[i]];
        drawGrayscale(canvas, permuted);
        resolve();
        return;
      }
      const ctx = canvas.getContext("2d");
      const inv = new Int32Array(N);
      for (let i = 0; i < N; i++) inv[perm[i]] = i;

      const particles = [];
      for (let r = 0; r < H; r += 4) {
        for (let c = 0; c < W; c += 4) {
          const srcIdx = r * W + c;
          const dstIdx = inv[srcIdx];
          particles.push({
            sx: c,
            sy: r,
            dx: dstIdx % W,
            dy: Math.floor(dstIdx / W),
            v: srcBytes[srcIdx],
            arc: ((srcIdx * 17) % 21) - 10,
          });
        }
      }

      const start = performance.now();
      function frame(now) {
        if (token !== activeAnimToken) return resolve();
        const rawT = Math.min(1, (now - start) / durationMs);
        const t = 1 - Math.pow(1 - rawT, 3);

        if (rawT < 0.88) {
          ctx.fillStyle = "rgba(241, 245, 249, 0.5)";
          ctx.fillRect(0, 0, W, H);
          const arch = Math.sin(t * Math.PI);
          for (let i = 0; i < particles.length; i++) {
            const p = particles[i];
            const x = p.sx + (p.dx - p.sx) * t + p.arc * arch;
            const y = p.sy + (p.dy - p.sy) * t - p.arc * arch * 0.6;
            const g = p.v;
            ctx.fillStyle = `rgb(${Math.max(0, g - 25)}, ${g}, ${Math.min(255, g + 45)})`;
            ctx.fillRect(x, y, 2.5, 2.5);
          }
          requestAnimationFrame(frame);
        } else {
          const permuted = new Uint8Array(N);
          for (let i = 0; i < N; i++) permuted[i] = srcBytes[perm[i]];
          drawGrayscale(canvas, permuted);
          resolve();
        }
      }
      requestAnimationFrame(frame);
    });
  }

  function renderQuantumCircuit() {
    const canvas = els.circuitCanvas;
    const ctx = canvas.getContext("2d");
    const cw = canvas.width;
    const ch = canvas.height;

    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    const wires = [
      { y: 28, label: "|pos⟩⊗14" },
      { y: 58, label: "|color⟩" },
      { y: 88, label: "|chaos⟩" },
    ];

    ctx.strokeStyle = C.border;
    ctx.lineWidth = 2;
    wires.forEach((w) => {
      ctx.beginPath();
      ctx.moveTo(86, w.y);
      ctx.lineTo(cw - 24, w.y);
      ctx.stroke();

      ctx.fillStyle = C.muted;
      ctx.font = "700 11.5px ui-monospace, monospace";
      ctx.textAlign = "right";
      ctx.fillText(w.label, 76, w.y + 4);
    });

    const gates = [
      { x: 140, wire: 0, w: 66, h: 26, text: "H⊗14", color: C.cyan, stage: 1 },
      { x: 285, wire: 1, w: 92, h: 28, text: "C-Ry(θᵢ)", color: C.violet, ctrl: 0, stage: 1 },
      { x: 455, wire: 1, w: 94, h: 28, text: "X(hᵢ)·Ry(φ)", color: C.violet, ctrl: 2, stage: 1 },
      { x: 630, wire: 0, w: 92, h: 26, text: "π(x₀,r,s)", color: C.amber, ctrl: 2, stage: 2 },
      { x: 805, wire: 1, w: 106, h: 28, text: "⊕ CBC Diff", color: C.emerald, ctrl: 2, stage: 3 },
      { x: 970, wire: 1, w: 90, h: 28, text: "U⁻¹ Decrypt", color: C.cyan, stage: 4 },
    ];

    if (!motionPaused) {
      const pulseX = 95 + ((circuitPhase * 210) % (cw - 130));
      wires.forEach((w) => {
        const grad = ctx.createRadialGradient(pulseX, w.y, 1, pulseX, w.y, 18);
        grad.addColorStop(0, "rgba(2, 132, 199, 0.55)");
        grad.addColorStop(1, "transparent");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(pulseX, w.y, 18, 0, Math.PI * 2);
        ctx.fill();
      });
    }

    gates.forEach((g) => {
      const gy = wires[g.wire].y;
      const hi = activeStageIdx === g.stage;
      if (g.ctrl !== undefined) {
        const cy = wires[g.ctrl].y;
        ctx.strokeStyle = g.color;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(g.x, cy);
        ctx.lineTo(g.x, gy);
        ctx.stroke();

        ctx.fillStyle = g.color;
        ctx.beginPath();
        ctx.arc(g.x, cy, 4, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.fillStyle = hi ? g.color : C.bg;
      ctx.strokeStyle = g.color;
      ctx.lineWidth = hi ? 2.2 : 1.6;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(g.x - g.w / 2, gy - g.h / 2, g.w, g.h, 7);
      else ctx.rect(g.x - g.w / 2, gy - g.h / 2, g.w, g.h);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = hi ? "#ffffff" : C.text;
      ctx.font = "700 11px ui-monospace, monospace";
      ctx.textAlign = "center";
      ctx.fillText(g.text, g.x, gy + 4);
    });
  }

  function updateInspector(idx) {
    inspectedIdx = Math.max(0, Math.min(N - 1, idx));
    const row = Math.floor(inspectedIdx / W);
    const col = inspectedIdx % W;
    const pVal = currentPlain[inspectedIdx];
    const theta = (Math.PI * pVal) / 255;
    const a = Math.cos(theta * 0.5);
    const b = Math.sin(theta * 0.5);
    const p0 = a * a * 100;
    const p1 = b * b * 100;
    const cVal = lastEnc ? lastEnc.cipher[inspectedIdx] : 0;

    els.inspCoord.textContent = `Pixel (${row}, ${col})`;
    els.ketFormula.textContent = `|ψ⟩ = ${a.toFixed(3)}|0⟩ + ${b.toFixed(3)}|1⟩`;
    els.inspPlain.textContent = `${pVal} / 255`;
    els.inspTheta.textContent = `${theta.toFixed(4)} rad`;
    els.inspProbs.textContent = `${p0.toFixed(1)}% / ${p1.toFixed(1)}%`;
    els.inspCipher.textContent = `${cVal}`;
    els.barP0.style.width = `${p0}%`;
    els.barP1.style.width = `${p1}%`;
    renderBlochSphere(theta);
  }

  function renderBlochSphere(theta) {
    const canvas = els.blochCanvas;
    const ctx = canvas.getContext("2d");
    const cw = canvas.width;
    const ch = canvas.height;
    const cx = cw / 2;
    const cy = ch / 2;
    const R = Math.min(cw, ch) * 0.35;

    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    ctx.strokeStyle = C.border;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, Math.PI * 2);
    ctx.stroke();

    const tilt = Math.sin(blochPitch) * 0.42;
    ctx.strokeStyle = C.grid;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.ellipse(cx, cy, R, Math.max(8, Math.abs(R * tilt)), 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(cx, cy, Math.max(8, Math.abs(R * Math.sin(blochSpinAngle) * 0.65)), R, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.strokeStyle = C.grid;
    ctx.beginPath();
    ctx.moveTo(cx, cy - R - 10);
    ctx.lineTo(cx, cy + R + 10);
    ctx.stroke();

    ctx.fillStyle = C.muted;
    ctx.font = "700 11px ui-monospace, monospace";
    ctx.textAlign = "center";
    ctx.fillText("|0⟩", cx, cy - R - 13);
    ctx.fillText("|1⟩", cx, cy + R + 19);

    const sx = Math.sin(theta) * Math.cos(blochSpinAngle);
    const sy = Math.sin(theta) * Math.sin(blochSpinAngle);
    const sz = Math.cos(theta);
    const px = cx + sx * R;
    const py = cy - sz * R + sy * R * tilt;

    ctx.strokeStyle = C.violet;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(cx, cy, R * 0.36, -Math.PI / 2, -Math.PI / 2 + theta * 0.99);
    ctx.stroke();

    ctx.strokeStyle = C.cyan;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(px, py);
    ctx.stroke();

    ctx.fillStyle = C.cyan;
    ctx.beginPath();
    ctx.arc(px, py, 5.5, 0, Math.PI * 2);
    ctx.fill();
  }

  function renderWipeComparator() {
    if (!lastEnc || !lastDec) return;
    const canvas = els.wipeCanvas;
    const ctx = canvas.getContext("2d");
    const pct = (parseFloat(els.wipeSlider.value) || 50) / 100;
    els.wipePct.textContent = `${Math.round(pct * 100)}%`;

    const leftOff = document.createElement("canvas");
    const rightOff = document.createElement("canvas");
    leftOff.width = rightOff.width = W;
    leftOff.height = rightOff.height = H;

    drawGrayscale(leftOff, currentPlain);
    const mode = els.wipeMode.value;
    if (mode === "plain_cipher") drawGrayscale(rightOff, lastEnc.cipher);
    else if (mode === "plain_decrypted") drawGrayscale(rightOff, lastDec.decrypted);
    else drawFRQITheta(rightOff, lastEnc.frqiRotatedTheta);

    const splitX = Math.round(pct * canvas.width);
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (splitX > 0) ctx.drawImage(leftOff, 0, 0, W * pct, H, 0, 0, splitX, canvas.height);
    if (splitX < canvas.width) ctx.drawImage(rightOff, W * pct, 0, W * (1 - pct), H, splitX, 0, canvas.width - splitX, canvas.height);

    ctx.strokeStyle = C.cyan;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(splitX, 0);
    ctx.lineTo(splitX, canvas.height);
    ctx.stroke();
  }

  function buildBifurcationCache(cw, ch) {
    const off = document.createElement("canvas");
    off.width = cw;
    off.height = ch;
    const ctx = off.getContext("2d");
    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    ctx.fillStyle = "rgba(2, 132, 199, 0.34)";
    const padL = 38;
    const padR = 14;
    const padT = 14;
    const padB = 24;
    const pw = cw - padL - padR;
    const ph = ch - padT - padB;

    ctx.strokeStyle = C.grid;
    ctx.strokeRect(padL, padT, pw, ph);

    for (let px = 0; px < pw; px++) {
      const r = 2.6 + (px / pw) * 1.4;
      let x = 0.5;
      for (let i = 0; i < 120; i++) x = r * x * (1 - x);
      for (let i = 0; i < 65; i++) {
        x = r * x * (1 - x);
        const py = padT + ph - x * ph;
        ctx.fillRect(padL + px, py, 1.4, 1.4);
      }
    }
    return off;
  }

  function renderChaosDiagram() {
    const canvas = els.chaosCanvas;
    const ctx = canvas.getContext("2d");
    const cw = canvas.width;
    const ch = canvas.height;
    const key = getKey();
    const rVal = Math.max(2.6, Math.min(4.0, parseFloat(key.r) || 3.99));
    const lyap = QC.computeLyapunov(rVal);
    els.chaosBadge.textContent = `λ = ${lyap >= 0 ? "+" : ""}${lyap.toFixed(3)} (${lyap > 0 ? "Chaotic" : "Periodic"})`;

    const padL = 38;
    const padR = 14;
    const padT = 14;
    const padB = 24;
    const pw = cw - padL - padR;
    const ph = ch - padT - padB;

    if (chaosView === "bifurcation") {
      els.chaosDesc.textContent = "Drag across the diagram to sweep r ∈ [2.6, 4.0] live";
      if (!bifurcationBitmap) bifurcationBitmap = buildBifurcationCache(cw, ch);
      ctx.drawImage(bifurcationBitmap, 0, 0);

      ctx.fillStyle = C.muted;
      ctx.font = "11px ui-monospace, monospace";
      ctx.textAlign = "right";
      ctx.fillText("1.0", padL - 6, padT + 8);
      ctx.fillText("0.5", padL - 6, padT + ph * 0.5 + 4);
      ctx.fillText("0.0", padL - 6, padT + ph);
      ctx.textAlign = "left";
      ctx.fillText("r = 2.6", padL, ch - 6);
      ctx.fillText("r = 3.57 (chaos onset)", padL + pw * 0.64, ch - 6);
      ctx.textAlign = "right";
      ctx.fillText("4.0", cw - padR, ch - 6);
      ctx.textAlign = "left";

      const rx = padL + ((rVal - 2.6) / 1.4) * pw;
      ctx.strokeStyle = C.rose;
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(rx, padT);
      ctx.lineTo(rx, padT + ph);
      ctx.stroke();
      ctx.setLineDash([]);

      const seq = genActiveSeq(45, key.x0, key.r, 50, key.mode);
      ctx.strokeStyle = C.violet;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      seq.forEach((v, i) => {
        const x = padL + 8 + (i / (seq.length - 1)) * (pw - 16);
        const y = padT + ph - v * ph;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
      return;
    }

    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    if (chaosView === "cobweb") {
      els.chaosDesc.textContent = `Cobweb map of xₙ₊₁ = ${rVal.toFixed(2)}·xₙ(1 − xₙ) from x₀ = ${key.x0}`;
      const size = Math.min(cw - 60, ch - 36);
      const ox = (cw - size) / 2;
      const oy = ch - 20;
      ctx.strokeStyle = C.grid;
      ctx.strokeRect(ox, oy - size, size, size);

      ctx.fillStyle = C.muted;
      ctx.font = "11px ui-monospace, monospace";
      ctx.textAlign = "right";
      ctx.fillText("1.0", ox - 6, oy - size + 8);
      ctx.fillText("0.5", ox - 6, oy - size * 0.5 + 4);
      ctx.fillText("0.0", ox - 6, oy);
      ctx.textAlign = "center";
      ctx.fillText("xₙ", ox + size / 2, ch - 5);
      ctx.textAlign = "left";

      ctx.strokeStyle = C.muted;
      ctx.lineWidth = 1.3;
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(ox, oy);
      ctx.lineTo(ox + size, oy - size);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.strokeStyle = C.cyan;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      for (let i = 0; i <= 100; i++) {
        const xv = i / 100;
        const yv = Math.min(1, rVal * xv * (1 - xv));
        const px = ox + xv * size;
        const py = oy - yv * size;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();

      let x = Math.max(0.001, Math.min(0.999, parseFloat(key.x0) || 0.5));
      ctx.strokeStyle = C.violet;
      ctx.lineWidth = 1.35;
      ctx.beginPath();
      ctx.moveTo(ox + x * size, oy);
      for (let step = 0; step < 36; step++) {
        const y = Math.min(1, Math.max(0, rVal * x * (1 - x)));
        ctx.lineTo(ox + x * size, oy - y * size);
        ctx.lineTo(ox + y * size, oy - y * size);
        x = y;
      }
      ctx.stroke();
      return;
    }

    els.chaosDesc.textContent = `Divergence between x₀ and x₀ + 10⁻¹⁰ (${key.mode === "quantum_logistic" ? "3D Quantum Logistic" : "1D Logistic"})`;
    const s1 = genActiveSeq(65, key.x0, key.r, 0, key.mode);
    const s2 = genActiveSeq(65, QC.addDecimalStrings(key.x0, "1e-10"), key.r, 0, key.mode);
    const dPad = { l: 44, r: 16, t: 24, b: 24 };
    const dPw = cw - dPad.l - dPad.r;
    const dPh = ch - dPad.t - dPad.b;
    ctx.strokeStyle = C.grid;
    ctx.strokeRect(dPad.l, dPad.t, dPw, dPh);

    ctx.fillStyle = C.muted;
    ctx.font = "11px ui-monospace, monospace";
    ctx.textAlign = "right";
    ctx.fillText("1.0", dPad.l - 6, dPad.t + 8);
    ctx.fillText("0.5", dPad.l - 6, dPad.t + dPh * 0.5 + 4);
    ctx.fillText("0.0", dPad.l - 6, dPad.t + dPh);
    ctx.textAlign = "left";
    [0, 16, 32, 48, 64].forEach((iter) => {
      const ix = dPad.l + (iter / 64) * dPw;
      ctx.fillText(String(iter), ix - 4, ch - 6);
    });

    [
      [s1, C.cyan],
      [s2, C.rose],
    ].forEach(([seq, col]) => {
      ctx.strokeStyle = col;
      ctx.lineWidth = 2;
      ctx.beginPath();
      seq.forEach((v, i) => {
        const x = dPad.l + (i / (seq.length - 1)) * dPw;
        const y = dPad.t + dPh - v * dPh;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    });

    ctx.fillStyle = C.muted;
    ctx.fillText("Blue: x₀   Red: x₀ + 10⁻¹⁰ (identical until ~iter 32, then diverged)", dPad.l + 4, 15);
  }

  function renderHistograms(plain, cipher) {
    const canvas = els.histCanvas;
    const ctx = canvas.getContext("2d");
    const cw = canvas.width;
    const ch = canvas.height;
    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    const hP = QC.histogram(plain);
    const hC = QC.histogram(cipher);
    let maxBin = (N / 256) * 2.5;
    for (let i = 0; i < 256; i++) {
      if (hP[i] > maxBin) maxBin = hP[i];
      if (hC[i] > maxBin) maxBin = hC[i];
    }

    const pad = { l: 38, r: 10, t: 22, b: 22 };
    const pw = cw - pad.l - pad.r;
    const ph = ch - pad.t - pad.b;
    ctx.strokeStyle = C.grid;
    ctx.strokeRect(pad.l, pad.t, pw, ph);

    const barW = pw / 256;
    ctx.fillStyle = "rgba(2, 132, 199, 0.36)";
    for (let i = 0; i < 256; i++) {
      const bh = (hP[i] / maxBin) * ph;
      ctx.fillRect(pad.l + i * barW, pad.t + ph - bh, Math.max(1, barW), bh);
    }

    ctx.fillStyle = "rgba(5, 150, 105, 0.45)";
    for (let i = 0; i < 256; i++) {
      const bh = (hC[i] / maxBin) * ph;
      ctx.fillRect(pad.l + i * barW, pad.t + ph - bh, Math.max(1, barW), bh);
    }

    const idealY = pad.t + ph - ((N / 256) / maxBin) * ph;
    ctx.strokeStyle = C.rose;
    ctx.lineWidth = 1.4;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(pad.l, idealY);
    ctx.lineTo(pad.l + pw, idealY);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = C.muted;
    ctx.font = "10.5px ui-monospace, monospace";
    ctx.textAlign = "right";
    ctx.fillText(String(Math.round(maxBin)), pad.l - 4, pad.t + 8);
    ctx.fillText("64", pad.l - 4, idealY + 3);
    ctx.fillText("0", pad.l - 4, pad.t + ph);
    ctx.textAlign = "center";
    [0, 64, 128, 192, 255].forEach((v) => {
      ctx.fillText(String(v), pad.l + (v / 255) * pw, ch - 6);
    });
    ctx.textAlign = "left";
    ctx.fillText("Blue: Plaintext   Green: Cipher   Dashed: Ideal Uniform (64)", pad.l, 14);
  }

  function renderCorrelationScatter(plain, cipher) {
    const canvas = els.corrCanvas;
    const ctx = canvas.getContext("2d");
    const cw = canvas.width;
    const ch = canvas.height;
    const dir = els.corrDirSelect.value;
    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    const halfW = cw / 2 - 22;
    const plotH = ch - 42;

    function plotPanel(arr, xOffset, color, title) {
      ctx.strokeStyle = C.grid;
      ctx.strokeRect(xOffset, 22, halfW, plotH);

      ctx.strokeStyle = C.grid;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(xOffset, 22 + plotH);
      ctx.lineTo(xOffset + halfW, 22);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.fillStyle = C.muted;
      ctx.font = "10.5px ui-monospace, monospace";
      ctx.textAlign = "left";
      ctx.fillText(title, xOffset, 14);
      ctx.fillText("0", xOffset - 10, 22 + plotH);
      ctx.fillText("255", xOffset - 20, 28);
      ctx.fillText("0", xOffset, ch - 5);
      ctx.textAlign = "right";
      ctx.fillText("255", xOffset + halfW, ch - 5);
      ctx.textAlign = "left";

      ctx.fillStyle = color;
      for (let i = 0; i < 1400; i++) {
        const r = (i * 7) % (H - 1);
        const c = (i * 13) % (W - 1);
        const idx1 = r * W + c;
        const idx2 = dir === "horizontal" ? idx1 + 1 : dir === "vertical" ? idx1 + W : idx1 + W + 1;
        const x = xOffset + (arr[idx1] / 255) * halfW;
        const y = 22 + plotH - (arr[idx2] / 255) * plotH;
        ctx.fillRect(x, y, 2, 2);
      }
    }

    const pCorr = QC.adjacentCorrelation(plain)[dir];
    const cCorr = QC.adjacentCorrelation(cipher)[dir];
    plotPanel(plain, 22, C.cyan, `Plaintext (${dir[0].toUpperCase()} r=${pCorr.toFixed(3)})`);
    plotPanel(cipher, cw / 2 + 12, C.emerald, `Cipher (${dir[0].toUpperCase()} r=${cCorr.toFixed(4)})`);
  }

  function runFourWaySensitivity() {
    if (!lastEnc) return;
    const base = getKey();
    const delta = els.customDeltaSelect.value;
    els.titleB.textContent = `x₀ + ${delta}`;
    els.titleD.textContent = `Seed = ${base.seed + 1}`;

    [
      { key: base, canvas: els.sensCA, met: els.metA },
      { key: { ...base, x0: QC.addDecimalStrings(base.x0, delta) }, canvas: els.sensCB, met: els.metB },
      { key: { ...base, r: QC.addDecimalStrings(base.r, "1e-10") }, canvas: els.sensCC, met: els.metC },
      { key: { ...base, seed: base.seed + 1 }, canvas: els.sensCD, met: els.metD },
    ].forEach((item) => {
      const dec = QC.decryptImage(lastEnc.cipher, item.key);
      const rec = QC.computeRecoveryMetrics(currentPlain, dec.decrypted);
      drawGrayscale(item.canvas, dec.decrypted);
      const psnrTxt = Number.isFinite(rec.psnr) ? `${rec.psnr.toFixed(1)}dB` : "∞";
      item.met.textContent = `MSE:${rec.mse.toFixed(1)} · PSNR:${psnrTxt} · SSIM:${rec.ssim.toFixed(4)}`;
    });
  }

  function runDifferentialFlip(row, col) {
    if (!lastEnc) return;
    const mod = new Uint8Array(currentPlain);
    const idx = row * W + col;
    mod[idx] = (mod[idx] + 1) & 255;
    const enc2 = QC.encryptImage(mod, getKey());
    const diff = new Uint8Array(N);
    let changed = 0;
    for (let i = 0; i < N; i++) {
      const d = Math.abs(lastEnc.cipher[i] - enc2.cipher[i]);
      diff[i] = d;
      if (d > 0) changed++;
    }
    const stats = QC.npcrUaci(lastEnc.cipher, enc2.cipher);
    lastDiff = { ...stats, changed, row, col };

    els.diffC2Title.textContent = `Cipher C₂ (+1 @ [${row},${col}])`;
    drawGrayscale(els.diffC1, lastEnc.cipher);
    drawGrayscale(els.diffC2, enc2.cipher);
    [els.diffC1, els.diffC2].forEach((cv) => {
      const ctx = cv.getContext("2d");
      ctx.strokeStyle = "#e11d48";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(Math.max(0, col - 4), Math.max(0, row - 4), 9, 9);
    });
    drawHeatmap(els.diffMap, diff);
    els.kpiNpcr.textContent = `${stats.npcr.toFixed(2)}%`;
    els.kpiUaci.textContent = `${stats.uaci.toFixed(2)}%`;
    els.kpiChanged.textContent = `${changed.toLocaleString()} / ${N.toLocaleString()}`;
    els.statusPill.textContent = `1-px flip @ (${row},${col}) · NPCR ${stats.npcr.toFixed(2)}%`;
  }

  function drawSweepChart(results, totalCount) {
    const canvas = els.sweepCanvas;
    const ctx = canvas.getContext("2d");
    const cw = canvas.width;
    const ch = canvas.height;
    ctx.fillStyle = C.surface;
    ctx.fillRect(0, 0, cw, ch);

    const pad = { l: 48, r: 24, t: 30, b: 30 };
    const pw = cw - pad.l - pad.r;
    const ph = ch - pad.t - pad.b;
    ctx.strokeStyle = C.grid;
    ctx.strokeRect(pad.l, pad.t, pw, ph);

    const yZero = pad.t + ph - (0.5 / 1.05) * ph;
    ctx.strokeStyle = C.grid;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(pad.l, yZero);
    ctx.lineTo(pad.l + pw, yZero);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = C.muted;
    ctx.font = "10.5px ui-monospace, monospace";
    ctx.textAlign = "right";
    ctx.fillText("1.0", pad.l - 6, pad.t + 10);
    ctx.fillText("0.5", pad.l - 6, yZero + 3);
    ctx.fillText("0.0", pad.l - 6, pad.t + ph);
    ctx.textAlign = "left";

    const rAll = [2.80, 3.20, 3.50, 3.60, 3.70, 3.80, 3.90, 3.95, 3.99, 3.999];
    ctx.textAlign = "center";
    rAll.forEach((rv, idx) => {
      const x = pad.l + (idx / (rAll.length - 1)) * pw;
      ctx.fillText(String(rv), x, ch - 8);
    });
    ctx.textAlign = "left";

    function drawSeries(values, minV, maxV, color, label, xLeg) {
      ctx.font = "700 11.5px ui-monospace, monospace";
      ctx.fillStyle = color;
      ctx.fillText(label, xLeg, 18);
      if (!values.length) return;

      ctx.strokeStyle = color;
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      values.forEach((v, idx) => {
        const x = pad.l + (idx / (totalCount - 1)) * pw;
        const y = pad.t + ph - ((v - minV) / (maxV - minV)) * ph;
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();

      values.forEach((v, idx) => {
        const x = pad.l + (idx / (totalCount - 1)) * pw;
        const y = pad.t + ph - ((v - minV) / (maxV - minV)) * ph;
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();
      });
    }

    drawSeries(results.map((d) => d.ksEnt / 8), 0, 1.05, C.cyan, "Keystream Entropy / 8", 52);
    drawSeries(results.map((d) => d.permCorr), 0, 1.05, C.rose, "Permuted |Corr| (ideal 0)", 255);
    drawSeries(results.map((d) => (d.lyap + 1) / 2), 0, 1.05, C.emerald, "Normalized Lyapunov (0.5 => λ=0)", 485);
  }

  async function runParameterSweep(animate = true) {
    const token = ++sweepToken;
    const rList = [2.80, 3.20, 3.50, 3.60, 3.70, 3.80, 3.90, 3.95, 3.99, 3.999];
    const base = getKey();
    const results = [];
    els.sweepThumbs.innerHTML = "";
    drawSweepChart([], rList.length);

    if (animate) {
      els.runSweepBtn.disabled = true;
    }

    for (let idx = 0; idx < rList.length; idx++) {
      if (token !== sweepToken) return;
      const rv = rList[idx];
      if (animate) {
        els.runSweepBtn.textContent = `Sweeping ${idx + 1}/${rList.length}…`;
        els.statusPill.textContent = `r-Sweep ${idx + 1}/${rList.length} (r=${rv})`;
      }

      const encR = QC.encryptImage(currentPlain, { ...base, r: String(rv) });
      const ksSeq = genActiveSeq(4096, base.x0, String(rv), 220, base.mode);
      const ksBytes = new Uint8Array(4096);
      for (let i = 0; i < 4096; i++) ksBytes[i] = Math.floor(ksSeq[i] * 1e9) & 255;
      const ksEnt = QC.informationEntropy(ksBytes);
      const permCorr = QC.adjacentCorrelation(encR.permuted).meanAbs;
      const lyap = QC.computeLyapunov(rv);
      results.push({ r: rv, lyap, ksEnt, permCorr });

      const card = document.createElement("button");
      card.type = "button";
      card.className = "sweep-thumb-card";
      card.title = `Apply r = ${rv}`;
      const c = document.createElement("canvas");
      c.width = W;
      c.height = H;
      drawGrayscale(c, encR.permuted);
      const lbl = document.createElement("div");
      lbl.textContent = `r=${rv} · λ=${lyap >= 0 ? "+" : ""}${lyap.toFixed(2)}`;
      card.append(c, lbl);
      card.addEventListener("click", () => {
        els.keyR.value = String(rv);
        runPipeline(false);
      });
      els.sweepThumbs.append(card);
      drawSweepChart(results, rList.length);

      if (animate && !motionPaused) {
        await new Promise((res) => requestAnimationFrame(res));
      }
    }

    if (token !== sweepToken) return;
    lastSweep = results;
    if (animate) {
      els.runSweepBtn.disabled = false;
      els.runSweepBtn.textContent = "▶ Run Sweep";
      els.statusPill.textContent = `r-Sweep complete (${rList.length} values)`;
    }
  }

  function updateDiagnosticsAndTable(enc, dec) {
    const pEnt = QC.informationEntropy(currentPlain);
    const cEnt = QC.informationEntropy(enc.cipher);
    const pChi = QC.chiSquareUniformity(currentPlain);
    const cChi = QC.chiSquareUniformity(enc.cipher);
    const pCorr = QC.adjacentCorrelation(currentPlain);
    const cCorr = QC.adjacentCorrelation(enc.cipher);
    const rec = QC.computeRecoveryMetrics(currentPlain, dec.decrypted);

    els.cipherQuickStat.textContent = `H = ${cEnt.toFixed(3)} · χ² = ${cChi.chiSquare.toFixed(0)}`;
    els.decryptQuickStat.textContent = `MSE = ${rec.mse.toFixed(1)} · SSIM = ${rec.ssim.toFixed(4)}`;
    els.histChiBadge.textContent = `χ² = ${cChi.chiSquare.toFixed(1)} (${cChi.passes ? "Uniform ✓" : "Skewed"})`;

    renderHistograms(currentPlain, enc.cipher);
    renderCorrelationScatter(currentPlain, enc.cipher);
    renderWipeComparator();
    runFourWaySensitivity();
    runDifferentialFlip(64, 64);

    const key = getKey();
    const rows = [
      { label: "Plaintext Input", ent: pEnt, chi: pChi.chiSquare, corr: pCorr, col5: "—", col6: "—", status: "128×128 uint8" },
      { label: "Encrypted Cipher", ent: cEnt, chi: cChi.chiSquare, corr: cCorr, col5: `NPCR ${lastDiff.npcr.toFixed(2)}%`, col6: `UACI ${lastDiff.uaci.toFixed(2)}%`, status: `${enc.elapsedMs.toFixed(1)} ms (${cChi.passes ? "Uniform ✓" : "Skewed"})` },
      { label: "Decrypt: Correct Key", ent: QC.informationEntropy(dec.decrypted), chi: "—", corr: QC.adjacentCorrelation(dec.decrypted), col5: rec.mse.toFixed(2), col6: rec.ssim.toFixed(4), status: `${dec.elapsedMs.toFixed(1)} ms · ${rec.exactMatch ? "Exact 100%" : "Mismatch"}` },
    ];

    const badX0 = QC.decryptImage(enc.cipher, { ...key, x0: QC.addDecimalStrings(key.x0, "1e-10") });
    const recX0 = QC.computeRecoveryMetrics(currentPlain, badX0.decrypted);
    rows.push({ label: "Decrypt: x₀ + 10⁻¹⁰", ent: QC.informationEntropy(badX0.decrypted), chi: "—", corr: QC.adjacentCorrelation(badX0.decrypted), col5: recX0.mse.toFixed(1), col6: recX0.ssim.toFixed(4), status: `Failed (${recX0.matchingPct.toFixed(2)}%)` });

    const badR = QC.decryptImage(enc.cipher, { ...key, r: QC.addDecimalStrings(key.r, "1e-10") });
    const recR = QC.computeRecoveryMetrics(currentPlain, badR.decrypted);
    rows.push({ label: "Decrypt: r + 10⁻¹⁰", ent: QC.informationEntropy(badR.decrypted), chi: "—", corr: QC.adjacentCorrelation(badR.decrypted), col5: recR.mse.toFixed(1), col6: recR.ssim.toFixed(4), status: `Failed (${recR.matchingPct.toFixed(2)}%)` });

    const badSeed = QC.decryptImage(enc.cipher, { ...key, seed: key.seed + 1 });
    const recSeed = QC.computeRecoveryMetrics(currentPlain, badSeed.decrypted);
    rows.push({ label: `Decrypt: Seed ${key.seed + 1}`, ent: QC.informationEntropy(badSeed.decrypted), chi: "—", corr: QC.adjacentCorrelation(badSeed.decrypted), col5: recSeed.mse.toFixed(1), col6: recSeed.ssim.toFixed(4), status: `Failed (${recSeed.matchingPct.toFixed(2)}%)` });

    els.resultsTbody.innerHTML = rows
      .map(
        (row) => `
      <tr>
        <th scope="row">${row.label}</th>
        <td>${typeof row.ent === "number" ? row.ent.toFixed(4) : row.ent}</td>
        <td>${typeof row.chi === "number" ? row.chi.toFixed(1) : row.chi}</td>
        <td>${row.corr.horizontal.toFixed(3)} / ${row.corr.vertical.toFixed(3)} / ${row.corr.diagonal.toFixed(3)}</td>
        <td>${row.col5}</td>
        <td>${row.col6}</td>
        <td>${row.status}</td>
      </tr>`
      )
      .join("");
  }

  async function runPipeline(animated) {
    const token = ++activeAnimToken;
    const key = getKey();
    const speed = parseFloat(els.speedSlider.value) || 1;
    const stepMs = Math.round(520 / speed);

    els.statusPill.textContent = "Running…";
    lastEnc = QC.encryptImage(currentPlain, key);
    lastDec = QC.decryptImage(lastEnc.cipher, key);
    lastSweep = null;
    els.sweepThumbs.innerHTML = "";

    renderChaosDiagram();
    updateInspector(inspectedIdx);
    updateDiagnosticsAndTable(lastEnc, lastDec);

    const avalancheTab = document.getElementById("tab-avalanche");
    if (avalancheTab && avalancheTab.getAttribute("aria-selected") === "true") {
      runParameterSweep(true);
    }

    if (!animated || motionPaused) {
      drawGrayscale(els.cPlain, currentPlain);
      drawFRQITheta(els.cFrqi, lastEnc.frqiRotatedTheta);
      drawGrayscale(els.cPerm, lastEnc.permuted);
      drawGrayscale(els.cCipher, lastEnc.cipher);
      drawGrayscale(els.cDecrypted, lastDec.decrypted);
      setStageState(-1, 5);
      els.stageLabel.textContent = "Complete";
      els.progress.value = 100;
      els.statusPill.textContent = `Done · ${lastEnc.elapsedMs.toFixed(0)} ms`;
      return;
    }

    setStageState(0, 0);
    els.stageLabel.textContent = "1/5 Prep";
    els.progress.value = 18;
    await animateRows(els.cPlain, (c) => drawGrayscale(c, currentPlain), stepMs, token);
    if (token !== activeAnimToken) return;

    setStageState(1, 1);
    els.stageLabel.textContent = "2/5 FRQI θ";
    els.progress.value = 38;
    await animateRows(els.cFrqi, (c) => drawFRQITheta(c, lastEnc.frqiRotatedTheta), stepMs, token);
    if (token !== activeAnimToken) return;

    setStageState(2, 2);
    els.stageLabel.textContent = "3/5 Scramble";
    els.progress.value = 62;
    await animateScrambleMorph(els.cPerm, lastEnc.rotatedBytes, lastEnc.perm, stepMs * 1.25, token);
    if (token !== activeAnimToken) return;

    setStageState(3, 3);
    els.stageLabel.textContent = "4/5 Diffusion";
    els.progress.value = 84;
    await animateRows(els.cCipher, (c) => drawGrayscale(c, lastEnc.cipher), stepMs, token);
    if (token !== activeAnimToken) return;

    setStageState(4, 4);
    els.stageLabel.textContent = "5/5 Decrypt";
    els.progress.value = 96;
    await animateRows(els.cDecrypted, (c) => drawGrayscale(c, lastDec.decrypted), stepMs, token);
    if (token !== activeAnimToken) return;

    setStageState(-1, 5);
    els.stageLabel.textContent = "Complete";
    els.progress.value = 100;
    els.statusPill.textContent = `Done · ${lastEnc.elapsedMs.toFixed(0)} ms`;
  }

  function downloadCanvasPNG(bytes, filename) {
    const off = document.createElement("canvas");
    off.width = W;
    off.height = H;
    drawGrayscale(off, bytes);
    const a = document.createElement("a");
    a.href = off.toDataURL("image/png");
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  async function exportReportJSON() {
    if (!lastEnc || !lastDec) return;
    if (!lastSweep) await runParameterSweep(false);
    const payload = {
      key: getKey(),
      plaintextEntropy: QC.informationEntropy(currentPlain),
      cipherEntropy: QC.informationEntropy(lastEnc.cipher),
      cipherChiSquare: QC.chiSquareUniformity(lastEnc.cipher),
      cipherCorrelation: QC.adjacentCorrelation(lastEnc.cipher),
      recovery: QC.computeRecoveryMetrics(currentPlain, lastDec.decrypted),
      differential: lastDiff,
      parameterSweep: lastSweep,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "quantum_frqi_report.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function loadSample(name) {
    const b64 = window.QUANTUM_SAMPLES && window.QUANTUM_SAMPLES[name];
    if (!b64) return;
    currentPlain = QC.decodeBase64Sample(b64);
    runPipeline(true);
  }

  function setupTabs() {
    const tablist = document.querySelector('[role="tablist"]');
    const tabs = Array.from(tablist.querySelectorAll('[role="tab"]'));
    const panels = tabs.map((t) => document.querySelector(`[aria-labelledby="${t.id}"]`));

    function selectTab(tab) {
      tabs.forEach((t, i) => {
        const sel = t === tab;
        t.setAttribute("aria-selected", String(sel));
        t.tabIndex = sel ? 0 : -1;
        if (sel) panels[i].removeAttribute("hidden");
        else panels[i].setAttribute("hidden", "until-found");
      });
      if (tab.id === "tab-sensitivity") renderChaosDiagram();
      if (tab.id === "tab-avalanche" && !els.sweepThumbs.children.length) runParameterSweep(true);
      if (tab.id === "tab-diagnostics" && lastEnc) {
        renderHistograms(currentPlain, lastEnc.cipher);
        renderCorrelationScatter(currentPlain, lastEnc.cipher);
      }
    }

    tabs.forEach((tab) => tab.addEventListener("click", () => selectTab(tab)));
    tablist.addEventListener("keydown", (e) => {
      const idx = tabs.indexOf(document.activeElement);
      if (idx === -1) return;
      let next = idx;
      if (e.key === "ArrowRight") next = (idx + 1) % tabs.length;
      else if (e.key === "ArrowLeft") next = (idx - 1 + tabs.length) % tabs.length;
      else if (e.key === "Home") next = 0;
      else if (e.key === "End") next = tabs.length - 1;
      else return;
      e.preventDefault();
      tabs[next].focus();
      selectTab(tabs[next]);
    });
    panels.forEach((panel, i) => panel.addEventListener("beforematch", () => selectTab(tabs[i])));
  }

  function startAmbientLoop() {
    const canvas = els.bgCanvas;
    const ctx = canvas.getContext("2d");
    let t = 0;

    function resize() {
      const rect = canvas.parentElement.getBoundingClientRect();
      canvas.width = Math.max(300, Math.floor(rect.width));
      canvas.height = Math.max(60, Math.floor(rect.height));
    }
    resize();
    window.addEventListener("resize", resize);

    function tick() {
      if (!motionPaused) {
        t += 0.018;
        circuitPhase += 0.014;
        if (!isDraggingBloch) blochSpinAngle += 0.015;
        if (lastEnc) renderBlochSphere((Math.PI * currentPlain[inspectedIdx]) / 255);
      }
      renderQuantumCircuit();

      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      [C.cyan, C.violet].forEach((col, wave) => {
        ctx.strokeStyle = col;
        ctx.globalAlpha = 0.14;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        for (let x = 0; x <= w; x += 12) {
          const y = h * (0.4 + wave * 0.22) + Math.sin(x * 0.014 + t * (1 + wave * 0.35)) * 12;
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      });
      ctx.globalAlpha = 1;
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  function updateRFromChaosPointer(e) {
    if (chaosView !== "bifurcation") return;
    const rect = els.chaosCanvas.getBoundingClientRect();
    const padL = (38 / els.chaosCanvas.width) * rect.width;
    const padR = (14 / els.chaosCanvas.width) * rect.width;
    const rel = Math.min(1, Math.max(0, (e.clientX - rect.left - padL) / (rect.width - padL - padR)));
    const r = (2.6 + rel * 1.4).toFixed(3);
    els.keyR.value = r;
    renderChaosDiagram();
  }

  function updateWipeFromPointer(e) {
    const rect = els.wipeCanvas.getBoundingClientRect();
    const pct = Math.min(100, Math.max(0, Math.round(((e.clientX - rect.left) / rect.width) * 100)));
    els.wipeSlider.value = String(pct);
    renderWipeComparator();
  }

  function bindEvents() {
    els.sampleSelect.addEventListener("change", () => loadSample(els.sampleSelect.value));
    els.chaosMode.addEventListener("change", () => runPipeline(false));

    [els.keyX0, els.keyR, els.keySeed].forEach((inp) => {
      inp.addEventListener("change", () => runPipeline(false));
    });

    els.imageUpload.addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        const off = document.createElement("canvas");
        off.width = W;
        off.height = H;
        const ctx = off.getContext("2d");
        ctx.drawImage(img, 0, 0, W, H);
        const data = ctx.getImageData(0, 0, W, H).data;
        const gray = new Uint8Array(N);
        for (let i = 0; i < N; i++) {
          const o = i * 4;
          gray[i] = Math.round(0.299 * data[o] + 0.587 * data[o + 1] + 0.114 * data[o + 2]);
        }
        URL.revokeObjectURL(url);
        currentPlain = gray;
        runPipeline(true);
      };
      img.src = url;
    });

    els.runAnimBtn.addEventListener("click", () => {
      const pipeTab = document.getElementById("tab-pipeline");
      if (pipeTab && pipeTab.getAttribute("aria-selected") !== "true") pipeTab.click();
      runPipeline(true);
    });
    els.runInstantBtn.addEventListener("click", () => runPipeline(false));

    els.resetKeyBtn.addEventListener("click", () => {
      els.keyX0.value = "0.5";
      els.keyR.value = "3.99";
      els.keySeed.value = "42";
      els.chaosMode.value = "logistic";
      runPipeline(false);
    });

    els.exportJsonBtn.addEventListener("click", exportReportJSON);
    els.dlCipherBtn.addEventListener("click", () => lastEnc && downloadCanvasPNG(lastEnc.cipher, "cipher_128x128.png"));
    els.dlDecryptedBtn.addEventListener("click", () => lastDec && downloadCanvasPNG(lastDec.decrypted, "decrypted_128x128.png"));

    els.speedSlider.addEventListener("input", () => {
      els.speedReadout.textContent = `${parseFloat(els.speedSlider.value).toFixed(2).replace(/\.00$/, ".0")}×`;
    });

    [els.cPlain, els.cFrqi, els.cPerm, els.cCipher, els.cDecrypted].forEach((canvas) => {
      canvas.addEventListener("mousemove", (e) => {
        const rect = canvas.getBoundingClientRect();
        const col = Math.min(W - 1, Math.max(0, Math.floor(((e.clientX - rect.left) / rect.width) * W)));
        const row = Math.min(H - 1, Math.max(0, Math.floor(((e.clientY - rect.top) / rect.height) * H)));
        updateInspector(row * W + col);
      });
    });

    els.blochCanvas.addEventListener("pointerdown", (e) => {
      isDraggingBloch = true;
      dragLastX = e.clientX;
      dragLastY = e.clientY;
      els.blochCanvas.setPointerCapture(e.pointerId);
    });
    els.blochCanvas.addEventListener("pointermove", (e) => {
      if (!isDraggingBloch) return;
      blochSpinAngle += (e.clientX - dragLastX) * 0.02;
      blochPitch = Math.max(-1.2, Math.min(1.2, blochPitch + (e.clientY - dragLastY) * 0.015));
      dragLastX = e.clientX;
      dragLastY = e.clientY;
      renderBlochSphere((Math.PI * currentPlain[inspectedIdx]) / 255);
    });
    els.blochCanvas.addEventListener("pointerup", () => {
      isDraggingBloch = false;
    });

    els.wipeSlider.addEventListener("input", renderWipeComparator);
    els.wipeMode.addEventListener("change", renderWipeComparator);
    els.wipeCanvas.addEventListener("pointerdown", (e) => {
      isDraggingWipe = true;
      els.wipeCanvas.setPointerCapture(e.pointerId);
      updateWipeFromPointer(e);
    });
    els.wipeCanvas.addEventListener("pointermove", (e) => {
      if (isDraggingWipe) updateWipeFromPointer(e);
    });
    els.wipeCanvas.addEventListener("pointerup", () => {
      isDraggingWipe = false;
    });

    els.chaosCanvas.addEventListener("pointerdown", (e) => {
      if (chaosView !== "bifurcation") return;
      isDraggingChaos = true;
      els.chaosCanvas.setPointerCapture(e.pointerId);
      updateRFromChaosPointer(e);
    });
    els.chaosCanvas.addEventListener("pointermove", (e) => {
      if (isDraggingChaos) updateRFromChaosPointer(e);
    });
    els.chaosCanvas.addEventListener("pointerup", () => {
      if (isDraggingChaos) {
        isDraggingChaos = false;
        runPipeline(false);
      }
    });

    document.querySelectorAll("[data-chaosview]").forEach((btn) => {
      btn.addEventListener("click", () => {
        chaosView = btn.dataset.chaosview;
        document.querySelectorAll("[data-chaosview]").forEach((b) => b.classList.toggle("active", b === btn));
        renderChaosDiagram();
      });
    });

    els.rerunSensBtn.addEventListener("click", () => {
      runFourWaySensitivity();
      els.statusPill.textContent = `4-way check updated (Δx₀=${els.customDeltaSelect.value})`;
    });
    els.customDeltaSelect.addEventListener("change", () => {
      runFourWaySensitivity();
      els.statusPill.textContent = `4-way check updated (Δx₀=${els.customDeltaSelect.value})`;
    });
    els.corrDirSelect.addEventListener("change", () => lastEnc && renderCorrelationScatter(currentPlain, lastEnc.cipher));

    els.diffC1.addEventListener("click", (e) => {
      const rect = els.diffC1.getBoundingClientRect();
      const col = Math.min(W - 1, Math.max(0, Math.floor(((e.clientX - rect.left) / rect.width) * W)));
      const row = Math.min(H - 1, Math.max(0, Math.floor(((e.clientY - rect.top) / rect.height) * H)));
      runDifferentialFlip(row, col);
    });
    els.flipPixelBtn.addEventListener("click", () => runDifferentialFlip(64, 64));
    els.flipRandBtn.addEventListener("click", () => {
      runDifferentialFlip(Math.floor(Math.random() * H), Math.floor(Math.random() * W));
    });
    els.runSweepBtn.addEventListener("click", () => runParameterSweep(true));

    const syncMotionLabel = () => {
      els.motionBtn.querySelector(".btn-icon").textContent = motionPaused ? "▶" : "⏸";
      els.motionBtn.querySelector(".btn-label").textContent = motionPaused ? "Resume Motion" : "Pause Motion";
    };
    syncMotionLabel();
    els.motionBtn.addEventListener("click", () => {
      motionPaused = !motionPaused;
      syncMotionLabel();
    });
  }

  setupTabs();
  bindEvents();
  startAmbientLoop();
  loadSample("cameraman");
})();
