"""읽기 전용 입력에서 P-09 차이, 구조, 원문 위치를 재현한다."""
import csv
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


OUT = Path(__file__).resolve().parent
AREA = OUT.parent
ROOT = AREA.parent.parent
BEFORE = AREA / 'RUN-11E-INT-D-01/P07_요구사항초안.tsv'
AFTER = AREA / 'RUN-11E-INT-F-01/P09_수정요구사항.tsv'
DEFECTS = AREA / 'RUN-11E-INT-E-01/독립판단_결함.tsv'
BASE = next((ROOT / 'baseline').glob('*.xlsx'))
REQ = next((ROOT / 'sources').glob('*v0.5_공유용.xlsx'))
FUNC = next((ROOT / 'sources').glob('*v0.4_공유용.xlsx'))
DB = next((ROOT / 'sources').glob('*v4.4.md'))
CHECKS = []


def check(name, passed):
    CHECKS.append({'항목': name, '결과': '일치' if passed else '오류'})
    if not passed:
        raise ValueError(name)


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source, delimiter='\t')
        return reader.fieldnames, list(reader)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    header, old = table(BEFORE)
    new_header, new = table(AFTER)
    check('입력 두 표 동일한 10열', header == new_header and len(header) == 10)
    expected_keys = [f'검토-{i:02d}' for i in range(1, 23)]
    for label, rows in [('수정 전', old), ('수정 후', new)]:
        check(label + ' 고유 행키 01~22와 순서', [r[header[0]] for r in rows] == expected_keys)
        check(label + ' 열 수와 비어 있지 않은 값', all(set(r) == set(header) and all(v and v.strip() for v in r.values()) for r in rows))
    changed = {a[header[0]]: [c for c in header if a[c] != b[c]] for a, b in zip(old, new) if a != b}
    expected = {'검토-14': header[4:6], '검토-15': header[4:6], '검토-16': header[6:7], '검토-17': header[4:7]}
    check('변경 4행 8셀, 나머지 18행 전 열 동일', changed == expected)
    _, defects = table(DEFECTS)
    check('전달된 Major 3건 식별', [(r['검증키'], r['등급']) for r in defects] == [(f'E-F0{i}', 'Major') for i in (1, 2, 3)])
    added_refs = {'검토-16': ['검토-15'], '검토-17': ['검토-14']}
    for key, targets in added_refs.items():
        row = new[expected_keys.index(key)]
        check(key + ' 변경 조건의 교차 참조 유효', all(t in row[header[6]] and t in expected_keys for t in targets))

    mapping = {
        BASE: {'요구사항 정의서': 'COM-04 COM-09 COM-10 DAT-03 SUP-05 SUP-11', '설계 결정 사항': 'DEC-036 DEC-126 DEC-127 DEC-128', '미확정 사항': 'OPEN-28 OPEN-31 OPEN-34', '추후 반영 사항': 'TODO-54'},
        REQ: {'요구사항 정의서': 'COM-04 COM-10 DAT-03 SUP-05 SUP-11', '검증 항목': 'QA-24 QA-32'},
        FUNC: {'기능 명세서': 'SYS-02 SYS-06 DAT-02 DAT-04 SUP-03 ST-62'},
    }
    evidence = []
    for path, sheets in mapping.items():
        wb = load_workbook(path, read_only=True, data_only=True)
        for title, terms in sheets.items():
            wanted = terms.split()
            found = []
            for number, row in enumerate(wb[title].values, 1):
                values = [(get_column_letter(i), str(v)) for i, v in enumerate(row, 1) if v is not None and str(v).strip()]
                if values and values[0][1] in wanted:
                    key = values[0][1]
                    found.append(key)
                    contents = ' | '.join(c + '=' + v.replace('\n', ' / ').replace('\r', '') for c, v in values)
                    location = f'{title}!{values[0][0]}{number}:{values[-1][0]}{number}'
                    evidence.append([path.relative_to(ROOT), location, key, contents])
            check(path.name + ' ' + title + ' 원문 키 일대일 발견', sorted(found) == sorted(wanted))
        wb.close()
    line = DB.read_text(encoding='utf-8-sig').splitlines()[668]
    check('DB v4.4 669행 공통/고객사 분리 원문', all(t in line for t in ('COMMON', 'CUSTOMER_ONLY', '읽기 전용', '역전송하지 않는다')))
    evidence.append([DB.relative_to(ROOT), '669행', 'COMMON / CUSTOMER_ONLY', line])
    with (OUT / '원문근거.tsv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['기준 파일', '원문 위치', '식별자', '직접 재조회한 값'])
        writer.writerows(evidence)
    check('원문근거 저장 후 동일 건수와 값 재조회', [[str(c) for c in row] for row in evidence] == [list(r.values()) for r in table(OUT / '원문근거.tsv')[1]])
    inputs = [BEFORE, AFTER, DEFECTS, BASE, REQ, FUNC, DB, *sorted((ROOT / 'methodology').glob('*.md'))]
    result = {'실행': OUT.name, '판정 범위': '문서 구조·참조·차이 및 근거 재조회', '입력 SHA-256': {p.relative_to(ROOT).as_posix(): digest(p) for p in inputs}, '변경된 열': changed, '전후 행수': [len(old), len(new)], '전후 일치행수': len(old) - len(changed), '원문 위치 수': len(evidence), '검사': CHECKS}
    target = OUT / 'V09_실행.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    assert json.loads(target.read_text(encoding='utf-8')) == result
    print(f'V09 {len(CHECKS)}개 검사 일치. 변경 {len(changed)}행, 원문 위치 {len(evidence)}개. 저장 후 재조회 완료.')


if __name__ == '__main__':
    main()
