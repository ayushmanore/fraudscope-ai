// ── FraudScope India — AI Feature Panels ─────────────────────────────────
// 1. Explainability  2. Model Workshop  3. Confusion Matrix  4. Ensemble Engine

// ═══════════════════════════════════════════════════════════════════
// 1. EXPLAINABILITY — SHAP-style "Why is this suspicious?"
// ═══════════════════════════════════════════════════════════════════

function computeShapFactors(tx, ds) {
  const src = ds.accounts.find(a => a.id === tx.source) || {};
  const tgt = ds.accounts.find(a => a.id === tx.target) || {};

  // Compute feature scores (0–1 scale)
  const maxAmt = Math.max(...ds.transactions.map(t => t.amount));
  const amtNorm = tx.amount / maxAmt;

  const isRoundNum = tx.amount % 50000 === 0 || tx.amount % 100000 === 0;
  const isCash = (tx.mode || '').toLowerCase().includes('cash');
  const isIMPS = (tx.mode || '').toLowerCase().includes('imps');

  const hour = parseInt((tx.timestamp || '').split('T')[1]?.split(':')[0] || 12);
  const isOddHour = hour < 6 || hour > 22;

  const srcRisk = src.risk_score || 0;
  const tgtRisk = tgt.risk_score || 0;
  const srcPagerank = src.pagerank || 0;

  const catRisk = {
    'SUSPICIOUS': 0.95, 'AGGREGATION': 0.92, 'LAYERING': 0.90,
    'CIRCULAR_RING': 0.95, 'PLACEMENT': 0.88, 'EXTRACTION': 0.85,
    'COVER': 0.3, 'B2B': 0.1, 'SALARY': 0.05, 'EXPENSE': 0.05,
    'P2P': 0.08, 'INVESTMENT': 0.08, 'TAX': 0.02
  }[tx.category] || 0.2;

  return [
    { label: 'Transaction Amount Anomaly', score: amtNorm * 0.9, direction: 'high' },
    { label: 'Category Risk Weight', score: catRisk, direction: catRisk > 0.5 ? 'high' : 'low' },
    { label: 'Counterparty Risk (Source)', score: srcRisk, direction: srcRisk > 0.5 ? 'high' : 'low' },
    { label: 'Counterparty Risk (Target)', score: tgtRisk, direction: tgtRisk > 0.5 ? 'high' : 'low' },
    { label: 'Round Number Flag', score: isRoundNum ? 0.78 : 0.08, direction: isRoundNum ? 'high' : 'low' },
    { label: 'Cash/IMPS Mode Risk', score: (isCash || isIMPS) ? 0.82 : 0.1, direction: (isCash || isIMPS) ? 'high' : 'low' },
    { label: 'Off-Hours Timing', score: isOddHour ? 0.65 : 0.12, direction: isOddHour ? 'high' : 'low' },
    { label: 'Network Centrality (PageRank)', score: Math.min(srcPagerank, 1), direction: srcPagerank > 0.6 ? 'high' : 'low' },
  ].sort((a, b) => b.score - a.score);
}

function shapNarrative(tx, factors, ds) {
  const topFactors = factors.filter(f => f.score > 0.4).slice(0, 3).map(f => f.label.toLowerCase());
  const src = ds.accounts.find(a => a.id === tx.source);
  const srcName = src ? src.name : tx.source;
  const mode = tx.mode || 'unknown mode';
  const overallRisk = factors.reduce((s, f) => s + f.score, 0) / factors.length;

  let verdict = overallRisk > 0.6? '🔴 HIGH RISK' : overallRisk > 0.35 ? '🟡 MEDIUM RISK' : '🟢 LOW RISK';
  let reasons = topFactors.length > 0
    ? `Primary drivers: <strong>${topFactors.join(', ')}</strong>.`
    : 'No dominant risk factors identified.';

  return `<strong>${verdict}</strong> — Transaction <strong>${tx.id}</strong> (${inr(tx.amount)}) via <strong>${mode}</strong> from <em>${srcName}</em>. ${reasons} Combined anomaly score: <strong>${(overallRisk * 100).toFixed(0)}%</strong>. ${tx.flagged ? '⚠ This transaction has been flagged by the rule engine.' : '✓ Not flagged by rule engine, but statistical signals present.'}`;
}

function populateExplainDropdown() {
  const ds = getDS();
  const sel = document.getElementById('explain-tx-select');
  if (!sel) return;
  // All transactions, flagged first
  const flagged = ds.transactions.filter(t => t.flagged);
  const clean = ds.transactions.filter(t => !t.flagged);
  const all = [...flagged, ...clean];
  sel.innerHTML = all.slice(0, 80).map(tx =>
    `<option value="${tx.id}">${tx.flagged ? '⚠ ' : '✓ '}${tx.id} — ${inr(tx.amount)} (${tx.category || 'N/A'})</option>`
  ).join('');
  renderExplainability();
}

