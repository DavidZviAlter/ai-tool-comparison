"""Generate a readable report; no quality rankings."""
import json
from pathlib import Path
from compare import validate_catalog
root=Path(__file__).parent
d=json.loads((root/'data/catalog.json').read_text(encoding='utf-8'))
validate_catalog(d)
labels={'available':'כלול בכפוף למגבלות','limited':'מוגבל','not_included':'לא כלול','unknown':'טרם אומת'}
features={'coding_workspace':'כלי תכנות','image_generation':'יצירת תמונות','image_editing':'עריכת תמונות','research_mode':'מצב מחקר','file_uploads':'העלאת קבצים'}
products={p['id']:p['name'] for p in d['products']}
sources={s['id']:s['url'] for s in d['sources']}
lines=['# Yedavio — השוואת יכולות ראשונה','','תאריך בדיקה: '+d['reviewed_on'],'','ארבעה מוצרים, מסלול חינמי ומסלול בתשלום לכל מוצר. מסלולים נוספים אינם מכוסים עדיין.','', '**זמינות יכולות לפי הספקים אינה דירוג איכות.** טרם אומת אינו אומר שאין יכולת. כלי התכנות שונים בהיקפם; יש לקרוא את ההערות.','', '| מוצר ומסלול | '+' | '.join(features.values())+' |','| --- | '+' | '.join(['---']*len(features))+' |']
for p in d['plans']:
 lines.append('| '+products[p['product_id']]+' — '+p['name']+' | '+' | '.join(labels[p['capabilities'][f]['status']] for f in features)+' |')
for p in d['plans']:
 lines+=['','## '+products[p['product_id']]+' — '+p['name'],'','מסלול '+('חינמי' if p['is_free'] else 'בתשלום; מחיר אזורי טרם אומת')+'.','']
 for f,fact in p['capabilities'].items():
  if fact['status']!='unknown':
   lines.append('- '+features[f]+': '+fact['note']+' [מקור]('+sources[fact['source_id']]+')')
lines+=['','## פערים להשלמה','','- אין התאמה מאומתת בין מסלולי המוצרים לתצורות המבחנים. שמות מודלים בתיעוד הספקים אינם הוכחת זהות לתנאי המבחן.','- מחירים אזוריים, עריכת תמונות ואיכות מחקר מדעי דורשים אימות נוסף.','- עבודה יומיומית דורשת הרחבה מעבר להעלאת קבצים.','- סף סקירה חוזרת של 30 יום הוא מדיניות ראשונית של הפרויקט, לא הבטחת עדכניות.','- אין עדיין מנצחים, ציוני איכות או חישוב תמורה למחיר.','']
(root/'PRODUCT-COMPARISON.md').write_text('\n'.join(lines),encoding='utf-8')
print('Saved PRODUCT-COMPARISON.md')
