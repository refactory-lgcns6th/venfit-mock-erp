from pathlib import Path
import csv,json,hashlib
d=Path(__file__).resolve().parent
a=d.parent
def load(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
oldpath=a/'RUN-11B-OPS-F-01/P09_수정요구사항.tsv'
newpath=a/'RUN-11B-OPS-F-03/P09_수정요구사항.tsv'
old=load(oldpath)
new=load(newpath)
assert len(old)==len(new)==19 and [r['작업 행'] for r in old]==[r['작업 행'] for r in new] and len({r['작업 행'] for r in new})==19
assert all(list(r)==list(s) and all(v and v.strip() for v in s.values()) for r,s in zip(old,new))
diffs={r['작업 행']:[k for k in r if r[k]!=s[k]] for r,s in zip(old,new) if r!=s}
assert diffs=={'OD-N02':['요구사항 초안'],'OD-N04':['요구사항 초안']}
body={r['작업 행']:r['요구사항 초안'] for r in new}
for phrase in ['담당자가 적법하게 접수한 수집에 한해','서비스 계정의 허용된 자동 수집','요청자의 현재 권한·업무 상태·한도','사용자 기반 조회·승인·신규 외부 쓰기','이미 시작한 호출은 결과를 확인']:
    assert phrase in body['OD-N02']
for phrase in ['업체 수·업체×항목 수·항목별 탐색 횟수','누적 예산과 횟수를 초기화하지 않는다','종료된 작업은 동시 점유에서 해제','전체 한도가 소진되면 추가 집행을 중단','상한 수치는 실험 후 확정']:
    assert phrase in body['OD-N04']
print(json.dumps({'old_sha':sha(oldpath),'new_sha':sha(newpath),'rows':len(new),'unchanged_rows':17,'changes':diffs,'identity_schema_nonblank_ok':True,'target_phrases_ok':True,'review_cases':len(load(d/'V10_독립회귀.tsv'))},ensure_ascii=False,indent=2))
