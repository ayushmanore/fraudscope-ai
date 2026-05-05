// ── FraudScope India — UI Logic ─────────────────────────────────────────────
// Tab switching, dataset switching, transaction table, alerts, search/filter

let currentDS = 'salaried';
let txFilter = 'all';
let txSortAmt = false;
let graphFilter = 'all';
let sim, zoomB;

const PROFILE_META = {
  salaried: {
    icon:'👔', label:'SALARIED EMPLOYEES',
    desc:'Regular salary credits ₹25K–₹1.2L/month · UPI daily spends · EMIs · FDs. Suspicious: round-trip loans, cash structuring below ₹50K.',
    cls:'salary', kpiColor:'var(--safe)'
  },
  business: {
    icon:'🏭', label:'BUSINESSMEN / TRADERS',
    desc:'High-volume RTGS ₹50L–₹5Cr · GST payments · Vendor advances. Suspicious: ghost invoices to shells, circular revenue inflation.',
    cls:'biz', kpiColor:'var(--warn)'
  },
  hawala: {
    icon:'🕵', label:'HAWALA NETWORK',
    desc:'Cash aggregation via fronts · Round-number IMPS · Operator chains · Benami accounts. 85%+ transactions flagged.',
    cls:'hawala', kpiColor:'var(--danger)'
  }
};

function inr(n) {
  if(n >= 10000000) return '₹' + (n/10000000).toFixed(1) + 'Cr';
  if(n >= 100000) return '₹' + (n/100000).toFixed(1) + 'L';
  if(n >= 1000) return '₹' + (n/1000).toFixed(0) + 'K';
  return '₹' + n.toLocaleString('en-IN');
}

function riskColor(s){
  if(s>=.7)return'#ef4444';if(s>=.4)return'#f59e0b';return'#22c55e';
}

function getDS(){ return INDIA_DATASETS[currentDS]; }