function renderExplainability() {
  const ds = getDS();
  const sel = document.getElementById('explain-tx-select');
  if (!sel) return;
  const txId = sel.value;
  const tx = ds.transactions.find(t => t.id === txId);
  if (!tx) return;

  const factors = computeShapFactors(tx, ds);
  const container = document.getElementById('shap-bars');
  if (!container) return;

  container.innerHTML = factors.map(f => {
    const pct = (f.score * 100).toFixed(0);
    const color = f.score > 0.65 ? '#ef4444' : f.score > 0.35 ? '#f59e0b' : '#10b981';
    return `<div class="shap-bar-container">
      <div class="shap-bar-label">
        <span>${f.label}</span>
        <span style="color:${color};font-weight:700">${pct}%</span>
      </div>
      <div class="shap-bar-track">
        <div class="shap-bar-fill" style="width:${pct}%;background:${color}"></div>
      </div>
    </div>`;
  }).join('');

  const narrative = document.getElementById('shap-narrative');
  if (narrative) {
    narrative.innerHTML = shapNarrative(tx, factors, ds);
  }

  // D3 horizontal bar chart
  renderShapD3(factors);
}

function renderShapD3(factors) {
  const container = document.getElementById('shap-d3');
  if (!container) return;
  container.innerHTML = '';
  const W = container.clientWidth || 360;
  const H = factors.length * 30 + 20;
  const margin = { left: 190, right: 60, top: 10, bottom: 10 };
  const innerW = W - margin.left - margin.right;

  const svg = d3.select(container).append('svg')
    .attr('width', W).attr('height', H);

  const g = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);

  const x = d3.scaleLinear().domain([0, 1]).range([0, innerW]);
  const y = d3.scaleBand().domain(factors.map(f => f.label)).range([0, H - 20]).padding(0.3);

  const colorFn = d => d.score > 0.65 ? '#ef4444' : d.score > 0.35 ? '#f59e0b' : '#10b981';

  g.selectAll('rect').data(factors).enter().append('rect')
    .attr('x', 0)
    .attr('y', d => y(d.label))
    .attr('width', 0)
    .attr('height', y.bandwidth())
    .attr('fill', colorFn)
    .attr('rx', 3)
    .transition().duration(600).delay((d, i) => i * 60)
    .attr('width', d => x(d.score));

  g.selectAll('.label').data(factors).enter().append('text')
    .attr('x', -6)
    .attr('y', d => y(d.label) + y.bandwidth() / 2 + 4)
    .attr('text-anchor', 'end')
    .style('fill', '#94a3b8')
    .style('font-size', '10px')
    .text(d => d.label);

  g.selectAll('.val').data(factors).enter().append('text')
    .attr('x', d => x(d.score) + 4)
    .attr('y', d => y(d.label) + y.bandwidth() / 2 + 4)
    .style('fill', colorFn)
    .style('font-size', '10px')
    .style('font-weight', '700')
    .text(d => (d.score * 100).toFixed(0) + '%');
}


// ═══════════════════════════════════════════════════════════════════
// 2. MODEL WORKSHOP — Simulated training with progress + metrics
// ═══════════════════════════════════════════════════════════════════

// Simulated model performance profiles
const MODEL_PROFILES = {
  rf: {
    name: 'Random Forest',
    color: 'var(--safe)',
    accuracy: 0.943,
    precision: 0.921,
    recall: 0.876,
    f1: 0.898,
    auc: 0.967,
    features: [
      { name: 'Transaction Amount', importance: 0.241 },
      { name: 'Counterparty Risk', importance: 0.198 },
      { name: 'Payment Mode', importance: 0.162 },
      { name: 'Transaction Category', importance: 0.143 },
      { name: 'Time of Day', importance: 0.098 },
      { name: 'PageRank Centrality', importance: 0.087 },
      { name: 'Round Number Flag', importance: 0.071 },
    ],
    cm: { tp: 183, fp: 16, fn: 26, tn: 395 }
  },
  iso: {
    name: 'Isolation Forest',
    color: '#a78bfa',
    accuracy: 0.887,
    precision: 0.834,
    recall: 0.912,
    f1: 0.871,
    auc: 0.931,
    features: [
      { name: 'Amount Distribution', importance: 0.312 },
      { name: 'Velocity Score', importance: 0.224 },
      { name: 'Network Distance', importance: 0.180 },
      { name: 'Cash Ratio', importance: 0.142 },
      { name: 'Temporal Pattern', importance: 0.098 },
      { name: 'Balance Ratio', importance: 0.044 },
    ],
    cm: { tp: 191, fp: 38, fn: 18, tn: 373 }
  },
  ens: {
    name: 'Ensemble (RF + IF)',
    color: 'var(--warn)',
    accuracy: 0.961,
    precision: 0.944,
    recall: 0.903,
    f1: 0.923,
    auc: 0.982,
    features: [
      { name: 'RF Fraud Probability', importance: 0.284 },
      { name: 'IF Anomaly Score', importance: 0.251 },
      { name: 'Transaction Amount', importance: 0.171 },
      { name: 'Counterparty Risk', importance: 0.138 },
      { name: 'Payment Mode', importance: 0.099 },
      { name: 'Round Number Flag', importance: 0.057 },
    ],
    cm: { tp: 189, fp: 11, fn: 20, tn: 400 }
  }
};

