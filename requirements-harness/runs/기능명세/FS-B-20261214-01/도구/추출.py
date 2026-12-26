"""B 담당 입력 추출. 동결한 시트 CSV 두 개와 기능 명세 v0.4 xlsx에서 대상 행만 뽑는다.

실행: python 도구/추출.py  (실행 폴더 기준. v0.4 발췌에는 openpyxl이 필요하다)
출력: 입력/B_대상행.md, 입력/v04_기능_발췌.md, 입력/배정_대조.tsv
"""
import csv
import sys
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[2]
IN = RUN / "입력"
PO_CSV = IN / "PO_요구사항명세서_20261214.csv"
MAP_CSV = IN / "기능명세_이관_20261214.csv"
V04 = ROOT / "sources" / "벤핏_기능_명세서_v0.4_공유용.xlsx"

# 지시서 주담당 표: PO ID -> (본인 기능, 상대 참조, 이관 근거)
MAIN = {
    "DAT-01": ("DAT-01", "—", "기존 연결"), "DAT-02": ("DAT-01, DAT-03", "—", "기존 연결"),
    "DAT-03": ("DAT-02, DAT-04", "—", "기존 연결"), "DAT-04": ("DAT-02", "—", "기존 연결"),
    "DAT-05": ("DAT-03", "—", "기존 연결"), "DAT-06": ("SUP-02", "—", "소관 후보"),
    "DAT-07": ("DAT-02", "—", "소관 후보"), "SUP-01": ("SUP-01, SUP-05", "—", "기존 연결"),
    "SUP-02": ("SUP-02", "—", "기존 연결"), "SUP-03": ("DAT-03, SUP-02", "—", "기존 연결"),
    "SUP-04": ("SUP-02", "—", "기존 연결"), "SUP-05": ("SUP-03", "—", "기존 연결"),
    "SUP-06": ("SUP-03", "—", "기존 연결"), "SUP-07": ("SUP-04, SUP-06", "—", "기존 연결"),
    "SUP-08": ("SUP-01", "—", "기존 연결"), "SUP-09": ("SUP-04", "—", "기존 연결"),
    "SUP-10": ("SUP-05", "—", "기존 연결"), "SUP-11": ("SUP-06", "—", "기존 연결"),
    "SUP-12": ("SUP-01", "HOF-03(C)", "소관 후보"), "SUP-13": ("SUP-02, SUP-04", "—", "소관 후보"),
    "RFQ-01": ("RFQ-01", "—", "기존 연결"), "RFQ-02": ("RFQ-01", "—", "기존 연결"),
    "RFQ-03": ("RFQ-02", "—", "기존 연결"), "RFQ-04": ("RFQ-02", "—", "기존 연결"),
    "RFQ-05": ("RFQ-03", "—", "기존 연결"), "RFQ-06": ("RFQ-04", "—", "기존 연결"),
    "RFQ-07": ("RFQ-04", "—", "기존 연결"), "RFQ-08": ("RFQ-04", "—", "기존 연결"),
    "RFQ-09": ("RFQ-05", "—", "기존 연결"), "RFQ-10": ("RFQ-05", "—", "기존 연결"),
    "RFQ-11": ("RFQ-06", "HOF-05(C)", "기존 연결"), "RFQ-12": ("RFQ-01, RFQ-02", "—", "소관 후보"),
    "TMP-11D-UI-D-04": ("SUP-04, SUP-06", "—", "기존 연결"),
    "TMP-11D-UI-D-05": ("RFQ-01, RFQ-02, RFQ-05", "QTE-05(C)", "기존 연결"),
    "DB-03": ("SUP-02, SUP-05", "OPS-03(A)", "기존 연결"),
    "DB-04": ("SUP-01, SUP-02, SUP-04, SUP-06", "OPS-03(A)", "기존 연결"),
    "DB-05": ("DAT-02, SUP-03, SUP-05", "—", "기존 연결"),
    "DB-06": ("RFQ-01, RFQ-03, RFQ-06, OPS-02", "OPS-03(A)", "기존 연결"),
    "DB-07": ("RFQ-04, OPS-02", "OPS-03(A)", "기존 연결"),
    "NFR-D08": ("DAT-04", "QTE-04(C)", "기존 연결"), "OPS-08": ("SUP-01", "OPS-01(C)", "기존 연결"),
    "OPS-09": ("RFQ-02, RFQ-04, OPS-02", "—", "기존 연결"), "OPS-12": ("SUP-02, SUP-03", "—", "기존 연결"),
    "OD-N01": ("DAT-01, DAT-02, DAT-04", "—", "소관 후보"), "검토-05": ("SUP-01", "HOF-01(C)", "소관 후보"),
    "검토-06": ("RFQ-01, RFQ-02", "SYS-05(C)", "소관 후보"), "검토-08": ("RFQ-01, RFQ-02", "QTE-05(C)", "소관 후보"),
    "검토-09": ("RFQ-04", "QTE-01(C)", "소관 후보"), "검토-10": ("RFQ-05, RFQ-06", "—", "소관 후보"),
    "검토-15": ("DAT-02, DAT-04", "—", "소관 후보"), "검토-17": ("SUP-02, SUP-03", "SYS-06(C)", "소관 후보"),
    "검토-21": ("SUP-02, SUP-04", "—", "소관 후보"),
}
# 지시서 참조 표: PO ID -> (원 규칙 담당, 본인 기능)
REF = {
    "COM-06": ("A", "SUP-05"), "COM-07": ("C", "SUP-05"), "COM-08": ("C", "RFQ-03"), "COM-09": ("C", "RFQ-02"),
    "PR-01": ("A", "DAT-03"), "PR-02": ("A", "DAT-03"), "PR-12": ("A", "RFQ-01"), "QTE-03": ("C", "DAT-03"),
    "ERP-02": ("C", "RFQ-06"), "TMP-10-OPEN22-D-02": ("A", "DAT-03"), "TMP-10-OPEN22-D-03": ("A", "OPS-02"),
    "DB-10": ("C", "RFQ-03"), "NFR-D11": ("A", "DAT-02"), "OPS-01": ("C", "OPS-02"), "OD-N04": ("C", "SUP-03"),
    "검토-04": ("A", "SUP-01"), "검토-19": ("C", "OPS-02"),
}
# 접점 표의 PO 근거 중 위 두 표에 없는 행 (읽기 전용 맥락)
CONTACT = ["PR-10", "COM-02", "ERP-03", "ERP-10", "QTE-01", "QTE-02", "QTE-06", "QTE-09", "QTE-10",
           "COM-03", "PR-08", "ERP-06", "OPS-05", "OPS-06", "OPS-10", "COM-11", "DB-08", "DB-09",
           "TMP-10-OPEN22-D-06", "COM-10", "ERP-01", "OPS-13"]
