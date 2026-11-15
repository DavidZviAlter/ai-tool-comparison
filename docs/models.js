'use strict';
let modelSelection=[], modelCategory=null;
const categorySelections={};
function shortModelLabel(model){
  let name=model.name.replace(/^Claude\s+/i,'').replace(/^api-/i,'');
  if(!name.includes(' ')){
    name=name.replace(/^claude-/i,'').replace(/^(sonnet|opus|haiku)-(\d+)-(\d+)(?=-|$)/i,'$1-$2.$3');
    name=name.replace(/-non-reasoning$/i,' (No reasoning)').replace(/-grounding$/i,' (Web)').replace(/-search(?=\s|$)/i,' (Search)').replace(/-xhigh$/i,' (xHigh)');
    name=name.replace(/-/g,' ').replace(/^gpt /i,'GPT-').replace(/\b(sonnet|opus|haiku|gemini|flash|pro|sol|luna|terra|astra)\b/gi,s=>s[0].toUpperCase()+s.slice(1).toLowerCase());
  }
  return name;
}
function menuLabels(models){
  const labels=models.map(shortModelLabel);
  return labels.map((label,i)=>labels.filter(x=>x===label).length>1?models[i].name+' · '+models[i].provider:label);
}
function commonComposite(models,weights,minimum=2){
  const common=Object.keys(weights).filter(k=>models.every(m=>Number.isFinite(m.scores[k]?.percentile)));
  const denominator=common.reduce((n,k)=>n+weights[k],0);
  return {common,values:models.map(m=>common.length>=minimum?common.reduce((n,k)=>n+m.scores[k].percentile*weights[k],0)/denominator:null)};
}
function categoryModels(models, groups) {
  return models.filter(m=>groups.some(k=>Number.isFinite(m.scores[k]?.percentile)));
}
function defaultModels(models, groups) {
  const value=m=>groups.reduce((n,k)=>n+(m.scores[k]?.percentile??0),0)/groups.length;
  const ranked=[...models].sort((a,b)=>groups.filter(k=>Number.isFinite(b.scores[k]?.percentile)).length-groups.filter(k=>Number.isFinite(a.scores[k]?.percentile)).length||value(b)-value(a));
  const chosen=[];for(const m of ranked){if(!chosen.some(x=>x.provider===m.provider))chosen.push(m);if(chosen.length===3)break;}
  for(const m of ranked){if(chosen.length>=Math.min(3,models.length))break;if(!chosen.includes(m))chosen.push(m);}
  return [...chosen.map(m=>m.id),...Array(Math.max(0,3-chosen.length)).fill('')];
}
if(typeof module!=='undefined')module.exports={commonComposite,categoryModels,defaultModels,shortModelLabel,menuLabels};
function renderModels(){
  renderApiCatalog();
  renderPerformanceReview();
  const box=$('model-comparison');box.replaceChildren();const he=lang==='he',catalog=data.model_comparison;
  box.append(el('p',he?'השוואת ביצועים לפי גרסה':'COMPARE EXACT MODEL VERSIONS','eyebrow'),el('h2',he?'המודל, הגרסה והציון.':'The model. The version. The score.'));
  if(!catalog?.models?.length){box.append(el('p',he?'אין נתוני מודלים בקובץ.':'No model data in this snapshot.'));return;}
  const groupIds=data.evidence.category_groups[category]||[];
  const all=categoryModels(catalog.models,groupIds);
  const title=data.categories.find(c=>c.id===category)?.name[lang]||category;
  box.querySelector('h2').textContent=title+(he?' — השוואת גרסאות':' — model comparison');
  if(modelCategory!==category){
    if(modelCategory)categorySelections[modelCategory]=modelSelection;
    const requested=(new URLSearchParams(location.search).get('models')||'').split(',');
    const valid=ids=>ids.length<=3&&ids.filter(Boolean).length>=2&&new Set(ids.filter(Boolean)).size===ids.filter(Boolean).length&&ids.every(id=>!id||all.some(m=>m.id===id));
    modelSelection=categorySelections[category]||(!modelCategory&&valid(requested)?[...requested,...Array(Math.max(0,3-requested.length)).fill('')]:defaultModels(all,groupIds));
    if(!valid(modelSelection))modelSelection=defaultModels(all,groupIds);
    modelCategory=category;
  }
  if(all.length<2){box.append(el('p',he?'אין מספיק מודלים עם נתונים לקטגוריה זו.':'Not enough measured models in this category.'));return;}
  const selectors=el('div',undefined,'selectors');
  const companies=[...new Set(all.map(m=>m.provider))];
  const companyNames={openai:'OpenAI',anthropic:'Anthropic',google:'Google',perplexity:'Perplexity'};
  modelSelection.forEach((id,i)=>{
    const slot=el('div',undefined,'model-slot'),companyLabel=el('label','Company '+(i+1)),company=el('select');
    const chosen=all.find(m=>m.id===id),provider=chosen?.provider||'';
    const used=new Set(modelSelection.filter((value,j)=>j!==i&&value));
    if(i===2){const option=el('option','None');option.value='';company.append(option);}
    companies.forEach(value=>{
      const option=el('option',companyNames[value.toLowerCase()]||value);option.value=value;
      option.disabled=!all.some(m=>m.provider===value&&!used.has(m.id));company.append(option);
    });company.value=provider;
    const modelLabel=el('label','Model '+(i+1)),select=el('select');
    const choices=all.filter(m=>m.provider===provider),labels=menuLabels(choices);
    if(!provider){const option=el('option','Choose a company');option.value='';select.append(option);select.disabled=true;}
    choices.forEach((m,j)=>{const option=el('option',labels[j]);option.title=m.name;option.value=m.id;option.disabled=used.has(m.id);select.append(option);});select.value=id;
    company.onchange=()=>{
      const candidates=all.filter(m=>m.provider===company.value&&!used.has(m.id));
      modelSelection[i]=company.value?defaultModels(candidates,groupIds)[0]||'':'';
      renderModels();syncSelection();
    };
    select.onchange=()=>{modelSelection[i]=select.value;renderModels();syncSelection();};
    companyLabel.append(company);modelLabel.append(select);slot.append(companyLabel,modelLabel);selectors.append(slot);
  });box.append(selectors);
  const ids=modelSelection.filter(Boolean);
  if(new Set(ids).size!==ids.length){box.append(el('p',he?'בחרו מודלים שונים.':'Choose different model versions.'));return;}
  const models=ids.map(id=>all.find(m=>m.id===id));const weights=Object.fromEntries(groupIds.map(k=>[k,catalog.weights[k]]));const result=commonComposite(models,weights,1);
  box.append(el('p',he?'ציון יחסי 0–100, מנורמל בכל מבחן. הממוצע משתמש רק במבחנים המשותפים לכל המודלים שנבחרו. זה אינו אחוז דיוק או ציון למנוי.':'Relative 0–100 scores normalized within each test. The category score uses only tests in this category shared by every selected model. A single test is shown as a category score, not a multi-test average. It is not accuracy or a subscription score.','benchmark-intro'));
  const wrap=el('div',undefined,'table-wrap'),table=el('table'),head=el('thead'),tr=el('tr');
  [he?'מבחן':'Benchmark',...models.map(m=>m.name)].forEach(text=>{const th=el('th',text);th.scope='col';tr.append(th);});head.append(tr);table.append(head);const body=el('tbody');
  const row=(label,values,cls)=>{const r=el('tr',undefined,cls),th=el('th',label);th.scope='row';r.append(th);values.forEach((v,i)=>{const td=el('td',v);td.dataset.plan=models[i].name;r.append(td);});body.append(r);};
  for(const group of data.evidence.groups.filter(g=>groupIds.includes(g.id))){row(evidenceLabels[lang][group.id]||group.id,models.map(m=>{const s=m.scores[group.id];return Number.isFinite(s?.percentile)?s.percentile.toFixed(1)+' / 100\n'+(he?'דירוג מקור: ':'Source rating: ')+s.raw.toFixed(1)+'\n'+s.published_on:(he?'אין נתון':'No observation');}));}
  row(groupIds.length===1?(he?'ציון לקטגוריה':'Category score'):(he?'ממוצע משוקלל משותף':'Shared weighted average'),result.values.map(v=>v===null?(he?'דרושים לפחות שני מבחנים משותפים':'No shared test in this category'):v.toFixed(1)+' / 100'),'composite-row');
  const overall=commonComposite(models,catalog.weights,2);
  if(overall.common.length>=2&&overall.common.some(k=>!groupIds.includes(k))){
    row(he?'ממוצע משוקלל במבחנים המשותפים':'Weighted average across shared tests',overall.values.map(v=>v.toFixed(1)+' / 100'));
    box.append(el('p',(he?'הממוצע הרחב כולל רק מבחנים שבהם נמדדו כל המודלים שנבחרו: ':'The broader average includes only tests available for every selected model: ')+overall.common.map(k=>evidenceLabels[lang][k]||k).join(', ')+(he?'. הוא אינו מחליף את ציון הקטגוריה.':'. It does not replace the category score.'),'hint'));
  }
  table.append(body);wrap.append(table);box.append(wrap);box.append(el('p',(he?'כיסוי: ':'Coverage: ')+result.common.length+' / '+groupIds.length+(he?' מבחנים משותפים בקטגוריה':' shared tests in this category'),'hint'));
  box.append(el('p',(he?'מבחנים שנכללו בממוצע: ':'Tests included in the average: ')+(result.common.map(k=>evidenceLabels[lang][k]||k).join(', ')||'—'),'hint'));
  box.append(el('p',he?'100 מציין את המקום הגבוה ביותר בקבוצת ההשוואה של המבחן, לא דיוק מושלם. מובילים בקטגוריות שונות אינם בהכרח שווים בביצועים. כשאין לפחות שני מבחנים משותפים, לא מחושב ממוצע רחב.':'100 marks the highest rank in a test cohort, not perfect accuracy. Leaders in different categories are not necessarily equally capable. A broader average requires at least two shared tests.','hint'));
  const details=el('details'),summary=el('summary',he?'איך מחושב הציון?':'How is the score calculated?');
  details.append(summary,el('p',he?'כל מבחן מנורמל לאחוזון בתוך קבוצת הספקים שמוצגת כאן, עם אמצע דירוג במקרה של תיקו. משקל 1 לקוד, מחקר וטקסט; 0.5 ליצירת תמונות ו־0.5 לעריכה. המשקלים מחולקים בסכומם רק במבחנים המשותפים. שינוי הבחירה עשוי לשנות את קבוצת המבחנים ולכן גם את הממוצע. תאריכים שונים ומדגמי הצבעה משפיעים על ההשוואה; אי־הוודאות מופיעה בטבלאות המקור.':'Each test is normalized to a percentile within the displayed provider cohort, with midranks for ties. Weights: coding 1, research 1, text 1, image generation 0.5 and image editing 0.5. The weighted sum is divided by the shared weights only. Changing model selection can change test coverage and the average. Publication dates and voter samples differ; uncertainty intervals remain in the source tables.'));
  details.append(el('p',(he?'שמות כפי שנרשמו במקור: ':'Exact source labels: ')+models.map(m=>m.source_labels.join(' / ')).join(' · ')));box.append(details);
}