let currentModelKey = null;

function trainModel(type) {
  currentModelKey = type;
  const profile = MODEL_PROFILES[type];
  const btn = document.getElementById('mbtn-' + type);

  // Animate button
  document.querySelectorAll('.model-btn').forEach(b => b.classList.remove('running'));
  if (btn) btn.classList.add('running');

  // Show progress bar
  const wrap = document.getElementById('train-progress-wrap');
  const fill = document.getElementById('train-progress-fill');
  const label = document.getElementById('train-progress-label-val');
  const epochEl = document.getElementById('train-epoch');
  if (!wrap || !fill) return;

  wrap.style.display = 'block';
  document.getElementById('train-results').style.display = 'none';

  let progress = 0;
  let epoch = 0;
  const totalEpochs = 50;
  const interval = setInterval(() => {
    epoch++;
    progress = (epoch / totalEpochs) * 100;
    fill.style.width = progress + '%';
    fill.style.background = profile.color;
    if (label) label.textContent = epoch + '/' + totalEpochs;
    if (epochEl) epochEl.textContent = 'Epoch ' + epoch + '/' + totalEpochs;
    if (epoch >= totalEpochs) {
      clearInterval(interval);
      if (btn) btn.classList.remove('running');
      setTimeout(() => showTrainResults(profile), 200);
    }
  }, 30);
}

function showTrainResults(profile) {
  const results = document.getElementById('train-results');
  if (!results) return;
  results.style.display = 'block';

  // Metrics
  document.getElementById('train-metric-acc').textContent = (profile.accuracy * 100).toFixed(1) + '%';
  document.getElementById('train-metric-prec').textContent = (profile.precision * 100).toFixed(1) + '%';
  document.getElementById('train-metric-rec').textContent = (profile.recall * 100).toFixed(1) + '%';
  document.getElementById('train-metric-f1').textContent = profile.f1.toFixed(3);

  const colorize = v => v >= 0.92 ? 'var(--safe)' : v >= 0.85 ? 'var(--warn)' : 'var(--danger)';
  document.getElementById('train-metric-acc').style.color = colorize(profile.accuracy);
  document.getElementById('train-metric-prec').style.color = colorize(profile.precision);
  document.getElementById('train-metric-rec').style.color = colorize(profile.recall);
  document.getElementById('train-metric-f1').style.color = colorize(profile.f1);

  // Feature importances
  const fiContainer = document.getElementById('feature-importances');
  if (fiContainer) {
    fiContainer.innerHTML = profile.features.map(f => `
      <div class="feature-importance-bar">
        <div class="fi-label">${f.name}</div>
        <div class="fi-bar"><div class="fi-fill" style="width:0%;"></div></div>
        <div class="fi-val">${(f.importance * 100).toFixed(0)}%</div>
      </div>
    `).join('');
    // Animate
    setTimeout(() => {
      fiContainer.querySelectorAll('.fi-fill').forEach((el, i) => {
        const imp = profile.features[i].importance;
        setTimeout(() => { el.style.width = (imp * 100) + '%' }, i * 80);
      });
    }, 50);
  }

  // Update confusion matrix automatically
  if (cmCurrentModel !== currentModelKey) {
    cmCurrentModel = currentModelKey;
    renderConfusionMatrix();
  }
}


// ═══════════════════════════════════════════════════════════════════
// 3. CONFUSION MATRIX — Color-coded heatmap
// ═══════════════════════════════════════════════════════════════════

let cmCurrentModel = 'rf';

function switchCMTab(key) {
  cmCurrentModel = key;
  document.querySelectorAll('.cm-tab').forEach(t => t.classList.remove('active'));
  const tab = document.getElementById('cm-tab-' + key);
  if (tab) tab.classList.add('active');
  renderConfusionMatrix();
}

