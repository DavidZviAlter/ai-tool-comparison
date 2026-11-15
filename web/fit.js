'use strict';
// Capability access is intentionally not converted into a quality score.
function shortlist(catalog, task, budget) {
  const features = catalog.categories.find(c => c.id === task).features;
  return catalog.plans.filter(p => budget === 'all' || p.is_free === (budget === 'free')).map(plan => ({
    plan, facts: features.map(feature => ({feature, ...plan.capabilities[feature]}))
  }));
}
function selectionFromURL(catalog, search) {
  const q = new URLSearchParams(search), ids = (q.get('plans') || '').split(',');
  return {
    category: catalog.categories.some(c => c.id === q.get('task')) ? q.get('task') : 'everyday',
    budget: ['all','free','paid'].includes(q.get('budget')) ? q.get('budget') : 'all',
    selected: ids.length >= 2 && ids.length <= 3 && new Set(ids).size === ids.length && ids.every(id => catalog.plans.some(p => p.id === id)) ? [...ids, ...Array(3-ids.length).fill('')] : ['chatgpt-plus','claude-pro','gemini-google-ai-pro']
  };
}
if (typeof module !== 'undefined') module.exports = {shortlist, selectionFromURL};
const finderText = {
  en: {title:'02 / Explore plans for this task',note:'A shortlist by recorded access, not a quality ranking. Limited access may be enough for your task; unknown means we have not verified it.',all:'All plans',free:'Free plans',paid:'Paid plans',add:'Add to comparison',remove:'Remove',selected:'Selected',full:'Compare up to three plans. Remove one first.',minimum:'Keep at least two plans in the comparison.',share:'Copy comparison link',export:'Export CSV',copied:'Comparison link copied.',copyFailed:'Copy the comparison URL from your address bar.',local:'Share links are available on the hosted site.',exported:'Comparison exported.',budget:'Plan budget',unknown:'Not verified'},
  he: {title:'02 / מסלולים למשימה שלך',note:'רשימה לפי גישה ליכולות, לא דירוג איכות. גישה מוגבלת עשויה להספיק; מידע שלא אומת מסומן בנפרד.',all:'כל המסלולים',free:'מסלולים חינמיים',paid:'מסלולים בתשלום',add:'הוספה להשוואה',remove:'הסרה',selected:'נבחר',full:'אפשר להשוות עד שלושה מסלולים. יש להסיר אחד קודם.',minimum:'יש להשאיר לפחות שני מסלולים בהשוואה.',share:'העתקת קישור להשוואה',export:'ייצוא CSV',copied:'הקישור הועתק.',copyFailed:'אפשר להעתיק את הקישור משורת הכתובת.',local:'שיתוף קישור זמין באתר המפורסם.',exported:'ההשוואה יוצאה.',budget:'תקציב למסלול',unknown:'לא אומת'}
};
let budget='all';
function syncSelection() {
  if (location.protocol === 'file:') return;
  const q=new URLSearchParams({task:category,budget,plans:selected.filter(Boolean).join(','),models:typeof modelSelection==='undefined'?'':modelSelection.filter(Boolean).join(','),lang,differences:String($('differences').checked)});
  try {history.replaceState(null,'',location.pathname+'?'+q+location.hash);} catch {}
}
function renderFinder() {
  const w=finderText[lang];
  $('budget').setAttribute('aria-label',w.budget);$('budget-label').textContent=w.budget;
  [...$('budget').options].forEach(o=>o.textContent=w[o.value]);$('budget').value=budget;
  $('share').textContent=w.share;$('export').textContent=w.export;$('action-status').textContent='';
}
function applyBudget(){
  const allowed=data.plans.filter(p=>budget==='all'||p.is_free===(budget==='free')).map(p=>p.id);
  selected=[...new Set([...selected.filter(id=>allowed.includes(id)),...allowed])].slice(0,3);
  while(selected.length<3)selected.push('');
}
function exportComparison() {
  const rows=[['Product / plan','Task','Capability','Availability','Notes','Source','Reviewed on']];
  const features=data.categories.find(c=>c.id===category).features;
  selected.filter(Boolean).forEach(id=>{const p=data.plans.find(p=>p.id===id);features.forEach(f=>{const fact=p.capabilities[f];rows.push([name(p),category,f,fact.status,fact.note,(fact.conflicting_source_ids||[fact.source_id]).map(id=>data.sources.find(s=>s.id===id)?.url||'').join(' | '),fact.reviewed_on||p.verified_on]);});});
  const quote=v=>'"'+String(v).replace(/^(?:[\t\r\n]|\s*[=+@-])/,"'$&").replaceAll('"','""')+'"';
  const blob=new Blob(['\ufeff'+rows.map(r=>r.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=el('a');
  a.href=url;a.download='ai-tool-comparison-'+category+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('action-status').textContent=finderText[lang].exported;
}
function initializeFinder() {
  const order=['everyday','coding','images','research'];data.categories.sort((a,b)=>order.indexOf(a.id)-order.indexOf(b.id));
  const state=selectionFromURL(data,location.search);category=state.category;selected=state.selected;budget=state.budget;applyBudget();
  const q=new URLSearchParams(location.search);lang='en';$('differences').checked=q.get('differences')==='true';
  words.en.title='What’s the best AI tool\nfor the job?';words.en.snapshot='Source snapshot';words.en.refresh='Reload published data';words.en.footer='For independent educational purposes only · No affiliation with listed providers';
  Object.assign(words.he,{
    method:'איך משווים',eyebrow:'כלי AI, עם הקשר',title:'איזה כלי AI הכי מתאים\nלמשימה שלך?',intro:'השוואת יכולות, מגבלות וראיות כדי לבחור בהתאם למשימה.',snapshot:'תמונת הנתונים שפורסמה',products:'מוצרים',plans:'מסלולים',refresh:'טעינה מחדש של הנתונים',task:'01 / על מה עובדים?',scope:'מסלול חינמי ומסלול בתשלום לכל מוצר',yourComparison:'ההשוואה שלך',differences:'רק הבדלים בזמינות',choose:'בחרו שניים או שלושה מסלולים. היכולות מתארות גישה, לא ביצועים.',noWinner:'אין מנצח ללא ראיות בנות השוואה.',noWinnerNote:'תוצאות המבחנים עדיין אינן משויכות למסלולים. מידע חסר אינו נחשב לאפס.',methodEyebrow:'מאחורי ההשוואה',methodTitle:'לדעת מה משווים.',sourceTitle:'מקור לכל עובדה',sourceText:'היכולות מתבססות על תיעוד המוצרים הרשמי. מבחני המודלים מוצגים בנפרד עד לאימות ההתאמה למסלול.',limitsTitle:'מגבלות הנתונים',limitsText:'מחירים אזוריים ועריכת תמונות עדיין בבדיקה. עבודה יומיומית מכסה כרגע העלאת קבצים בלבד. נתונים בני יותר מ־30 יום מסומנים לבדיקה.',sources:'מקורות ותאריכי בדיקה',footer:'פרויקט לימודי עצמאי · ללא זיקה לספקים',review:'נבדק בתאריך',slot:'מסלול',none:'ללא מסלול שלישי',feature:'יכולת',price:'מחיר',free:'מסלול חינמי',unknownPrice:'המחיר האזורי לא אומת',quality:'ציון איכות',notMapped:'טרם שויך למבחן ביצועים',source:'מקור',available:'כלול בכפוף למגבלות',limited:'גישה מוגבלת',not_included:'לא כלול',unknown:'לא אומת',same:'לכל המסלולים זמינות זהה. כבו את הסינון להצגת הפרטים.',duplicate:'בחרו שניים או שלושה מסלולים שונים.',stale:'נדרשת בדיקה מחדש',local:'תצוגה מקומית: הנתונים מצורפים. רענון זמין באתר המפורסם.',updated:'הנתונים שפורסמו נטענו. לא בוצע מחקר חדש.',failed:'טעינת הנתונים נכשלה. הנתונים הקיימים נשמרו.',coding_workspace:'סביבת עבודה וכלי קוד',image_generation:'יצירת תמונות',image_editing:'עריכת תמונות',research_mode:'מצב מחקר',file_uploads:'העלאת קבצים'
  });
  // Preserve English source notes when no reviewed translation exists.
  Object.keys(notes).forEach(k=>{if(notes[k].includes('???'))delete notes[k];});
  Object.assign(evidenceLabels.he,{eyebrow:'ביצועים שנמדדו',title:'מה מראים המבחנים',intro:'תצורות מודל שנבדקו ב־Arena. אלו אינם ציונים למסלולים שבהשוואה והם אינם משתנים בבחירת מסלול.',scope:'מוצגות תוצאות זמינות עבור OpenAI, Google, Anthropic ו־Perplexity, מאותו תאריך פרסום בכל מבחן. ספקים חסרים אינם מדורגים אחרונים.',score:'דירוג Arena',model:'תצורה שנבדקה',range:'טווח אי־ודאות',votes:'הצבעות',date:'פורסם',rows:'תצורות בתחום',overlap:'טווח אי־הוודאות של המוביל חופף לטווח נוסף. הסדר אינו הכרעה באיכות.',caution:'מיון לפי האומדן שדווח; אין כאן מנצח לכל משימה.',more:'כל התצורות',none:'אין תצפיות בנות השוואה.',old:'תצפיות ישנות שהוסרו',quarantine:'רשומות שהועברו לבדיקה',attribution:'נתונים: Arena / lmarena-ai ברישיון CC BY 4.0. הנתונים סוננו לפי ספק, קטגוריה ותאריך, מוינו ועוגלו לתצוגה. אין חסות מטעם המקור.',source:'מקור הנתונים ↗',license:'רישיון ↗',revision:'גרסת המקור',limitations:'למבחנים סולמות שונים. אין למצע אותם או לפרש אותם כאחוזים.',text_to_image:'העדפה ביצירת תמונות',image_edit:'העדפה בעריכת תמונות',webdev:'העדפה בפיתוח אתרים',search_style_control:'העדפת תשובות חיפוש, בבקרת סגנון',text_style_control:'העדפת תשובות טקסט, בבקרת סגנון',researchNote:'נמדדת העדפה לתשובות חיפוש, לא דיוק מדעי או אמינות ציטוטים.',codingNote:'נמדדת העדפה בפיתוח אתרים, לא בכל תחומי התכנות.',everydayNote:'נמדדת העדפה לתשובות טקסט, לא לחוויית המוצר המלאה.',imageNote:'יצירה ועריכה הן בדיקות שונות. אין להשוות את הציונים ביניהן ישירות.'});
  const names={coding:'כתיבת קוד',images:'תמונות',research:'מחקר',everyday:'עבודה יומיומית'};data.categories.forEach(c=>c.name.he=names[c.id]);
  Object.assign(words.en,{"intro": "AI tools evolve faster than most of us can evaluate them. Which tool best fits the task—and when is a free plan enough? This project compares capabilities, usage limits and measured performance to help you decide when paying adds value.", "workflowEyebrow": "A DATA ANALYSIS PROJECT", "workflowTitle": "From a research question to a clearer choice.", "workflowIntro": "We turn scattered product information and benchmark results into structured comparisons, keeping every finding connected to its source.", "workflowCollectTitle": "01 / Collect", "workflowCollect": "Python retrieves Arena benchmark data. Official product documentation is reviewed to check what free and paid accounts actually include.", "workflowPrepareTitle": "02 / Prepare & validate", "workflowPrepare": "We organize model versions, plans, sources and dates in JSON, check for duplicates and invalid values, and keep missing information explicit. A failed update preserves the previous published file.", "workflowAnalyzeTitle": "03 / Analyze", "workflowAnalyze": "Benchmark results are normalized within each test. Weighted averages use only shared tests; plan capabilities and independent metrics stay clearly labeled so different kinds of evidence are not confused.", "workflowPublishTitle": "04 / Publish & maintain", "workflowPublish": "The Python updater generates one complete data.js file for the site. Replacing it in GitHub updates the comparisons after deployment. Reviewed plan facts keep their dates until they are checked again.", "workflowTools": "Tools used", "workflowStatus": "API specifications come from OpenRouter. Retrieval dates appear with the data; vendor-page reviews remain manual."});
  Object.assign(words.he,{"intro": "כלי ה־AI מתחדשים מהר מכפי שרובנו יכולים לבדוק אותם. איזה כלי מתאים למשימה שלנו, ומתי המסלול החינמי מספיק? הפרויקט משווה יכולות, מגבלות שימוש וביצועים שנמדדו, כדי לעזור לבחור כלי מתאים ולהבין מתי תשלום מוסיף ערך.", "workflowEyebrow": "פרויקט ניתוח נתונים", "workflowTitle": "משאלת מחקר לבחירה מבוססת יותר.", "workflowIntro": "אנחנו הופכים מידע מפוזר על מוצרים ותוצאות מבחנים להשוואות מסודרות, עם מקור ברור לכל ממצא.", "workflowCollectTitle": "01 / איסוף", "workflowCollect": "Python אוסף נתוני מבחנים מ־Arena. תיעוד רשמי והשוואות מסלולים עצמאיות נבדקים כדי להבין מה נכלל בפועל בחשבונות חינמיים ובתשלום.", "workflowPrepareTitle": "02 / הכנה ואימות", "workflowPrepare": "גרסאות מודלים, מסלולים, מקורות ותאריכים מאורגנים ב־JSON. אנחנו בודקים כפילויות וערכים לא תקינים ומשאירים מידע חסר מסומן. עדכון שנכשל שומר על קובץ הנתונים הקודם.", "workflowAnalyzeTitle": "03 / ניתוח", "workflowAnalyze": "תוצאות המבחנים מנורמלות בתוך כל מבחן. ממוצע משוקלל מחושב רק ממבחנים משותפים, ונתוני המסלולים והמדדים העצמאיים מסומנים בבירור כדי להבחין בין סוגי המידע.", "workflowPublishTitle": "04 / פרסום ותחזוקה", "workflowPublish": "סקריפט Python מייצר קובץ data.js מלא עבור האתר. לאחר פריסת האתר, החלפתו ב־GitHub מעדכנת את ההשוואות. נתוני מסלולים שנבדקו שומרים על תאריך הבדיקה עד לאימות מחודש.", "workflowTools": "הכלים שבהם אנחנו משתמשים", "workflowStatus": "חיבורי API: חיבור ל־OpenRouter מומש ונבדק, אך איסוף חי ממנו עדיין לא אומת כאן. בדיקת עמודי הספקים נעשית ידנית."});
  Object.assign(words.en,{limitsText:'Perplexity Free image access has conflicting sources. Regional subscription prices remain unverified. Limits and review dates appear in the plan comparison.',noWinner:'Read each score in context.',noWinnerNote:'Artificial Analysis provides general free-plan metrics. Arena tests model configurations; neither establishes a task-specific winner for every consumer plan.'});
  Object.assign(words.he,{limitsText:'רוב היכולות מתועדות. זמינות עריכת תמונות במסלולי Perplexity ומחירי מנויים אזוריים עדיין דורשים בירור. לכל נתון תאריך בדיקה.',noWinner:'כל ציון וההקשר שלו.',noWinnerNote:'Artificial Analysis מציג מדדים כלליים למסלולים חינמיים. Arena בוחן גרסאות מודלים; אלה אינם קובעים מנצח בכל משימה ובכל מסלול.'});
  $('budget').onchange=()=>{budget=$('budget').value;applyBudget();render();};
  $('export').onclick=exportComparison;
  $('share').onclick=async()=>{const w=finderText[lang];if(location.protocol==='file:'){$('action-status').textContent=w.local;return;}syncSelection();try{await navigator.clipboard.writeText(location.href);$('action-status').textContent=w.copied;}catch{$('action-status').textContent=w.copyFailed;}};
}