B_FUNCS = ["DAT-01", "DAT-02", "DAT-03", "DAT-04", "SUP-01", "SUP-02", "SUP-03", "SUP-04", "SUP-05", "SUP-06",
           "RFQ-01", "RFQ-02", "RFQ-03", "RFQ-04", "RFQ-05", "RFQ-06", "OPS-02"]
OTHER_FUNCS = ["SYS-02", "SYS-04", "SYS-05", "SYS-06", "OPS-01", "OPS-03", "HOF-01", "HOF-03", "HOF-05",
               "QTE-01", "QTE-02", "QTE-04", "QTE-05", "BRF-02"]
GROUPS = {
    "W-SUP (SUP-01~06)": ["DAT-06", "SUP-01", "SUP-02", "SUP-03", "SUP-04", "SUP-05", "SUP-06", "SUP-07", "SUP-08",
                          "SUP-09", "SUP-10", "SUP-11", "SUP-12", "SUP-13", "TMP-11D-UI-D-04", "DB-03", "DB-04",
                          "DB-05", "OPS-08", "OPS-12", "검토-05", "검토-17", "검토-21"],
    "W-RFQ (RFQ-01~06, OPS-02)": ["RFQ-01", "RFQ-02", "RFQ-03", "RFQ-04", "RFQ-05", "RFQ-06", "RFQ-07", "RFQ-08",
                                  "RFQ-09", "RFQ-10", "RFQ-11", "RFQ-12", "TMP-11D-UI-D-05", "DB-06", "DB-07",
                                  "OPS-09", "검토-06", "검토-08", "검토-09", "검토-10"],
    "W-DAT (DAT-01~04)": ["DAT-01", "DAT-02", "DAT-03", "DAT-04", "DAT-05", "DAT-07", "NFR-D08", "OD-N01", "검토-15"],
}
PO_COLS = ["영역", "항목 ID", "요구사항명", "PO 요구사항", "필수 수용 조건", "설명용 예시", "미정 사항·작업 전제",
           "기능명세 확정 전 확인 범위", "연관 기능 ID"]
MAP_COLS = ["영역", "요구사항 ID", "요구사항명", "연관 기능 ID", "기존 기능명세 v0.4에 있는 내용", "추가·정정할 내용",
            "추가로 정할 내용", "기존 기능명세 위치", "기존 추적표 행"]
LETTERS = "ABCDEFGHI"


def load(path, cols):
    rows = list(csv.reader(path.open(encoding="utf-8-sig", newline="")))
    if rows[1][:len(cols)] != cols:
        sys.exit(f"열 제목이 다르다: {path.name} {rows[1]}")
    index = {}
    for n, row in enumerate(rows, 1):
        key = row[1].strip() if len(row) > 1 else ""
        if n > 2 and key:
            if key in index:
                sys.exit(f"ID 중복: {path.name} {key}")
            index[key] = (n, row + [""] * (9 - len(row)))
    return index


def ids(cell):
    """'소관 후보 · SUP-01, HOF-03' 같은 셀에서 기능 ID만 꺼낸다."""
    cell = cell.replace("\n", ",").split("·")[-1]
    return {x.strip() for x in cell.split(",") if x.strip()}