function renderConfusionMatrix() {
  const profile = MODEL_PROFILES[cmCurrentModel];
  const { tp, fp, fn, tn } = profile.cm;
  const total = tp + fp + fn + tn;

  // Fill cells
  const cells = [
    { id: 'cm-tp', val: tp, label: 'True Positive', color: '#10b981', textColor: '#fff' },
    { id: 'cm-fp', val: fp, label: 'False Positive', color: '#f59e0b', textColor: '#fff' },
    { id: 'cm-fn', val: fn, label: 'False Negative', color: '#ef4444', textColor: '#fff' },
    { id: 'cm-tn', val: tn, label: 'True Negative', color: '#1e3a5f', textColor: '#94a3b8' },
  ];

  cells.forEach(c => {
    const el = document.getElementById(c.id);
    if (!el) return;
    el.style.background = c.color;
    const valEl = el.querySelector('.cm-cell-val');
    if (valEl) { valEl.textContent = c.val; valEl.style.color = c.textColor; }
  });

  // Metrics
  const precision = tp / (tp + fp);
  const recall = tp / (tp + fn);
  const f1 = 2 * (precision * recall) / (precision + recall);
  const accuracy = (tp + tn) / total;

  const setMetric = (id, val, isP = true) => {
    const el = document.getElementById(id);
    if (el) el.textContent = isP ? (val * 100).toFixed(1) + '%' : val.toFixed(3);
  };
  setMetric('cm-metric-prec', precision);
  setMetric('cm-metric-rec', recall);
  setMetric('cm-metric-f1', f1, false);
  setMetric('cm-metric-acc', accuracy);
  setMetric('cm-metric-auc', profile.auc, false);

  const modelNameEl = document.getElementById('cm-model-name');
  if (modelNameEl) modelNameEl.textContent = profile.name;
}


// ═══════════════════════════════════════════════════════════════════
// 4. ENSEMBLE ENGINE — Side-by-side model scores + verdict
// ═══════════════════════════════════════════════════════════════════

function populateEnsembleDropdown() {
  const ds = getDS();
  const sel = document.getElementById('ensemble-tx-select');
  if (!sel) return;
  const flagged = ds.transactions.filter(t => t.flagged);
  const clean = ds.transactions.filter(t => !t.flagged);
  const all = [...flagged, ...clean];
  sel.innerHTML = all.slice(0, 80).map(tx =>
    `<option value="${tx.id}">${tx.flagged ? '⚠ ' : '✓ '}${tx.id} — ${inr(tx.amount)} (${tx.category || 'N/A'})</option>`
  ).join('');
  renderEnsemble();
}

function getEnsembleScores(tx, ds) {
  const factors = computeShapFactors(tx, ds);
  const avgScore = factors.reduce((s, f) => s + f.score, 0) / factors.length;

  // Isolation Forest: anomaly detection — higher = more anomalous
  // Add some noise variance per transaction
  const seed = tx.id.split('').reduce((h, c) => h * 31 + c.charCodeAt(0), 0);
  const noise = (Math.sin(seed) * 0.5 + 0.5) * 0.12 - 0.06;

  const ifScore = Math.max(0, Math.min(1, avgScore * 1.05 + noise));
  // Random Forest: classification probability
  const rfScore = Math.max(0, Math.min(1, avgScore * 0.95 - noise * 0.5));
  // Ensemble: weighted combination
  const rfThresh = parseFloat(document.getElementById('thresh-rf')?.value || 0.5);
  const ifThresh = parseFloat(document.getElementById('thresh-iso')?.value || 0.5);
  const ensScore = Math.max(0, Math.min(1, rfScore * 0.55 + ifScore * 0.45));

  return { ifScore, rfScore, ensScore, rfThresh, ifThresh };
}

