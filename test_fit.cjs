const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {shortlist,selectionFromURL}=require('./web/fit.js');
const catalog=JSON.parse(fs.readFileSync(__dirname+'/data/catalog.json','utf8'));
test('budget filters keep all four providers without ranking unknown capabilities as zero',()=>{
  const missing=structuredClone(catalog);
  missing.plans.forEach(p=>p.capabilities.image_editing={status:'unknown',source_id:null,note:'Missing evidence fixture'});
  for(const budget of ['free','paid']){
    const rows=shortlist(missing,'images',budget);
    assert.equal(rows.length,4);
    assert.ok(rows.every(r=>r.plan.is_free===(budget==='free')));
    assert.ok(rows.every(r=>r.facts.some(f=>f.feature==='image_editing'&&f.status==='unknown')));
  }
});
test('share links restore two or three valid plans and the task and budget',()=>{
  assert.deepEqual(selectionFromURL(catalog,'?task=research&budget=free&plans=chatgpt-free,claude-free'),{category:'research',budget:'free',selected:['chatgpt-free','claude-free','']});
});
test('untrusted, duplicate, empty and excessive URL selections fall back safely',()=>{
  for(const query of ['?plans=bad,claude-free','?plans=chatgpt-free,chatgpt-free','?plans=chatgpt-free','?plans=chatgpt-free,claude-free,gemini-free,perplexity-free','?plans=,']){
    const state=selectionFromURL(catalog,query+'&task=bad&budget=bad');
    assert.equal(state.category,'everyday');assert.equal(state.budget,'all');assert.equal(new Set(state.selected).size,3);assert.ok(state.selected.every(id=>catalog.plans.some(p=>p.id===id)));
  }
});
