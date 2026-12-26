"""독립 검증 V-06·V-12·V-17 반영: 분담 추적표의 DB-06·DB-05 행 정리, 섹션 머리글의 참조 PO 표기 정리.

한 번만 실행한다. 바꿀 행을 찾지 못하면 아무것도 쓰지 않고 멈춘다.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from 추출 import REF  # noqa: E402

RUN = Path(__file__).resolve().parents[1]
WORK = RUN / "작업"
S1 = "RFQ 유형·업체·발송 상태와 참조·회신 기한·회신 여부, 원본·첨부·독촉 이력을 보존한다."
S2 = "한 업체의 회신·견적·독촉 상태가 다른 업체를 갱신하지 않는다."
S3 = "PR 변경·삭제 뒤에도 발송 이력, 담당자의 통지·변경·취소 결정, 변경 발송을 위해 새로 받은 승인을 확인할 수 있다."
# (기능, 원문 요소) -> 새 (요소, 반영 위치, 검수 사례) 또는 None(삭제)
DB06 = {
    ("RFQ-01", S1): ("RFQ 유형·업체·회신 기한을 업체별 초안 기록에 보존한다", "처리와 검증 1·2단계", "TC-RFQ01-01"),
    ("RFQ-01", S2): ("한 업체 초안의 변경·교체가 같은 행 다른 업체의 승인을 바꾸지 않는다", "처리와 검증 3단계", "TC-RFQ01-03"),
    ("RFQ-03", S1): ("업체별 발송 상태와 발송 참조를 보존한다", "처리와 검증 2단계, 출력·상태", "TC-RFQ03-01"),
    ("RFQ-03", S2): ("한 업체의 발송 실패·결과 불명이 다른 업체의 발송 상태를 바꾸지 않는다", "처리와 검증 2단계", "TC-RFQ03-02"),
    ("RFQ-03", S3): None,
    ("RFQ-06", S1): ("업체별 회신 기한과 회신 여부(기한 초과·무응답·업체 거절)를 보존한다", "처리와 검증 1·2단계, 출력·상태", "TC-RFQ06-01"),
    ("RFQ-06", S2): ("한 업체의 마감 처리가 다른 업체 상태를 갱신하지 않는다", "처리와 검증 1단계, 출력·상태", "TC-RFQ06-01"),
    ("RFQ-06", S3): None,
    ("OPS-02", S1): ("업체별 회신 원본·첨부 참조와 독촉 이력을 보존한다", "처리와 검증 1·2·4단계", "TC-OPS02-03"),
    ("OPS-02", S2): ("한 업체의 회신이 다른 업체의 회신 상태를 갱신하지 않는다", "처리와 검증 4단계", "TC-OPS02-03"),
    ("OPS-02", S3): None,
}
DB05 = {
    ("SUP-05", "고객사 전용 정의·관측을 사내 관리하고 과거 의미·근거 보존"):
        ("관측에 당시 정의 참조를 붙여 정의 변경 뒤에도 과거 평가 의미·근거를 다시 찾는다(정의 보관은 DAT-02)",
         "처리와 검증 2, 출력·상태", "TC-SUP05-03"),
    ("SUP-05", "후순위 화면 제공 시 권한자만 이용하며 필수·참고 지정 및 정책 버전 관리는 제외"): None,
}
OPS08 = {("SUP-01", "조회 장애의 추천 반영은 SUP-02를 따른다"): ("조회 장애의 추천 반영은 SUP-02를 따른다", "실패·재개 E4", "TC-SUP01-06, TC-SUP02-02")}


def fix_trace(folder, table, po_id):
    path = WORK / folder / "추적.tsv"
    rows = list(csv.reader(path.open(encoding="utf-8-sig", newline=""), delimiter="\t"))
    out, hit = [rows[0]], set()
    for r in rows[1:]:
        key = (r[4].strip(), r[2].strip())
        if r and r[0] == po_id and key in table:
            hit.add(key)
            new = table[key]
            if new is None:
                continue
            r = r[:2] + [new[0], r[3], r[4], new[1], new[2], r[7] if len(r) > 7 else ""]
        out.append(r)
    missing = set(table) - hit
    if missing:
        sys.exit(f"{folder} {po_id}: 찾지 못한 행 {missing}")
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows(out)
    return len(rows) - len(out)


def fix_header(path, fid):
    lines = path.read_text(encoding="utf-8").split("\n")
    m = re.search(r"참조 PO: ([^·\n]+?)(?=( · |$))", lines[2] if lines[1] == "" else lines[1])
    idx = 2 if lines[1] == "" else 1
    if not m:
        return False
    cited = [x.strip() for x in m.group(1).split(",") if x.strip() and x.strip() != "—"]
    ref = [x for x in cited if REF.get(x, (None, None))[1] == fid]
    extra = [x for x in cited if x not in ref]
    want = [p for p, (_, f) in REF.items() if f == fid and p not in ref]
    ref += want
    new = f"참조 PO: {', '.join(ref) or '—'}" + (f" · 접점 근거 PO: {', '.join(extra)}" if extra else "")
    if new == m.group(0):
        return False
    lines[idx] = lines[idx].replace(m.group(0), new, 1)
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return True


def main():
    removed = fix_trace("W-RFQ", {k: v for k, v in DB06.items()}, "DB-06")
    removed += fix_trace("W-SUP", DB05, "DB-05")
    fix_trace("중앙", OPS08, "OPS-08")
    changed = []
    for p in sorted(WORK.glob("*/섹션_*.md")):
        fid = p.stem.split("_", 1)[1]
        if fix_header(p, fid):
            changed.append(fid)
    print(f"추적 삭제 {removed}줄 · 머리글 정리 {', '.join(changed) or '없음'}")


if __name__ == "__main__":
    main()