function renderEnsemble() {
  const ds = getDS();
  const sel = document.getElementById('ensemble-tx-select');
  if (!sel) return;
  const txId = sel.value;
  const tx = ds.transactions.find(t => t.id === txId);
  if (!tx) return;

  const { ifScore, rfScore, ensScore } = getEnsembleScores(tx, ds);

  // Draw gauges
  drawGauge('gauge-iso', ifScore, '#a78bfa', 'Isolation Forest');
  drawGauge('gauge-rf', rfScore, 'var(--safe)', 'Random Forest');
  drawGauge('gauge-ens', ensScore, 'var(--warn)', 'Ensemble');

  // Score text
  const setScore = (id, val, color) => {
    const el = document.getElementById(id);
    if (el) { el.textContent = (val * 100).toFixed(1) + '%'; el.style.color = color; }
  };
  setScore('score-iso', ifScore, '#a78bfa');
  setScore('score-rf', rfScore, 'var(--safe)');
  setScore('score-ens', ensScore, 'var(--warn)');

  // Verdict
  const rfThresh = parseFloat(document.getElementById('thresh-rf')?.value || 0.5);
  const isFraud = rfScore > rfThresh && ifScore > 0.4;
  const isSuspicious = ensScore > 0.35;

  const verdict = document.getElementById('ensemble-verdict');
  if (verdict) {
    if (isFraud) {
      verdict.className = 'ensemble-verdict verdict-fraud';
      verdict.innerHTML = '🔴 FRAUD DETECTED — High confidence from both models';
    } else if (isSuspicious) {
      verdict.className = 'ensemble-verdict verdict-suspicious';
      verdict.innerHTML = '🟡 SUSPICIOUS — Elevated signals, manual review recommended';
    } else {
      verdict.className = 'ensemble-verdict verdict-clean';
      verdict.innerHTML = '🟢 LIKELY CLEAN — Below detection thresholds';
    }
  }

  // Details table
  const detailEl = document.getElementById('ensemble-detail');
  if (detailEl) {
    const src = ds.accounts.find(a => a.id === tx.source);
    const tgt = ds.accounts.find(a => a.id === tx.target);
    detailEl.innerHTML = `
      <div class="det-row"><span class="det-label">TX ID</span><span style="color:var(--accent)">${tx.id}</span></div>
      <div class="det-row"><span class="det-label">Amount</span><span class="inr">${inr(tx.amount)}</span></div>
      <div class="det-row"><span class="det-label">Mode</span><span>${tx.mode || '—'}</span></div>
      <div class="det-row"><span class="det-label">Category</span><span style="color:${tx.flagged ? '#ef4444' : '#10b981'}">${tx.category || '—'}</span></div>
      <div class="det-row"><span class="det-label">Source Risk</span><span style="color:${riskColor(src?.risk_score || 0)}">${src ? ((src.risk_score || 0) * 100).toFixed(0) + '%' : '—'}</span></div>
      <div class="det-row"><span class="det-label">Target Risk</span><span style="color:${riskColor(tgt?.risk_score || 0)}">${tgt ? ((tgt.risk_score || 0) * 100).toFixed(0) + '%' : '—'}</span></div>
      <div class="det-row"><span class="det-label">Rule Engine</span><span style="color:${tx.flagged ? '#ef4444' : '#10b981'}">${tx.flagged ? '⚠ FLAGGED' : '✓ CLEAN'}</span></div>
    `;
  }
}

function drawGauge(containerId, value, accentColor, label) {
  const container = document.getElementById(containerId);
  if (!container) return;
  container.innerHTML = '';
  const W = 160, H = 100;
  const cx = W / 2, cy = H - 10;
  const R = 70;
  const startAngle = Math.PI;
  const endAngle = 0;
  const valueAngle = startAngle + (startAngle - endAngle) * value; // goes from π to 0

  // Background arc
  const describeArc = (cx, cy, r, startA, endA) => {
    const s = { x: cx + r * Math.cos(startA), y: cy - r * Math.sin(startA) };
    const e = { x: cx + r * Math.cos(endA), y: cy - r * Math.sin(endA) };
    const la = (endA - startA) > Math.PI ? 1 : 0;
    return `M ${s.x} ${s.y} A ${r} ${r} 0 ${la} 1 ${e.x} ${e.y}`;
  };

  const svg = d3.select(container).append('svg').attr('width', W).attr('height', H);

  // Background track
  svg.append('path')
    .attr('d', describeArc(cx, cy, R, 0, Math.PI))
    .attr('fill', 'none')
    .attr('stroke', 'var(--border)')
    .attr('stroke-width', 10)
    .attr('stroke-linecap', 'round');

  // Value arc
  const fillEndAngle = Math.PI - value * Math.PI;
  if (value > 0) {
    svg.append('path')
      .attr('d', describeArc(cx, cy, R, fillEndAngle, Math.PI))
      .attr('fill', 'none')
      .attr('stroke', accentColor)
      .attr('stroke-width', 10)
      .attr('stroke-linecap', 'round')
      .attr('opacity', 0)
      .transition().duration(700)
      .attr('opacity', 1);
  }

  // Needle
  const needleAngle = Math.PI - value * Math.PI;
  const nx = cx + (R - 12) * Math.cos(needleAngle);
  const ny = cy - (R - 12) * Math.sin(needleAngle);
  svg.append('line')
    .attr('x1', cx).attr('y1', cy)
    .attr('x2', nx).attr('y2', ny)
    .attr('stroke', accentColor)
    .attr('stroke-width', 2.5)
    .attr('stroke-linecap', 'round');

  svg.append('circle').attr('cx', cx).attr('cy', cy).attr('r', 5)
    .attr('fill', accentColor);

  // Zone labels
  svg.append('text').attr('x', cx - R + 5).attr('y', cy + 14)
    .style('fill', '#10b981').style('font-size', '9px').text('LOW');
  svg.append('text').attr('x', cx - 6).attr('y', cy - R + 14)
    .style('fill', '#f59e0b').style('font-size', '9px').text('MED');
  svg.append('text').attr('x', cx + R - 25).attr('y', cy + 14)
    .style('fill', '#ef4444').style('font-size', '9px').text('HIGH');
}

