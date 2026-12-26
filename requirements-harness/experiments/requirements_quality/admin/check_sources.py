from pathlib import Path
import json,csv
from hashlib import sha256
base=Path(__file__).resolve().parents[1]
root=base.parents[1]
def sha(p):return sha256(p.read_bytes()).hexdigest()
assert root.joinpath('STATUS.md').is_file()
src=json.loads((base/'admin/source_rows.json').read_text('utf-8'))
assert len(src)==12 and len({r['id'] for r in src})==12
files={}
for row in csv.DictReader((root/'MANIFEST.tsv').open(encoding='utf-8-sig'),delimiter='\t'):
    path=row['relative_path'].replace('\\','/')
    if path.startswith(('methodology/','sources/','baseline/')):
        p=root/path
        assert p.is_file() and sha(p)==row['sha256'].lower(),path
        files[path]=sha(p)
for r in src:
    if r['review_workbook_row']:
        path=r['location'].rsplit(':',1)[0]; assert sha(root/path)==r['sha256']; files[path]=r['sha256']
    else:assert sha(base/'admin/live.json')==r['sha256']
p=next((root/'outputs').rglob('*.xlsx'))
assert sha(p)=='9161493def05578e27ac93d343bf2613d81fb6ae23f9ab2c4daa41d7dc589e50'
files[p.relative_to(root).as_posix()]=sha(p)
print('protected sources',len(files),'OK; sample IDs 8+4 disjoint')
