# docs

저장소 전체에 걸친 문서와 자료를 모아 둔 곳입니다. ERP별 코드 설명은 각 폴더의 README에 있습니다.

| 경로 | 내용 |
| --- | --- |
| [manuals/](manuals/) | ERP별 팀원용 실행·사용 매뉴얼 PDF |
| [manuals/src/](manuals/src/) | 매뉴얼 원본(HTML)과 공통 스타일, PDF를 다시 만드는 `build.py` |
| [images/](images/) | README와 매뉴얼이 쓰는 화면 캡처. ERP별 폴더(`vdf/`, `dodam/`, `erp-first/`, `narugyeol/`)와 로고(`brand/`) |
| [law_file/](law_file/) | 법령 공식 원문 보관본과 검색용 출처 목록. ERP_first 법령 검토가 읽음 |

## 매뉴얼 다시 만들기

화면이나 문구가 바뀌면 `manuals/src/`의 HTML을 고치고 PDF를 다시 만듭니다. Chrome이 필요합니다(표준 라이브러리만 씀).

```bat
python -B docs\manuals\src\build.py
```

- 캡처를 바꾸려면 `images/<ERP>/`의 같은 이름 파일을 덮어씁니다. 캡처는 창 크기 1440×900 기준입니다.
- 모든 회사·사람·거래처·금액은 가상 데이터입니다. 실제 정보가 들어간 화면은 넣지 않습니다.