function updateThreshold() {
  renderEnsemble();
}

// ── Init Feature Tabs on load ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  setTimeout(() => {
    if (document.getElementById('cm-tp')) renderConfusionMatrix();
  }, 200);
});


// ═══════════════════════════════════════════════════════════════════
// 5. TRANSACTION SIMULATOR
// ═══════════════════════════════════════════════════════════════════

function initSimulateTab() {
  const tsInput = document.getElementById('sim-timestamp');
  if (tsInput && !tsInput.value) {
    const now = new Date();
    tsInput.value = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  }
}

function buildGlobalAccMapSim() {
  const map = {};
  Object.values(INDIA_DATASETS).forEach(ds => ds.accounts.forEach(a => { map[a.id] = a; }));
  return map;
}

function computeSimFactors(tx, src, tgt, allAmounts) {
  const maxAmt = Math.max(...allAmounts, tx.amount, 1);
  const amtNorm = Math.min(tx.amount / maxAmt, 1);
  const isRound = tx.amount > 0 && (tx.amount % 50000 === 0 || tx.amount % 100000 === 0);
  const isCash = (tx.mode || '').toLowerCase().includes('cash');
  const isIMPS = (tx.mode || '').toLowerCase().includes('imps');
  const hour = parseInt((tx.timestamp || 'T12').split('T')[1]?.split(':')[0] || 12);
  const isOdd = hour < 6 || hour > 22;
  const catRisk = {
    'SUSPICIOUS': 0.95, 'AGGREGATION': 0.92, 'LAYERING': 0.90, 'CIRCULAR_RING': 0.95,
    'PLACEMENT': 0.88, 'EXTRACTION': 0.85, 'B2B': 0.1, 'SALARY': 0.05, 'EXPENSE': 0.05,
    'P2P': 0.08, 'INVESTMENT': 0.08, 'TAX': 0.02
  }[tx.category] || 0.2;
  return [
    { label: 'Transaction Amount Anomaly', score: amtNorm * 0.9 },
    { label: 'Category Risk Weight', score: catRisk },
    { label: 'Counterparty Risk (Source)', score: src.risk_score || 0 },
    { label: 'Counterparty Risk (Target)', score: tgt.risk_score || 0 },
    { label: 'Round Number Flag', score: isRound ? 0.78 : 0.08 },
    { label: 'Cash / IMPS Mode Risk', score: (isCash || isIMPS) ? 0.82 : 0.1 },
    { label: 'Off-Hours Timing', score: isOdd ? 0.65 : 0.12 },
    { label: 'Network Centrality (PageRank)', score: Math.min((src.pagerank || 0) * 10, 1) },
  ].sort((a, b) => b.score - a.score);
}