// ── Dataset switch ─────────────────────────────────────────────────────────
function switchDataset(name, btn){
  currentDS = name;
  document.querySelectorAll('.ds-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderAll();
  if(document.getElementById('tab-graph').classList.contains('active')) initGraph();
  // Update explainability TX dropdown if on that tab
  if(document.getElementById('tab-explainability').classList.contains('active')) populateExplainDropdown();
  if(document.getElementById('tab-ensemble').classList.contains('active')) populateEnsembleDropdown();
}

function switchTab(name, e){
  document.querySelectorAll('.tab-panel').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.nav-tab').forEach(t=>t.classList.remove('active'));
  document.getElementById('tab-'+name).classList.add('active');
  e.target.classList.add('active');
  if(name==='graph') initGraph();
  if(name==='compare') buildCompare();
  if(name==='explainability') { populateExplainDropdown(); }
  if(name==='simulate') { initSimulateTab(); }
}

function renderAll(){
  const ds = getDS();
  const meta = PROFILE_META[currentDS];

  // banner
  const banner = document.getElementById('profile-banner');
  banner.className = 'profile-banner ' + meta.cls;
  banner.innerHTML = `<span style="font-size:1.2rem">${meta.icon}</span><div><strong>${meta.label}</strong> — ${meta.desc}</div>`;

  // badge
  const flagged = ds.transactions.filter(t=>t.flagged);
  document.getElementById('badge-count').textContent = flagged.length + ' ALERTS';

  buildKPIs(ds);
  buildCharts(ds);
  buildAlerts(ds);
  buildTopRisk(ds);
  renderTxTable();
}

// ── KPIs ───────────────────────────────────────────────────────────────────
function buildKPIs(ds){
  const flagged = ds.transactions.filter(t=>t.flagged);
  const flaggedVol = flagged.reduce((s,t)=>s+t.amount,0);
  const avgTx = ds.transactions.reduce((s,t)=>s+t.amount,0)/ds.transactions.length;
  const highRisk = ds.accounts.filter(a=>a.risk_score>.6).length;
  const communities = ds.stats.communities;

  const kpis = [
    {label:'Total Accounts', value:ds.accounts.length, sub:'in this profile', color:'var(--accent)'},
    {label:'High Risk', value:highRisk, sub:'risk > 60%', color:'var(--danger)'},
    {label:'Flagged TXs', value:flagged.length+'/'+ds.transactions.length, sub:`${(flagged.length/ds.transactions.length*100).toFixed(0)}% of total`, color:'var(--warn)'},
    {label:'Suspicious Volume', value:inr(flaggedVol), sub:'total flagged ₹', color:'var(--danger)'},
    {label:'Avg Transaction', value:inr(Math.round(avgTx)), sub:'across all TXs', color:'var(--safe)'},
    {label:'Communities', value:communities, sub:'WCC components', color:'var(--accent2)'},
  ];
  document.getElementById('kpi-row').innerHTML = kpis.map(k=>`
    <div class="kpi" style="--kpi-color:${k.color}">
      <div class="kpi-label">${k.label}</div>
      <div class="kpi-value">${k.value}</div>
      <div class="kpi-sub">${k.sub}</div>
    </div>
  `).join('');
}

// ── Top risk ───────────────────────────────────────────────────────────────
function buildTopRisk(ds){
  const top = [...ds.accounts].sort((a,b)=>b.risk_score-a.risk_score).slice(0,8);
  document.getElementById('top-risk').innerHTML = top.map(a=>`
    <div style="margin-bottom:7px">
      <div style="display:flex;justify-content:space-between;font-size:.65rem;margin-bottom:3px">
        <span style="color:${riskColor(a.risk_score)}">${a.name.slice(0,22)}</span>
        <span style="font-weight:700;color:${riskColor(a.risk_score)}">${(a.risk_score*100).toFixed(0)}%</span>
      </div>
      <div class="rbar"><div class="rbar-fill" style="width:${a.risk_score*100}%;background:${riskColor(a.risk_score)}"></div></div>
    </div>
  `).join('');
}

// ── Alerts ─────────────────────────────────────────────────────────────────
function buildAlerts(ds){
  const flagged = ds.transactions.filter(t=>t.flagged).slice(0,10);
  document.getElementById('alerts').innerHTML = flagged.map((tx,i)=>{
    const src = ds.accounts.find(a=>a.id===tx.source);
    const tgt = ds.accounts.find(a=>a.id===tx.target);
    let msg='';
    if(tx.category==='AGGREGATION') msg=`Cash aggregation: ${inr(tx.amount)} from ${src?.name||tx.source} to operator`;
    else if(tx.category==='CIRCULAR_RING') msg=`Circular flow detected: ${inr(tx.amount)} — ${tx.source} → ${tx.target}`;
    else if(tx.category==='LAYERING') msg=`Layering: ${inr(tx.amount)} — ${tx.note} (${tx.mode})`;
    else if(tx.amount>500000) msg=`Large suspicious transfer: ${inr(tx.amount)} from ${src?.name||tx.source}`;
    else msg=`Flagged: ${tx.note} — ${inr(tx.amount)} via ${tx.mode}`;
    return `<div class="alert-item" style="animation-delay:${i*.07}s">
      <span style="color:var(--danger)">⚠</span>
      <div><div>${msg}</div><div class="alert-time">${tx.timestamp.replace('T',' ').slice(0,16)} · ${tx.id}</div></div>
    </div>`;
  }).join('');
}

// ── D3 force graph ─────────────────────────────────────────────────────────
function filterGraph(mode){
  graphFilter=mode;
  ['all','flagged','fraud'].forEach(m=>document.getElementById('gbtn-'+m)?.classList.toggle('active',m===mode));
  initGraph();
}

// Build a global lookup across ALL datasets so cross-dataset nodes are never missing
function buildGlobalAccMap() {
  const map = {};
  Object.values(INDIA_DATASETS).forEach(ds => {
    ds.accounts.forEach(a => { map[a.id] = a; });
  });
  return map;
}

function initGraph(){
  const ds = getDS();
  const container = document.getElementById('graph-svg');
  container.innerHTML='';
  const W=container.parentElement.clientWidth, H=container.parentElement.clientHeight;

  // Global account map — resolves cross-dataset edges
  const globalAccMap = buildGlobalAccMap();

  let links = ds.transactions;
  if(graphFilter==='flagged') links=links.filter(t=>t.flagged);
  else if(graphFilter==='fraud') links=links.filter(t=>{
    const s=globalAccMap[t.source],tg=globalAccMap[t.target];
    return(s?.risk_score||0)>.5||(tg?.risk_score||0)>.5;
  });

  const nodeSet=new Set();
  links.forEach(t=>{nodeSet.add(t.source);nodeSet.add(t.target);});

  // Use globalAccMap so nodes from other datasets are also found
  const nodes = Array.from(nodeSet).map(id => {
    const acc = globalAccMap[id];
    return acc ? {...acc} : {id, name: id, risk_score: 0.1, pagerank: 0.01, profile: 'unknown'};
  });

  const svg=d3.select(container);
  zoomB=d3.zoom().scaleExtent([.15,6]).on('zoom',e=>g.attr('transform',e.transform));
  svg.call(zoomB);
  const g=svg.append('g');

  svg.append('defs').selectAll('marker').data(['f','c']).enter()
    .append('marker').attr('id',d=>'arr-'+d)
    .attr('viewBox','0 -4 8 8').attr('refX',18).attr('refY',0)
    .attr('markerWidth',6).attr('markerHeight',6).attr('orient','auto')
    .append('path').attr('d','M0,-4L8,0L0,4')
    .attr('fill',d=>d==='f'?'#ef4444':'#1c2438');

  const linkData=links.map(t=>({...t}));
  const nodeData=nodes;

  const gL=g.append('g').selectAll('line').data(linkData).enter().append('line')
    .attr('stroke',d=>d.flagged?'#ef4444':'#1c2438')
    .attr('stroke-width',d=>d.flagged?1.5:.7)
    .attr('stroke-opacity',d=>d.flagged?.75:.4)
    .attr('stroke-dasharray',d=>d.flagged?null:'2,2')
    .attr('marker-end',d=>`url(#arr-${d.flagged?'f':'c'})`);

  const gN=g.append('g').selectAll('circle').data(nodeData).enter().append('circle')
    .attr('r',d=>4+d.pagerank*14).attr('fill',d=>riskColor(d.risk_score))
    .attr('fill-opacity',.85).attr('stroke',d=>d.risk_score>.7?'#ef4444':'rgba(255,255,255,.08)')
    .attr('stroke-width',d=>d.risk_score>.7?2:.5).style('cursor','pointer')
    .call(d3.drag()
      .on('start',(e,d)=>{if(!e.active)sim.alphaTarget(.3).restart();d.fx=d.x;d.fy=d.y;})
      .on('drag',(e,d)=>{d.fx=e.x;d.fy=e.y;})
      .on('end',(e,d)=>{if(!e.active)sim.alphaTarget(0);d.fx=null;d.fy=null;}))
    .on('mouseover',showTT).on('mouseout',hideTT)
    .on('click',(_,d)=>showAccDetail(d));

  // pulse rings on high-risk
  gN.filter(d=>d.risk_score>.7).clone(true).attr('fill','none')
    .attr('stroke','#ef4444').attr('stroke-width',2).attr('stroke-opacity',.4)
    .style('pointer-events','none')
    .each(function(d){
      const sel=d3.select(this);
      const r0=4+d.pagerank*14;
      (function pulse(){sel.attr('r',r0).attr('stroke-opacity',.4)
        .transition().duration(1800).attr('r',r0+9).attr('stroke-opacity',0)
        .on('end',pulse)})();
    });

  sim=d3.forceSimulation(nodeData)
    .force('link',d3.forceLink(linkData).id(d=>d.id).distance(80).strength(.5))
    .force('charge',d3.forceManyBody().strength(-180))
    .force('center',d3.forceCenter(W/2,H/2))
    .force('collision',d3.forceCollide(d=>6+d.pagerank*14))
    .on('tick',()=>{
      gL.attr('x1',d=>d.source.x).attr('y1',d=>d.source.y)
        .attr('x2',d=>d.target.x).attr('y2',d=>d.target.y);
      gN.attr('cx',d=>d.x).attr('cy',d=>d.y);
    });

  document.getElementById('g-nodes').textContent=nodeData.length;
  document.getElementById('g-edges').textContent=linkData.length;
  const avgR=nodeData.reduce((s,n)=>s+n.risk_score,0)/nodeData.length;
  document.getElementById('g-risk').textContent=avgR.toFixed(3);
  document.getElementById('g-flagged').textContent=linkData.filter(l=>l.flagged).length;
}

function showTT(e,d){
  const tt=document.getElementById('node-tt');
  tt.style.display='block';
  tt.style.left=(e.clientX+14)+'px';
  tt.style.top=(e.clientY-10)+'px';
  tt.innerHTML=`<div class="nt-name">${d.id}</div>
    <div style="color:var(--muted);margin-bottom:5px">${d.name}</div>
    <div style="display:flex;justify-content:space-between;gap:14px"><span style="color:var(--muted)">Risk</span><span style="color:${riskColor(d.risk_score)};font-weight:700">${(d.risk_score*100).toFixed(0)}%</span></div>
    <div style="display:flex;justify-content:space-between;gap:14px"><span style="color:var(--muted)">PageRank</span><span>${d.pagerank.toFixed(4)}</span></div>
    <div style="display:flex;justify-content:space-between;gap:14px"><span style="color:var(--muted)">Bank</span><span>${d.bank||'—'}</span></div>
    <div style="display:flex;justify-content:space-between;gap:14px"><span style="color:var(--muted)">City</span><span>${d.city||'—'}</span></div>
    <div style="display:flex;justify-content:space-between;gap:14px"><span style="color:var(--muted)">Profile</span><span style="color:${riskColor(d.risk_score)}">${(d.profile||d.type||'').toUpperCase()}</span></div>`;
}
function hideTT(){document.getElementById('node-tt').style.display='none';}

function showAccDetail(d){
  const ds=getDS();
  const out=ds.transactions.filter(t=>t.source===d.id);
  const inp=ds.transactions.filter(t=>t.target===d.id);
  const flagC=([...out,...inp]).filter(t=>t.flagged).length;
  document.getElementById('acc-detail').innerHTML=`
    <div class="det-row"><span class="det-label">ID</span><span style="color:var(--accent)">${d.id}</span></div>
    <div class="det-row"><span class="det-label">Name</span><span>${d.name}</span></div>
    <div class="det-row"><span class="det-label">Profile</span><span style="color:${riskColor(d.risk_score)}">${d.profile||d.type}</span></div>
    <div class="det-row"><span class="det-label">City</span><span>${d.city||'—'}</span></div>
    <div class="det-row"><span class="det-label">Bank</span><span>${d.bank||'—'}</span></div>
    <div class="det-row"><span class="det-label">Balance</span><span class="inr">${inr(d.balance||0)}</span></div>
    ${d.monthly_salary?`<div class="det-row"><span class="det-label">Salary/mo</span><span class="inr">${inr(d.monthly_salary)}</span></div>`:''}
    ${d.annual_turnover?`<div class="det-row"><span class="det-label">Turnover</span><span class="inr">${inr(d.annual_turnover)}</span></div>`:''}
    ${d.occupation?`<div class="det-row"><span class="det-label">Occupation</span><span>${d.occupation}</span></div>`:''}
    ${d.sector?`<div class="det-row"><span class="det-label">Sector</span><span>${d.sector}</span></div>`:''}
    <div class="det-row"><span class="det-label">TXs</span><span>${out.length+inp.length} total / ${flagC} flagged</span></div>
    <div style="margin-top:8px">
      <div style="font-size:.6rem;color:var(--muted);margin-bottom:4px">Risk Score</div>
      <div class="rbar-wrap"><div class="rbar"><div class="rbar-fill" style="width:${d.risk_score*100}%;background:${riskColor(d.risk_score)}"></div></div><span style="color:${riskColor(d.risk_score)};font-weight:700;font-size:.75rem">${(d.risk_score*100).toFixed(0)}%</span></div>
    </div>
    <div style="margin-top:8px">
      <div style="font-size:.6rem;color:var(--muted);margin-bottom:4px">PageRank</div>
      <div class="rbar-wrap"><div class="rbar"><div class="rbar-fill" style="width:${d.pagerank*100}%;background:var(--accent)"></div></div><span style="color:var(--accent);font-size:.7rem">${d.pagerank.toFixed(4)}</span></div>
    </div>`;
}

function resetZoom(){
  d3.select('#graph-svg').transition().duration(400).call(zoomB.transform,d3.zoomIdentity);
}

// ── TX table ───────────────────────────────────────────────────────────────
function filterTx(mode){
  txFilter=mode;
  ['all','flagged','salary','b2b','susp'].forEach(m=>{
    const el=document.getElementById('tf-'+m);
    if(el) el.classList.toggle('active',m===mode||(m==='salary'&&mode==='SALARY')||(m==='b2b'&&mode==='B2B')||(m==='susp'&&mode==='SUSPICIOUS'));
  });
  document.getElementById('tf-all').classList.toggle('active',mode==='all');
  document.getElementById('tf-flagged').classList.toggle('active',mode==='flagged');
  renderTxTable();
}

function sortTx(){txSortAmt=!txSortAmt;renderTxTable();}

function renderTxTable(){
  const ds=getDS();
  let txs=ds.transactions;
  const q=(document.getElementById('tx-search')?.value||'').trim().toLowerCase();
  if(txFilter==='flagged') txs=txs.filter(t=>t.flagged);
  else if(txFilter!=='all') txs=txs.filter(t=>t.category===txFilter);
  if(q) txs=txs.filter(t=>[
    t.id,t.source,t.target,t.mode,t.category,t.note,t.timestamp
  ].some(v=>String(v||'').toLowerCase().includes(q)));
  if(txSortAmt) txs=[...txs].sort((a,b)=>b.amount-a.amount);
  document.getElementById('tx-tbody').innerHTML=txs.slice(0,200).map(tx=>`<tr>
    <td style="color:var(--muted);font-size:.62rem">${tx.id}</td>
    <td style="font-size:.68rem">${tx.source}</td>
    <td style="font-size:.68rem">${tx.target}</td>
    <td style="font-weight:700;color:var(--warn)">${inr(tx.amount)}</td>
    <td style="color:var(--muted)">${tx.mode||'—'}</td>
    <td><span class="cat-pill cat-${tx.category||''}">  ${(tx.category||'').replace('_',' ')}</span></td>
    <td style="color:var(--muted);font-size:.65rem;max-width:160px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${tx.note||'—'}</td>
    <td style="color:var(--muted);font-size:.62rem">${(tx.timestamp||'').slice(0,10)}</td>
    <td><span class="flag-pill ${tx.flagged?'flagged':'clean'}">${tx.flagged?'⚠ FLAGGED':'✓ CLEAN'}</span></td>
  </tr>`).join('');
}

// ── Compare tab ─────────────────────────────────────────────────────────────
function buildCompare(){
  const container = document.getElementById('vol-chart');
  container.innerHTML='';
  const W=container.parentElement.clientWidth-32, H=140;
  const svg=d3.select(container).append('svg').attr('width',W).attr('height',H);

  const profiles = ['salaried','business','hawala'];
  const labels = ['Salaried','Business','Hawala'];
  const colors = ['#10b981','#f59e0b','#ef4444'];

  const data = profiles.map(p=>{
    const ds=INDIA_DATASETS[p];
    const normal=ds.transactions.filter(t=>!t.flagged);
    const flagged=ds.transactions.filter(t=>t.flagged);
    return {
      normal:normal.length?normal.reduce((s,t)=>s+t.amount,0)/normal.length:0,
      flagged:flagged.length?flagged.reduce((s,t)=>s+t.amount,0)/flagged.length:0
    };
  });

  const maxV=Math.max(...data.flatMap(d=>[d.normal,d.flagged]));
  const bW=W/(profiles.length*2+profiles.length+1);
  const maxH=H-40;

  profiles.forEach((p,i)=>{
    const x0=(i*(bW*3+bW));
    ['normal','flagged'].forEach((k,j)=>{
      const h=data[i][k]/maxV*maxH;
      svg.append('rect')
        .attr('x',x0+j*bW+bW*(j===1?.5:0)).attr('y',maxH-h+10)
        .attr('width',bW*.85).attr('height',h)
        .attr('fill',j===0?colors[i]:colors[i]).attr('opacity',j===0?.4:.9)
        .attr('rx',2);
    });
    svg.append('text').attr('x',x0+bW).attr('y',H-5)
      .attr('text-anchor','middle').style('fill',colors[i]).style('font-size','.62rem').text(labels[i]);
  });

  svg.append('text').attr('x',W-5).attr('y',14).attr('text-anchor','end')
    .style('fill','#64748b').style('font-size','.58rem').text('Light=Normal Avg · Dark=Flagged Avg');
}

// ── Init ───────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded',()=>{
  renderAll();
});
