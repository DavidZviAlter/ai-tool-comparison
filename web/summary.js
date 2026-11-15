'use strict';
function categoryLeaders(catalog, task) {
  const groups=catalog.evidence.category_groups[task]||[],weights=catalog.model_comparison.weights;
  const candidates=catalog.model_comparison.models.filter(m=>groups.length&&groups.every(g=>Number.isFinite(m.scores[g]?.percentile)));
  const total=groups.reduce((n,g)=>n+weights[g],0);
  const ranked=candidates.map(model=>({model,score:groups.reduce((n,g)=>n+model.scores[g].percentile*weights[g],0)/total})).sort((a,b)=>b.score-a.score);
  return ranked.filter(r=>Math.abs(r.score-ranked[0].score)<1e-9);
}
function freeSuggestions(catalog,task) {
  const features=catalog.categories.find(c=>c.id===task).features;
  // Access is a recommendation basis, not a proxy for benchmark performance.
  const rows=catalog.plans.filter(p=>p.is_free).map(plan=>({plan,
    included:features.filter(f=>plan.capabilities[f].status==='available').length,
    limited:features.filter(f=>plan.capabilities[f].status==='limited').length,
    unknown:features.filter(f=>plan.capabilities[f].status==='unknown').length}));
  rows.sort((a,b)=>b.included-a.included||b.limited-a.limited);
  const top=rows[0];return top&&(top.included||top.limited)?rows.filter(r=>r.included===top.included&&r.limited===top.limited):[];
}
if(typeof module!=='undefined')module.exports={categoryLeaders,freeSuggestions};
let comparisonMode='models';
function showComparisonMode(mode){
  comparisonMode=mode;
  $('model-comparison').hidden=mode!=='models';$('plan-comparison').hidden=mode!=='plans';
  ['models','plans'].forEach(m=>$('mode-'+m).setAttribute('aria-pressed',String(mode===m)));
}
function renderSummary(){
  $('summary-title').textContent='Find your edge.';
  $('summary-note').textContent='Four tasks. A leading model and a free starting point for each.';
  $('free-title').textContent='Start for free';
  $('free-note').textContent='Free options by task';
  $('mode-models').textContent='Models & scores';$('mode-plans').textContent='Tools & plans';
  $('detail-label').textContent='Sources, methodology & specifications';
  const labels={everyday:'Everyday work',coding:'Coding',images:'Images',research:'Research'};
  const taskCards={};
  for(const free of [false,true]){
    const box=$(free?'free-summary':'overall-summary');box.replaceChildren();
    for(const task of data.categories){
      const card=el('article',undefined,free?'free-pick':'summary-card');card.dataset.task=task.id;
      if(free){card.append(el('p','START FOR FREE','free-label'));}
      else{const top=el('div',undefined,'task-heading'),icon=el('span',({everyday:'◇',coding:'</>',images:'✳',research:'⌕'})[task.id],'task-symbol');icon.setAttribute('aria-hidden','true');top.append(icon,el('p',labels[task.id]||task.name.en,'eyebrow'));card.append(top,el('p','BENCHMARK LEADER','leader-label'));taskCards[task.id]=card;}
      const picks=free?freeSuggestions(data,task.id):categoryLeaders(data,task.id);
      if(!picks.length){card.append(el('h3','More evidence needed'));}
      else if(free){
        card.append(el('h3',picks.map(r=>data.products.find(p=>p.id===r.plan.product_id).name).join(' / ')));
        const models=[...new Set(picks.map(r=>r.plan.independent_review?.reported_model).filter(Boolean))];
        if(models.length)card.append(el('p',models.join(' / '),'summary-version'));
        if(picks.some(r=>r.unknown))card.append(el('span','Partial evidence','badge'));
      }else{
        const brands={openai:'OpenAI',anthropic:'Claude',google:'Gemini',perplexity:'Perplexity'};
        card.append(el('h3',[...new Set(picks.map(r=>brands[r.model.provider.toLowerCase()]||r.model.provider))].join(' / ')));
        card.append(el('p',picks.map(r=>r.model.name).join(' / '),'summary-version'));
        card.append(el('span',picks.length>1?'Joint #1':'#1 in task','rank-badge'));
      }
      const button=el('button',free?'Explore free plans':'Compare models');button.setAttribute('aria-label','Compare '+labels[task.id]+(free?' free plans':' models'));
      button.onclick=()=>{
        category=task.id;budget=free?'free':'all';
        if(free){const ids=[...picks.map(r=>r.plan.id),...data.plans.filter(p=>p.is_free).map(p=>p.id)];selected=[...new Set(ids)].slice(0,3);while(selected.length<3)selected.push('');}
        else if(picks.length){modelCategory=null;categorySelections[task.id]=[picks[0].model.id,...defaultModels(categoryModels(data.model_comparison.models,data.evidence.category_groups[task.id]),data.evidence.category_groups[task.id]).filter(id=>id&&id!==picks[0].model.id)].slice(0,3);}
        comparisonMode=free?'plans':'models';render();$('comparison-area').scrollIntoView({behavior:'smooth',block:'start'});
      };card.append(button);if(free)taskCards[task.id].append(card);else box.append(card);
    }
  }
  ['models','plans'].forEach(mode=>$('mode-'+mode).onclick=()=>showComparisonMode(mode));
  showComparisonMode(comparisonMode);
}

function appendPlanModelRow(addRow){
 const he=lang==='he';
 addRow(he?'מודל שדווח למסלול':'Reported plan model',(td,p)=>{
  const r=p.independent_review;
  td.append(el('span',r?r.reported_model:(p.published_model_labels?.join(' / ')||(he?'בחירה אוטומטית לפי הבקשה':'Automatically selected for the request'))));
  td.append(sourceLink(r?.source_id||p.model_labels_source_id||p.source_id));
  if(p.model_label_conflict){td.append(el('p',he?'יש אי־התאמה: עמוד המחירים הרשמי מציין GPT-6, ומרכז העזרה מציין GPT-5.6 Luna.':'Source discrepancy: official pricing names GPT-6; the Free FAQ names GPT-5.6 Luna.'));td.append(sourceLink('openai-free'),sourceLink('openai'));}
 });
}
function appendIndependentRows(addRow){
 const he=lang==='he';
 for(const field of ['feature_score','intelligence_index']){
  if(!selected.filter(Boolean).some(id=>Number.isFinite(data.plans.find(p=>p.id===id)?.independent_review?.[field])))continue;
  addRow(field==='feature_score'?(he?'AA: כיסוי יכולות':'Artificial Analysis: feature coverage'):(he?'AA: מדד אינטליגנציה כללי':'Artificial Analysis: general Intelligence Index'),(td,p)=>{
   const r=p.independent_review,v=r?.[field];
   td.append(el('span',Number.isFinite(v)?String(v)+(field==='feature_score'?' / 6':''):(he?'לא פורסם במקור שנאסף':'Not published in collected source')));
   if(r){td.append(el('p',he?'מדד כללי, לא ציון ביצועים בקטגוריה שנבחרה.':'General metric, not a score for the selected task.'),sourceLink(r.source_id),el('p',t('review')+' '+r.reviewed_on));}
  });
 }
}

function appendUsageLimitsRow(addRow){
 if(!selected.filter(Boolean).some(id=>data.plans.find(p=>p.id===id)?.usage_limits))return;
 addRow('Usage limits',(td,p)=>{
  const usage=p.usage_limits;
  td.append(el('span',usage?.note||'See provider limits'));
  if(usage)td.append(el('p','Reviewed '+usage.reviewed_on),sourceLink(usage.source_id));
 });
}