function renderApiCatalog(){
  let box=$('api-catalog');
  if(!box){box=el('section',undefined,'benchmarks');box.id='api-catalog';$('benchmarks').after(box);}
  box.replaceChildren();const he=lang==='he',api=data.api_catalog;
  box.append(el('h2',he?'מפרט ומחירי API':'API specifications & pricing'));
  box.append(el('p',he?'נתוני OpenRouter לפי מזהה מודל מדויק. מחירי שימוש ב־API, לא מחיר מנוי. מפרט אינו ציון איכות.':'OpenRouter metadata by exact model ID. API usage prices, not subscription prices. Specifications are not quality scores.','hint'));
  if(!api?.models?.length){box.append(el('p',he?'נתוני API טרם נאספו בהצלחה.':'API metadata has not yet been collected successfully.'));return;}
  const link=el('a','OpenRouter');link.href=api.url;link.target='_blank';link.rel='noopener noreferrer';box.append(link,el('p',api.retrieved_at));
  const label=el('label',he?'חיפוש מודל או ספק':'Search model or provider'),search=el('input');search.type='search';label.append(search);box.append(label);
  const wrap=el('div',undefined,'table-wrap');box.append(wrap);
  function draw(){
    wrap.replaceChildren();const query=search.value.toLowerCase();
    const rows=api.models.filter(m=>(category!=='images'||m.output_modalities.includes('image'))&&(m.id+' '+m.name).toLowerCase().includes(query));
    if(!rows.length){wrap.append(el('p',he?'אין רשומות מתאימות במקור.':'No matching records in this source.'));return;}
    const table=el('table'),head=el('thead'),hr=el('tr');
    const titles=he?['מודל / מזהה','חלון הקשר','פלט מרבי','קלט / פלט','קלט: דולר למיליון טוקנים','פלט: דולר למיליון טוקנים']:['Model / ID','Context tokens','Max output tokens','Input / output','Input USD / 1M tokens','Output USD / 1M tokens'];
    titles.forEach(x=>{const th=el('th',x);th.scope='col';hr.append(th);});head.append(hr);table.append(head);
    const body=el('tbody'),fmt=x=>Number.isFinite(x)?x.toLocaleString('en-US',{maximumFractionDigits:6}):'—';
    rows.forEach(m=>{const tr=el('tr');[m.name+'\n'+m.id,fmt(m.context_tokens),fmt(m.output_tokens),m.input_modalities.join(', ')+' → '+m.output_modalities.join(', '),fmt(m.input_usd_per_million),fmt(m.output_usd_per_million)].forEach(x=>tr.append(el('td',x)));body.append(tr);});table.append(body);wrap.append(table);
  }
  search.oninput=draw;draw();
}

function renderPerformanceReview(){
 const box=$('performance-review');if(!box||!data.performance_review)return;
 box.replaceChildren();
 box.append(el('p','Artificial Analysis API tests. Results depend on the configuration; they do not measure app or subscription speed.','hint'));
 const wrap=el('div',undefined,'table-wrap'),table=el('table'),head=el('thead'),hr=el('tr');
 ['Tested model','Output (tokens/s)','First answer (s)','Source'].forEach(label=>{const th=el('th',label);th.scope='col';hr.append(th);});head.append(hr);table.append(head);
 const body=el('tbody');
 data.performance_review.forEach(record=>{
  const row=el('tr'),name=el('th',record.model+(record.deprecated?' · Legacy':''));name.scope='row';row.append(name,el('td',String(record.output_tokens_per_second)),el('td',String(record.first_answer_seconds)));
  const td=el('td');td.append(sourceLink(record.source_id),el('p','Reviewed '+record.reviewed_on));row.append(td);body.append(row);
 });table.append(body);wrap.append(table);box.append(wrap,el('p','Higher output speed is faster; lower first-answer time is faster. First-answer time includes reasoning before the answer.','hint'));
}
