// ── FraudScope India — D3 Chart Rendering ─────────────────────────────────

function buildCharts(ds){
  const riskDist = {low:0,med:0,high:0};
  ds.accounts.forEach(a=>{
    if(a.risk_score<.4)riskDist.low++;
    else if(a.risk_score<.7)riskDist.med++;
    else riskDist.high++;
  });

  const profDist = {};
  ds.accounts.forEach(a=>{const p=a.profile||a.type;profDist[p]=(profDist[p]||0)+1;});

  renderDonut('#chart-risk',[
    {label:'Low', value:riskDist.low, color:'#10b981'},
    {label:'Medium', value:riskDist.med, color:'#f59e0b'},
    {label:'High', value:riskDist.high, color:'#ef4444'},
  ]);

  const profColors = {
    salaried:'#10b981', employer:'#6366f1', merchant:'#8b5cf6',
    businessman:'#f59e0b', government:'#06b6d4', shell:'#f59e0b',
    hawala_agent:'#ef4444', hawala_operator:'#ef4444', benami:'#dc2626',
    front_business:'#f97316', legitimate:'#10b981'
  };
  renderDonut('#chart-profiles',
    Object.entries(profDist).map(([k,v])=>({label:k.replace('_',' '),value:v,color:profColors[k]||'#64748b'}))
  );
}

function renderDonut(sel, data){
  const container = document.querySelector(sel);
  container.innerHTML='';
  const W = container.parentElement.clientWidth-32, H=200;
  const R = Math.min(W,H)/2-8;
  const svg = d3.select(container).append('svg').attr('width',W).attr('height',H).style('display','block');
  const g = svg.append('g').attr('transform',`translate(${W/2},${H/2})`);
  const pie = d3.pie().value(d=>d.value)(data);
  const arc = d3.arc().innerRadius(R*.55).outerRadius(R);
  const arcH = d3.arc().innerRadius(R*.52).outerRadius(R+4);
  g.selectAll('path').data(pie).enter().append('path')
    .attr('d',arc).attr('fill',d=>d.data.color).attr('stroke','#05080f').attr('stroke-width',2)
    .style('cursor','pointer')
    .on('mouseover',function(){d3.select(this).attr('d',arcH)})
    .on('mouseout',function(){d3.select(this).attr('d',arc)});
  const total = data.reduce((s,d)=>s+d.value,0);
  g.append('text').attr('text-anchor','middle').attr('dy','-.1em')
    .style('fill','#e2e8f0').style('font-family','Syne').style('font-weight','800').style('font-size','1.4rem').text(total);
  g.append('text').attr('text-anchor','middle').attr('dy','1.1em')
    .style('fill','#64748b').style('font-size','.58rem').text('TOTAL');
  const leg=svg.append('g').attr('transform',`translate(6,${H-44})`);
  data.slice(0,4).forEach((d,i)=>{
    const r=leg.append('g').attr('transform',`translate(${i*(W/Math.min(data.length,4))},0)`);
    r.append('circle').attr('r',4).attr('cx',4).attr('cy',4).attr('fill',d.color);
    r.append('text').attr('x',11).attr('y',8).style('fill','#94a3b8').style('font-size','.56rem')
      .text(d.label.slice(0,10)+':'+d.value);
  });
}