function runSimulation() {
  const sourceId = (document.getElementById('sim-source')?.value || '').trim();
  const targetId = (document.getElementById('sim-target')?.value || '').trim();
  const amount = parseFloat(document.getElementById('sim-amount')?.value) || 0;
  const mode = document.getElementById('sim-mode')?.value || 'UPI';
  const category = document.getElementById('sim-category')?.value || 'EXPENSE';
  const timestamp = document.getElementById('sim-timestamp')?.value || '2026-01-01T12:00';
  const note = document.getElementById('sim-note')?.value || '';

  const globalAccMap = buildGlobalAccMapSim();
  const src = globalAccMap[sourceId] || { id: sourceId, name: sourceId, risk_score: 0.1, pagerank: 0.01, bank: '—', city: '—' };
  const tgt = globalAccMap[targetId] || { id: targetId, name: targetId, risk_score: 0.1, pagerank: 0.01, bank: '—', city: '—' };

  const allAmounts = Object.values(INDIA_DATASETS).flatMap(ds => ds.transactions.map(t => t.amount));
  const syntheticTx = { id: 'SIM-' + Date.now(), source: sourceId, target: targetId, amount, mode, category, timestamp, flagged: false, note };
  const factors = computeSimFactors(syntheticTx, src, tgt, allAmounts);
  const avgScore = factors.reduce((s, f) => s + f.score, 0) / factors.length;

  const seed = (sourceId + targetId + amount).split('').reduce((h, c) => h * 31 + c.charCodeAt(0), 0);
  const noise = (Math.sin(seed) * 0.5 + 0.5) * 0.08 - 0.04;
  const rfScore = Math.max(0, Math.min(1, avgScore * 0.95 - noise));
  const ifScore = Math.max(0, Math.min(1, avgScore * 1.05 + noise));
  const ensScore = Math.max(0, Math.min(1, rfScore * 0.55 + ifScore * 0.45));

  // Show results
  const resultsEl = document.getElementById('sim-results');
  if (resultsEl) { resultsEl.style.display = 'flex'; resultsEl.style.flexDirection = 'column'; resultsEl.style.gap = '1rem'; }

  // Verdict
  const verdict = document.getElementById('sim-verdict');
  if (verdict) {
    if (ensScore > 0.65) { verdict.className = 'ensemble-verdict verdict-fraud'; verdict.innerHTML = '🔴 FRAUD DETECTED — High risk signals from both models'; }
    else if (ensScore > 0.35) { verdict.className = 'ensemble-verdict verdict-suspicious'; verdict.innerHTML = '🟡 SUSPICIOUS — Elevated risk, manual review recommended'; }
    else { verdict.className = 'ensemble-verdict verdict-clean'; verdict.innerHTML = '🟢 LIKELY CLEAN — Transaction appears normal'; }
  }

  // Score cards
  const setV = (id, val, suffix = '%') => { const el = document.getElementById(id); if (el) el.textContent = suffix === '%' ? (val * 100).toFixed(1) + '%' : val; };
  setV('sim-score-rf', rfScore); setV('sim-score-iso', ifScore); setV('sim-score-ens', ensScore);
  const riskEl = document.getElementById('sim-risk-level');
  if (riskEl) {
    if (ensScore > 0.65) { riskEl.textContent = 'HIGH'; riskEl.style.color = '#ef4444'; }
    else if (ensScore > 0.35) { riskEl.textContent = 'MEDIUM'; riskEl.style.color = '#f59e0b'; }
    else { riskEl.textContent = 'LOW'; riskEl.style.color = '#10b981'; }
  }

  // SHAP bars
  const barsEl = document.getElementById('sim-shap-bars');
  if (barsEl) {
    barsEl.innerHTML = factors.map(f => {
      const pct = (f.score * 100).toFixed(0);
      const col = f.score > 0.65 ? '#ef4444' : f.score > 0.35 ? '#f59e0b' : '#10b981';
      return `<div class="shap-bar-container">
        <div class="shap-bar-label"><span>${f.label}</span><span style="color:${col};font-weight:700">${pct}%</span></div>
        <div class="shap-bar-track"><div class="shap-bar-fill" style="width:${pct}%;background:${col}"></div></div>
      </div>`;
    }).join('');
  }

  // Narrative
  const topF = factors.filter(f => f.score > 0.4).slice(0, 3).map(f => f.label.toLowerCase());
  const narrativeEl = document.getElementById('sim-narrative');
  if (narrativeEl) {
    const vstr = ensScore > 0.65 ? '🔴 HIGH RISK' : ensScore > 0.35 ? '🟡 MEDIUM RISK' : '🟢 LOW RISK';
    const rsn = topF.length > 0 ? `Primary drivers: <strong>${topF.join(', ')}</strong>.` : 'No dominant risk factors.';
    narrativeEl.innerHTML = `<strong>${vstr}</strong> — ${inr(amount)} via <strong>${mode}</strong> (${category}). ${rsn} Ensemble score: <strong>${(ensScore * 100).toFixed(0)}%</strong>.`;
  }

  // Account detail cards
  const fmt = (a) => `<span style="color:var(--accent)">${a.id}</span><br>${a.name || a.id}<br><span style="color:var(--muted)">${a.bank || '—'} · ${a.city || '—'}</span><br><span style="color:${riskColor(a.risk_score || 0)}">Risk: ${((a.risk_score || 0) * 100).toFixed(0)}%</span>`;
  const srcEl = document.getElementById('sim-src-detail'); if (srcEl) srcEl.innerHTML = fmt(src);
  const tgtEl = document.getElementById('sim-tgt-detail'); if (tgtEl) tgtEl.innerHTML = fmt(tgt);

  // Mini network graph
  renderSimMiniGraph(sourceId, targetId, syntheticTx, globalAccMap);
}

