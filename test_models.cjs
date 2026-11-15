const {test}=require('node:test'),assert=require('node:assert/strict');
const {commonComposite}=require('./web/models.js');
const {categoryModels,defaultModels}=require('./web/models.js');
const {shortModelLabel,menuLabels}=require('./web/models.js');
test('compact menu labels preserve search, reasoning and exact versions',()=>{
 assert.equal(shortModelLabel({name:'claude-sonnet-4-6-search'}),'Sonnet 4.6 (Search)');
 assert.equal(shortModelLabel({name:'gemini-3.1-pro-grounding'}),'Gemini 3.1 Pro (Web)');
 assert.equal(shortModelLabel({name:'gpt-5.2-search-non-reasoning'}),'GPT-5.2 (Search) (No reasoning)');
 assert.equal(shortModelLabel({name:'GPT-6 Astra (Max)'}),'GPT-6 Astra (Max)');
 assert.equal(shortModelLabel({name:'Claude 3.5 Sonnet (20241022)'}),'3.5 Sonnet (20241022)');
 const models=[{name:'Claude Sonnet 4',provider:'anthropic'},{name:'Sonnet 4',provider:'other'}];
 assert.equal(new Set(menuLabels(models)).size,2);
});
test('category switch changes eligible models and scored tests',()=>{
  const code={id:'code',provider:'a',...m({webdev:90})}, image={id:'image',provider:'b',...m({text_to_image:70})};
  assert.deepEqual(categoryModels([code,image],['webdev']),[code]);
  assert.deepEqual(categoryModels([code,image],['text_to_image','image_edit']),[image]);
  assert.deepEqual(commonComposite([code],{webdev:1},1).values,[90]);
  assert.deepEqual(commonComposite([code],{text_to_image:.5,image_edit:.5},1).values,[null]);
});
test('defaults prefer coverage and preserve exact version IDs',()=>{
  const models=[{id:'v1',provider:'a',...m({gen:100})},{id:'v2',provider:'a',...m({gen:60,edit:80})},{id:'v3',provider:'b',...m({gen:50,edit:70})}];
  assert.deepEqual(defaultModels(models,['gen','edit']),['v2','v3','v1']);
});
const m=scores=>({scores:Object.fromEntries(Object.entries(scores).map(([k,v])=>[k,{percentile:v}]))});
test('average uses identical shared tests and applies weights',()=>{
  const r=commonComposite([m({code:100,image:0,extra:99}),m({code:0,image:100})],{code:1,image:.5,extra:1});
  assert.deepEqual(r.common,['code','image']);assert.equal(r.values[0],100/1.5);assert.equal(r.values[1],50/1.5);
});
test('missing data does not become zero and one shared test has no aggregate',()=>{
  const r=commonComposite([m({code:50,image:null}),m({code:100,image:80})],{code:1,image:1});
  assert.deepEqual(r.values,[null,null]);assert.deepEqual(r.common,['code']);
});
test('rendering category changes table, choices, and restores prior selection',()=>{
  const vm=require('node:vm'),fs=require('node:fs');
  class Element {
    constructor(tag,text){this.tag=tag;this.textContent=text;this.children=[];this.dataset={};}
    append(...nodes){this.children.push(...nodes);}
    replaceChildren(){this.children=[];}
    querySelector(tag){return this.children.find(x=>x.tag===tag);}
  }
  const box=new Element('section');
  const model=(id,group)=>({id,name:id,provider:id,source_labels:[id],scores:{[group]:{percentile:80,raw:1200,published_on:'2026-11-02'}}});
  const context=vm.createContext({URLSearchParams,location:{search:''},lang:'en',category:'coding',
    $:()=>box,el:(...args)=>new Element(...args),syncSelection:()=>{},
    evidenceLabels:{en:{code:'Coding',image:'Images'}},
    data:{categories:[{id:'coding',name:{en:'Coding'}},{id:'images',name:{en:'Images'}}],
      evidence:{category_groups:{coding:['code'],images:['image']},groups:[{id:'code'},{id:'image'}]},
      model_comparison:{weights:{code:1,image:1},models:[model('c1','code'),model('c2','code'),model('i1','image'),model('i2','image')]}}});
  vm.runInContext(fs.readFileSync('./web/models.js','utf8')+'\nrenderApiCatalog=()=>{};renderModels();',context);
  assert.match(box.querySelector('h2').textContent,/^Coding .* model comparison$/);
  vm.runInContext("modelSelection=['c2','c1',''];category='images';renderModels();",context);
  assert.match(box.querySelector('h2').textContent,/^Images .* model comparison$/);
  assert.equal(vm.runInContext('modelSelection.join(",")',context),'i1,i2,');
  vm.runInContext("category='coding';renderModels();",context);
  assert.equal(vm.runInContext('modelSelection.join(",")',context),'c2,c1,');
  vm.runInContext("data.model_comparison.weights.extra=1;data.model_comparison.models.filter(m=>m.id.startsWith('c')).forEach((m,i)=>m.scores.extra={percentile:20+i*40});renderModels();",context);
  const texts=n=>[n.textContent,...n.children.flatMap(texts)];
  assert.ok(texts(box).includes('Weighted average across shared tests'));
  assert.ok(texts(box).includes('50.0 / 100'));
  vm.runInContext("modelSelection=['c1','c2',''];data.model_comparison.models.push({...data.model_comparison.models[1],id:'c3',name:'c3'});renderModels();",context);
  const selectorGrid=()=>box.children.find(n=>n.tag==='div'&&n.children[0]?.children[0]?.tag==='label');
  const company=selectorGrid().children[0].children[0].children[0];
  company.value='c2';company.onchange();
  assert.equal(vm.runInContext('modelSelection[0]',context),'c3','company change selects an unused model');
  const modelSelect=selectorGrid().children[0].children[1].children[0];
  assert.deepEqual(modelSelect.children.map(n=>n.value),['c2','c3']);
  assert.equal(modelSelect.children[0].disabled,true,'already selected model cannot be duplicated');
  const third=selectorGrid().children[2];
  assert.equal(third.children[1].children[0].disabled,true);
  third.children[0].children[0].value='c1';third.children[0].children[0].onchange();
  assert.equal(vm.runInContext('modelSelection[2]',context),'c1');
  const clear=selectorGrid().children[2].children[0].children[0];clear.value='';clear.onchange();
  assert.equal(vm.runInContext('modelSelection[2]',context),'');
});
