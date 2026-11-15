const {test}=require('node:test'),assert=require('node:assert/strict');
const {categoryLeaders,freeSuggestions}=require('./web/summary.js');
test('full page renders eight overview cards and opens a free-only comparison',()=>{
 const fs=require('node:fs'),vm=require('node:vm'),nodes=new Map();
 class E {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attributes={};this.value='';}
  set id(v){this._id=v;nodes.set(v,this);}get id(){return this._id;}
  append(...n){this.children.push(...n);}after(){}replaceChildren(){this.children=[];}
  setAttribute(k,v){this.attributes[k]=v;}scrollIntoView(){}
  get options(){return this.children;}
  querySelector(tag){return this.children.find(n=>n.tagName===tag.toUpperCase());}
 }
 const html=fs.readFileSync('./web/index.html','utf8');
 for(const m of html.matchAll(/<([a-z]+)[^>]*\bid="([^"]+)"/g)){assert.ok(!nodes.has(m[2]),'duplicate ID '+m[2]);const e=new E(m[1]);e.id=m[2];}
 ['all','free','paid'].forEach(value=>{const o=new E('option');o.value=value;nodes.get('budget').append(o);});
 const document={getElementById:id=>nodes.get(id),createElement:tag=>new E(tag),createTextNode:text=>({textContent:text}),documentElement:{},querySelectorAll:q=>q==='.stats b'?[new E('b'),new E('b')]:[]};
 const ctx=vm.createContext({document,window:{},URLSearchParams,location:{search:'?lang=he',protocol:'file:'},localStorage:{getItem:()=>'he'},setTimeout});
 vm.runInContext(fs.readFileSync('./docs/data.js','utf8'),ctx);
 for(const name of ['evidence','fit','models','summary','app'])vm.runInContext(fs.readFileSync('./web/'+name+'.js','utf8'),ctx);
 assert.equal(nodes.get('overall-summary').children.length,4);assert.equal(nodes.get('free-summary').children.length,0);assert.ok(nodes.get('overall-summary').children.every(c=>c.children.at(-1).className==='free-pick'));
 assert.equal(document.documentElement.lang,'en');assert.equal(document.documentElement.dir,'ltr');assert.equal(nodes.has('language'),false);
 assert.equal(nodes.get('overall-summary').children[0].children[0].children[1].textContent,'Everyday work');
 assert.equal(vm.runInContext('category',ctx),'everyday');
 assert.equal(nodes.get('plan-comparison').hidden,true);
 assert.equal(vm.runInContext('(()=>{let n=0;appendIndependentRows(()=>n++);return n;})()',ctx),0,'hide metrics when all selected paid plans lack values');
 nodes.get('overall-summary').children[0].children.at(-1).children.at(-1).onclick();
 assert.equal(nodes.get('model-comparison').hidden,true);assert.equal(nodes.get('plan-comparison').hidden,false);
 assert.equal(vm.runInContext('selected.filter(Boolean).every(id=>data.plans.find(p=>p.id===id).is_free)',ctx),true);
 assert.equal(vm.runInContext('(()=>{let n=0;appendIndependentRows(()=>n++);return n;})()',ctx),0,'restricted metrics excluded from publication');
 assert.equal(nodes.has('plan-cards'),false);
 assert.equal(vm.runInContext("(()=>{let count=0;appendUsageLimitsRow((label,render)=>{if(label!=='Usage limits')throw Error('Missing label');for(const p of data.plans){const td=el('td');render(td,p);if(td.children[0].textContent!==p.usage_limits.note)throw Error('Missing limit');count++;}});return count;})()",ctx),8);
 vm.runInContext("category='images';selected=['perplexity-free','claude-free',''];renderTable();",ctx);
 const flatten=n=>[n,...(n.children||[]).flatMap(flatten)];
 const cells=flatten(nodes.get('tableWrap'));
 assert.equal(cells.filter(n=>n.textContent==='Sources disagree').length,2);
 assert.ok(cells.some(n=>n.href?.includes('10354781-generating-images')));
 assert.ok(cells.some(n=>n.href?.includes('11187416-which-perplexity')));
 nodes.get('mode-models').onclick();assert.equal(nodes.get('model-comparison').hidden,false);
});
test('category leaders use full shared coverage and preserve ties',()=>{
 const model=(id,scores)=>({id,scores:Object.fromEntries(Object.entries(scores).map(([k,v])=>[k,{percentile:v}]))});
 const data={evidence:{category_groups:{images:['gen','edit']}},model_comparison:{weights:{gen:.5,edit:.5},models:[model('incomplete',{gen:100}),model('a',{gen:80,edit:60}),model('b',{gen:70,edit:70})]}};
 assert.deepEqual(categoryLeaders(data,'images').map(x=>x.model.id),['a','b']);
 assert.equal(categoryLeaders(data,'images')[0].score,70);
 data.model_comparison.models=[model('incomplete',{gen:100})];assert.deepEqual(categoryLeaders(data,'images'),[]);
});
test('free suggestions exclude paid plans and do not invent an unknown winner',()=>{
 const plan=(id,status,is_free=true)=>({id,is_free,capabilities:{feature:{status}}});
 const data={categories:[{id:'coding',features:['feature']}],plans:[plan('paid','available',false),plan('unknown','unknown'),plan('limited','limited'),plan('included','available')]};
 assert.deepEqual(freeSuggestions(data,'coding').map(x=>x.plan.id),['included']);
 data.plans=[plan('unknown','unknown'),plan('none','not_included')];assert.deepEqual(freeSuggestions(data,'coding'),[]);
 data.plans=[plan('a','limited'),plan('b','limited')];assert.equal(freeSuggestions(data,'coding').length,2);
});
