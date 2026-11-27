"""Build dependency-free static files for local viewing or GitHub Pages."""
import json
import shutil
from pathlib import Path
from compare import validate_catalog
from evidence import export_evidence
from update_data import make_payload, write_payload
root=Path(__file__).parent
catalog=make_payload(root/'data/catalog.json',root/'data/arena-staging.json')
out=root/'docs'
out.mkdir(exist_ok=True)
for name in ('index.html','app.js','evidence.js','fit.js','models.js','summary.js','style.css'):
    shutil.copyfile(root/'web'/name,out/name)
blob=json.dumps(catalog,ensure_ascii=False,separators=(',',':'))
(out/'catalog.json').write_text(blob,encoding='utf-8')
write_payload(catalog,out/'data.js')
shutil.copytree(root/'web'/'fonts',out/'fonts',dirs_exist_ok=True)
print('Built docs:',sum(p.stat().st_size for p in out.rglob('*') if p.is_file()),'bytes')

(out/'.nojekyll').write_text('',encoding='utf-8')