function renderSimMiniGraph(sourceId, targetId, syntheticTx, globalAccMap) {
  const container = document.getElementById('sim-graph-svg');
  if (!container) return;
  container.innerHTML = '';
  const W = container.parentElement?.clientWidth || 400;
  const H = 260;

  // Gather neighbours from all datasets
  const allTxs = Object.values(INDIA_DATASETS).flatMap(ds => ds.transactions);
  const neighbourIds = new Set([sourceId, targetId]);
  allTxs.forEach(t => {
    if (t.source === sourceId || t.target === sourceId) { neighbourIds.add(t.source); neighbourIds.add(t.target); }
    if (t.source === targetId || t.target === targetId) { neighbourIds.add(t.source); neighbourIds.add(t.target); }
  });
  const limitedIds = Array.from(neighbourIds).slice(0, 20);
  const nodes = limitedIds.map(id => { const a = globalAccMap[id] || { id, name: id, risk_score: 0.1, pagerank: 0.01 }; return { ...a }; });
  const nodeIdSet = new Set(limitedIds);
  let links = allTxs.filter(t => nodeIdSet.has(t.source) && nodeIdSet.has(t.target)).slice(0, 60).map(t => ({ ...t }));
  links.push({ source: sourceId, target: targetId, amount: syntheticTx.amount, flagged: true, simulated: true });

  const svg = d3.select(container);
  const g = svg.append('g');

  svg.append('defs').selectAll('marker').data(['sim', 'f', 'c']).enter()
    .append('marker').attr('id', d => 'sarr-' + d)
    .attr('viewBox', '0 -4 8 8').attr('refX', 14).attr('refY', 0)
    .attr('markerWidth', 5).attr('markerHeight', 5).attr('orient', 'auto')
    .append('path').attr('d', 'M0,-4L8,0L0,4')
    .attr('fill', d => d === 'sim' ? '#00c6d4' : d === 'f' ? '#ef4444' : '#1c2438');

  const linesSel = g.selectAll('line').data(links).enter().append('line')
    .attr('stroke', d => d.simulated ? '#00c6d4' : d.flagged ? '#ef4444' : '#1c2438')
    .attr('stroke-width', d => d.simulated ? 2.5 : d.flagged ? 1.5 : 0.7)
    .attr('stroke-opacity', d => d.simulated ? 1 : 0.5)
    .attr('stroke-dasharray', d => d.simulated ? '6,3' : null)
    .attr('marker-end', d => `url(#sarr-${d.simulated ? 'sim' : d.flagged ? 'f' : 'c'})`);

  const circSel = g.selectAll('circle').data(nodes).enter().append('circle')
    .attr('r', d => d.id === sourceId || d.id === targetId ? 9 : 5)
    .attr('fill', d => d.id === sourceId ? '#00c6d4' : d.id === targetId ? '#7c3aed' : riskColor(d.risk_score || 0.1))
    .attr('stroke', d => d.id === sourceId || d.id === targetId ? '#fff' : 'none')
    .attr('stroke-width', 1.5).attr('fill-opacity', 0.9);

  const labelSel = g.selectAll('text.node-lbl').data(nodes.filter(n => n.id === sourceId || n.id === targetId)).enter()
    .append('text').attr('class', 'node-lbl')
    .attr('text-anchor', 'middle').attr('dy', -12)
    .style('fill', d => d.id === sourceId ? '#00c6d4' : '#a78bfa')
    .style('font-size', '9px').style('font-family', 'IBM Plex Mono,monospace')
    .style('pointer-events', 'none').text(d => d.id);

  d3.forceSimulation(nodes)
    .force('link', d3.forceLink(links).id(d => d.id).distance(55).strength(0.6))
    .force('charge', d3.forceManyBody().strength(-120))
    .force('center', d3.forceCenter(W / 2, H / 2))
    .force('collision', d3.forceCollide(10))
    .on('tick', () => {
      linesSel.attr('x1', d => d.source.x).attr('y1', d => d.source.y).attr('x2', d => d.target.x).attr('y2', d => d.target.y);
      circSel.attr('cx', d => d.x).attr('cy', d => d.y);
      labelSel.attr('x', d => d.x).attr('y', d => d.y);
    });

  // Legend
  [[10, '#00c6d4', 'Source'], [70, '#7c3aed', 'Target']].forEach(([x, col, lbl]) => {
    svg.append('circle').attr('cx', x).attr('cy', H - 24).attr('r', 4).attr('fill', col);
    svg.append('text').attr('x', x + 8).attr('y', H - 20).style('fill', '#94a3b8').style('font-size', '9px').text(lbl);
  });
  svg.append('line').attr('x1', 130).attr('y1', H - 24).attr('x2', 150).attr('y2', H - 24).attr('stroke', '#00c6d4').attr('stroke-width', 2).attr('stroke-dasharray', '4,2');
  svg.append('text').attr('x', 154).attr('y', H - 20).style('fill', '#94a3b8').style('font-size', '9px').text('Simulated TX');
}