def block(po, mp, key, head):
    out = []
    if key not in po:
        return [f"### {key} — PO 시트에 없음", ""]
    n, row = po[key]
    out.append(f"### {key} · {row[2]} (PO {n}행" + (f" / 이관 {mp[key][0]}행)" if key in mp else " / 이관 없음)"))
    if head:
        out.append(f"- **지시서**: {head}")
    for i in range(3, 9):
        if row[i].strip():
            out.append(f"- **{PO_COLS[i]}** (PO {LETTERS[i]}{n}): {row[i].strip()}")
    if key in mp:
        m, mrow = mp[key]
        for i in range(3, 9):
            if mrow[i].strip():
                out.append(f"- **이관 · {MAP_COLS[i]}** ({LETTERS[i]}{m}): {mrow[i].strip()}")
    out.append("")
    return out


def main():
    po, mp = load(PO_CSV, PO_COLS), load(MAP_CSV, MAP_COLS)
    head = ["# B 담당 대상 행 (동결 사본에서 추출)", "",
            f"출처: `입력/{PO_CSV.name}`, `입력/{MAP_CSV.name}` (중앙 시트 2026-12-14 검토본, 16:34:26 KST 수정본).",
            "셀 좌표는 시트의 행·열이다. 줄바꿈은 원문 그대로 이어 붙였다.", ""]
    lines = list(head)
    for name, keys in GROUPS.items():
        lines += [f"## 주담당 · {name}", ""]
        for k in keys:
            f, r, g = MAIN[k]
            lines += block(po, mp, k, f"본인 기능 {f} · 상대 참조 {r} · 이관 근거 {g}")
    lines += ["## 타 담당 요구사항에서 받아 쓰는 조건 (참조 17행)", ""]
    for k, (owner, f) in REF.items():
        lines += block(po, mp, k, f"원 규칙 담당 {owner} · 반영할 본인 기능 {f}")
    lines += ["## 접점 근거 행 (B 대상 밖, 읽기 전용 맥락)", ""]
    for k in CONTACT:
        lines += block(po, mp, k, "")
    (IN / "B_대상행.md").write_text("\n".join(lines), encoding="utf-8")

    with (IN / "배정_대조.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["구분", "PO ID", "PO 행", "지시서 본인 기능", "PO I열 연관 기능", "이관 D열 연관 기능", "지시서 기능이 PO I열에 모두 있음"])
        for k, (f, _, _) in MAIN.items():
            n, row = po.get(k, (0, [""] * 9))
            mrow = mp.get(k, (0, [""] * 9))[1]
            mine = {x.strip() for x in f.split(",")}
            listed = ids(row[8])
            w.writerow(["주담당", k, n, f, row[8].replace("\n", " "), mrow[3].replace("\n", " "),
                        "예" if mine <= listed else "아니오"])
        for k, (_, f) in REF.items():
            n, row = po.get(k, (0, [""] * 9))
            mrow = mp.get(k, (0, [""] * 9))[1]
            listed = ids(row[8])
            w.writerow(["참조", k, n, f, row[8].replace("\n", " "), mrow[3].replace("\n", " "),
                        "예" if f in listed else "아니오"])

    try:
        import openpyxl
    except ImportError:
        sys.exit("openpyxl 없음: v0.4 발췌를 건너뛴다")
    ws = openpyxl.load_workbook(V04, read_only=True, data_only=True)["기능 명세서"]
    rows = [list(r) for r in ws.iter_rows(min_row=1, max_col=14, values_only=True)]
    header = [str(c) if c else "" for c in rows[4]]
    starts = [i for i, r in enumerate(rows) if i > 4 and r[1]]
    out = ["# 기능 명세 v0.4 발췌 (B 기능 17개 + 접점 기능)", "",
           f"출처: `sources/{V04.name}` 시트 `기능 명세서`. 기능마다 시작 행부터 다음 기능 앞까지를 그대로 옮겼다.", ""]
    for title, fids in (("B 담당 기능", B_FUNCS), ("접점 기능 (다른 담당, 읽기 전용)", OTHER_FUNCS)):
        out += [f"## {title}", ""]
        for fid in fids:
            hit = [i for i in starts if str(rows[i][1]).strip() == fid]
            if not hit:
                out += [f"### {fid} — v0.4에 없음", ""]
                continue
            i = hit[0]
            j = next((s for s in starts if s > i), len(rows))
            out.append(f"### {fid} · {rows[i][4]} (B{i + 1}:N{j})")
            for c in range(2, 14):
                vals = [str(rows[r][c]).strip() for r in range(i, j) if rows[r][c] not in (None, "")]
                if vals:
                    out.append(f"- **{header[c]}**: " + " / ".join(vals))
            out.append("")
    (IN / "v04_기능_발췌.md").write_text("\n".join(out), encoding="utf-8")
    print("추출 완료:", len(MAIN), "주담당 ·", len(REF), "참조 ·", len(CONTACT), "접점 행 ·",
          len(B_FUNCS) + len(OTHER_FUNCS), "기능")


if __name__ == "__main__":
    main()
