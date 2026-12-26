# 가상 ERP 소스 원문 발췌

기준 커밋 `a47840c61de40ec37e1a256ac4495bdc68cb59d3`. 검색 시점에 확인한 경로와 줄 번호를 보존한다.

## vdf/gateway/app.py

https://github.com/refactory-lgcns6th/test-repo/blob/a47840c61de40ec37e1a256ac4495bdc68cb59d3/mock_companies/vdf/gateway/app.py#L15-L28

```text
15 
16 VENFIT_ROUTES = [(m, re.compile(p)) for m, p in (
17     ("GET", r"/master/(items|me|suppliers|prices)"),
18     ("GET", r"/purchase/purchase-history"),
19     ("GET", r"/purchase/purchase-requests(/[^/]+)?"),
20     ("POST", r"/purchase/purchase-requests"),
21     ("GET", r"/purchase/purchase-requests/[^/]+/offers"),
22     ("GET", r"/purchase/quote-handoffs"),
23     ("POST", r"/purchase/quote-handoffs"),
24     ("POST", r"/mail/documents"),
25     ("GET", r"/mail/documents/\d+"),
26     ("POST", r"/mail/documents/\d+/(approve|dispatch)"),
27 )]
28 
```

## dodam/gateway/app.py

https://github.com/refactory-lgcns6th/test-repo/blob/a47840c61de40ec37e1a256ac4495bdc68cb59d3/mock_companies/dodam/gateway/app.py#L14-L23

```text
14 VENFIT_ROUTES = [(m, re.compile(p)) for m, p in (
15     ("GET", r"/master/sites/[^/]+/(items|me|vendors|prices)"),
16     ("GET", r"/purchase/sites/[^/]+/purchase-history"),
17     ("GET", r"/purchase/sites/[^/]+/approval-requests(/[^/]+)?"),
18     ("POST", r"/purchase/sites/[^/]+/approval-requests"),
19     ("POST", r"/purchase/sites/[^/]+/approval-requests/[^/]+/submit"),
20     ("GET", r"/purchase/sites/[^/]+/quote-inbox"),
21     ("POST", r"/purchase/sites/[^/]+/quote-inbox"),
22     ("GET", r"/purchase/sites/[^/]+/purchase-orders"),
23 )]
```

## docs/venfit-integration.md

https://github.com/refactory-lgcns6th/test-repo/blob/a47840c61de40ec37e1a256ac4495bdc68cb59d3/mock_companies/docs/venfit-integration.md#L29-L42

```text
29 | 기존 거래처 목록·거래 가능 상태 | `GET /master/suppliers` → `active` (1/0) | `GET /master/sites/IC/vendors` → `use_yn` (Y/N) |
30 | 단가 | `GET /master/prices?item=&on=` (거래처별 유효기간 단가) | `GET /master/sites/IC/prices?item=&on=` (공통·거래처 단가 이력) |
31 | 구매 이력·직전 단가·납기 실적 | `GET /purchase/purchase-history?item=` → `awarded_at`, `qty`, `unit_minor`, `delivery_on`(약속 납기) | `GET /purchase/sites/IC/purchase-history?item=` → `ordered_on`, `ordered`, `unit_price_minor`, `received`·`last_received_at`(입고 반영) |
32 | **시나리오 02 PR 등록** (FR-02, 쓰기 ①) | `POST /purchase/purchase-requests` 요청자 계정으로. 요청 키 `external_id` | `POST /purchase/sites/IC/approval-requests` 요청자 사번으로 (`submit: true`면 상신까지). 요청 키 `interface_key` |
33 | 요청 목록·상세, 품목별 잔량 | `GET /purchase/purchase-requests[/{key}]` → `lines[].requested/ordered/remaining`. 요청 키로 찾기 `?external_id=` | `GET /purchase/sites/IC/approval-requests[/{no}]` → `lines[].requested/ordered/remaining`. 연계 키로 찾기 `?interface_key=` |
34 | 견적요청 메일 | 회사 메일 서비스 사용 가능: `POST /mail/documents` → `GET /mail/documents/{id}` → `approve` → `dispatch` (초안 수정 `PUT`은 직원용에서만) | 회사 ERP에 메일 기능 없음 (벤핏 쪽에서 처리) |
35 | 추천 견적에 넣을 견적 ID | `GET /purchase/purchase-requests/{key}/offers` (회신 견적 비교, `offer_ids`로 보낼 때만) | (견적 내용 자체를 보내므로 필요 없음) |
36 | **시나리오 07 견적정보 전송** (FR-15, 쓰기 ②) | `POST /purchase/quote-handoffs`: 견적 내용(`offers`) 또는 ERP에 등록된 견적 ID(`offer_ids`) 중 하나를 순위대로 | `POST /purchase/sites/IC/quote-inbox` (견적 내용 자체를 순위대로) |
37 | 발주 결과 조회 | `GET /purchase/purchase-requests/{key}`의 `documents[].state == purchase` | `GET /purchase/sites/IC/purchase-orders?request_no=` |
38 | PR 상신 | (등록 즉시 `10 등록`) | `POST /purchase/sites/IC/approval-requests/{no}/submit` |
39 | 보낸 추천 견적·ERP 접수번호 조회 | `GET /purchase/quote-handoffs?request_key=` → `receipt_no` | `GET /purchase/sites/IC/quote-inbox?request_no=` → `receipt_no` |
40 
41 두 회사 모두 추천 견적을 받아도 **발주는 만들지 않습니다.** 발주는 각 회사 ERP에서 구매 담당자가 확정합니다.
42 
```

## dodam/purchase/app.py

https://github.com/refactory-lgcns6th/test-repo/blob/a47840c61de40ec37e1a256ac4495bdc68cb59d3/mock_companies/dodam/purchase/app.py#L781-L837

```text
781 @app.route("POST", "/sites/{site}/quote-inbox")
782 def receive_quotes(req):
783     """수행계획서 v1.0 시나리오 07 / FR-15. 추천 견적을 순위대로 접수만 한다.
784     같은 handoff_key 로 같은 내용을 다시 보내면 처음 결과를, 품의·사업장·견적 내용 중 하나라도 다르면 409."""
785     site = req.params["site"]
786     emp = authorize(req, QT_IN, "create")
787     data = req.json
788     key, no, reason, offers = need(data, "handoff_key", "request_no", "selection_reason", "offers")
789     sent = fingerprint([site, no, offers])
790     with store.write() as c:
791         r = load_request(c, site, no)
792         prev = one(c.execute("SELECT * FROM quote_inbox WHERE company_code=? AND handoff_key=?", (COMPANY, key)))
793         if prev:
794             if prev["content_hash"] != sent:
795                 raise HttpError(409, "같은 handoff_key 로 다른 내용이 이미 접수되었습니다.")
796             return 200, inbox_view(c, key, replay=True)
797         if r["approval_state"] != "approved" or r["closed_at"]:
798             raise HttpError(409, "승인되고 종결되지 않은 청구품의만 견적을 접수할 수 있습니다.")
799         req_lines = {x["line_no"]: x for x in rows(c.execute(
800             "SELECT * FROM approval_request_line WHERE company_code=? AND site_code=? AND request_no=?", (COMPANY, site, no)))}
801         receipt = next_no(c, "quote_inbox", "receipt_no", "QI", site, date.today().isoformat())
802         c.execute("INSERT INTO quote_inbox(company_code,site_code,handoff_key,request_no,sender_emp,selection_reason,content_hash,receipt_no) VALUES (?,?,?,?,?,?,?,?)",
803                   (COMPANY, site, key, no, emp, reason, sent, receipt))
804         for i, off in enumerate(offers, 1):
805             rank = int(off.get("rank") or i)
806             for ln in off.get("lines", []):
807                 rl = req_lines.get(int(ln.get("request_line", 0)))
808                 if not rl:
809                     raise HttpError(400, f"{no} 에 없는 라인입니다: {ln.get('request_line')}")
810                 c.execute("INSERT INTO quote_inbox_line VALUES (?,?,?,?,?,?,?,?,?,?,?)",
811                           (COMPANY, key, rank, rl["line_no"], off["vendor_code"], off.get("vendor_name", ""), rl["item_code"],
812                            to_milli(ln), int(ln["unit_price_minor"]), ln["delivery_on"], off.get("source_ref", "")))
813         return 201, inbox_view(c, key, replay=False)
814 
815 
816 def inbox_view(c, key: str, replay: bool) -> dict:
817     h = one(c.execute("SELECT * FROM quote_inbox WHERE company_code=? AND handoff_key=?", (COMPANY, key)))
818     lines = rows(c.execute("SELECT * FROM quote_inbox_line WHERE company_code=? AND handoff_key=? ORDER BY rank, request_line", (COMPANY, key)))
819     offers: dict[int, dict] = {}
820     for ln in lines:
821         o = offers.setdefault(ln["rank"], {"rank": ln["rank"], "vendor_code": ln["vendor_code"], "vendor_name": ln["vendor_name"], "source_ref": ln["source_ref"], "lines": []})
822         o["lines"].append({"request_line": ln["request_line"], "item_code": ln["item_code"], "offered": qty(ln["offered_qty_milli"]),
823                            "unit_price_minor": ln["unit_price_minor"], "delivery_on": ln["delivery_on"]})
824     return {"receipt_no": h["receipt_no"], "handoff_key": key, "site": h["site_code"], "request_no": h["request_no"], "sender_emp": h["sender_emp"],
825             "selection_reason": h["selection_reason"], "received_at": h["received_at"], "replay": replay, "offers": list(offers.values())}
826 
827 
828 @app.route("GET", "/sites/{site}/quote-inbox")
829 def list_inbox(req):
830     site = req.params["site"]
831     authorize(req, QT_IN, "read")
832     sql = "SELECT handoff_key FROM quote_inbox WHERE company_code=? AND site_code=?"
833     args: list = [COMPANY, site]
834     if req.query.get("request_no"):
835         sql += " AND request_no=?"; args.append(req.query["request_no"])
836     with store.read() as c:
837         return [inbox_view(c, r["handoff_key"], replay=False) for r in rows(c.execute(sql + " ORDER BY received_at", args))]
```

## vdf/purchase/app.py

https://github.com/refactory-lgcns6th/test-repo/blob/a47840c61de40ec37e1a256ac4495bdc68cb59d3/mock_companies/vdf/purchase/app.py#L677-L757

```text
677 @app.route("POST", "/quote-handoffs")
678 def receive_handoff(req):
679     """수행계획서 v1.0 시나리오 07 / FR-15: 추천 업체 전부의 견적을 순위(배열 순서)와 함께 받는다. 둘 중 하나만 보낸다.
680     - offer_ids: ERP 에 이미 등록된 회신 견적 ID.
681     - offers: Ven:Fit 이 받은 공급사 견적 내용. 견적요청서와 공급사별 발송 건을 만들고 회신 견적으로 기록한다
682       (SAP Ariba 연동이 S/4HANA 에 공급사 견적을 만드는 것과 같은 자리). 직원은 이 견적으로 바로 발주할 수 있다.
683     발주는 만들지 않는다. 같은 approval_key 로 같은 내용을 다시 보내면 처음 결과를, 다른 내용이면 409."""
684     user = resolve_user(req)
685     require_role(user, "buyer")
686     data = req.json
687     key, approval_key, reason = need(data, "request_key", "approval_key", "selection_reason")
688     offer_ids, offers = data.get("offer_ids"), data.get("offers")
689     if (offer_ids is None) == (offers is None):
690         raise HttpError(400, "offer_ids(등록된 견적 ID)와 offers(견적 내용) 중 하나만 보내 주세요.")
691     if not isinstance(offers if offer_ids is None else offer_ids, list) or not (offer_ids or offers):
692         raise HttpError(400, "offer_ids 는 견적 ID 배열, offers 는 견적 배열이어야 합니다.")
693     with store.write() as c:
694         pr = load_pr(c, user, key)
695         if pr["pa_001"] != "30":
696             raise HttpError(409, "2차 승인(구매팀)까지 끝난 요청만 추천 견적을 받을 수 있습니다.")
697         prev = one(c.execute("SELECT * FROM quote_handoff WHERE company_id=? AND approval_key=?", (user.company, approval_key)))
698         sent = fingerprint([pr_key(pr["id"]), offers if offer_ids is None else [str(x) for x in offer_ids]])
699         if prev:
700             if prev["content_hash"] != sent:
701                 raise HttpError(409, "같은 approval_key 로 다른 내용이 이미 전송되었습니다.")
702             return 200, handoff_view(c, user.company, approval_key, replay=True)
703         wanted = [str(x) for x in (offer_ids if offers is None else record_handoff_offers(c, user, pr, offers))]
704         if len(set(wanted)) != len(wanted):
705             raise HttpError(400, "같은 견적이 두 번 들어 있습니다.")
706         for oid in wanted:
707             ov = one(c.execute("SELECT v.revision, v.order_id, h.state FROM vendor_offer v JOIN purchase_order h ON h.company_id=v.company_id AND h.id=v.order_id "
708                                "WHERE v.company_id=? AND v.id=? AND EXISTS(SELECT 1 FROM vendor_offer_line x JOIN purchase_order_line l ON l.company_id=x.company_id "
709                                "AND l.order_id=x.order_id AND l.line_no=x.order_line WHERE x.company_id=v.company_id AND x.offer_id=v.id AND l.request_id=?)",
710                                (user.company, int(oid) if oid.isdigit() else -1, pr["id"])))
711             if not ov:
712                 raise HttpError(400, f"이 요청의 견적이 아닙니다: {oid}")
713             latest = c.execute("SELECT MAX(revision) FROM vendor_offer WHERE company_id=? AND order_id=?", (user.company, ov["order_id"])).fetchone()[0]
714             if ov["revision"] != latest or ov["state"] == "cancel":
715                 raise HttpError(409, f"최신 견적이 아니거나 취소된 문서입니다: {oid}")
716         day = f"QH-{date.today():%Y%m%d}-"  # 견적요청서 번호(RFQ-…)와 같은 방식: 그날 몇 번째인가
717         n = c.execute("SELECT count(*) FROM quote_handoff WHERE company_id=? AND receipt_no LIKE ?", (user.company, day + "%")).fetchone()[0]
718         c.execute("INSERT INTO quote_handoff(company_id,plant_code,approval_key,request_key,actor,selection_reason,content_hash,receipt_no) VALUES (?,?,?,?,?,?,?,?)",
719                   (user.company, user.plant, approval_key, pr_key(pr["id"]), user.login, reason, sent, f"{day}{n + 1:03d}"))
720         c.executemany("INSERT INTO quote_handoff_offer VALUES (?,?,?,?)", [(user.company, approval_key, oid, i) for i, oid in enumerate(wanted, 1)])
721         audit(c, user, "quote_handoff", approval_key, None, "received", f"{pr_key(pr['id'])} 추천 견적 {len(wanted)}건 수신")
722         return 201, handoff_view(c, user.company, approval_key, replay=False)
723 
724 
725 def record_handoff_offers(c, user: User, pr: dict, offers: list) -> list[int]:
726     """Ven:Fit 이 보낸 견적 내용을 ERP 문서로 남긴다: 견적요청서 하나 + 공급사별 발송 건(sent) + 회신 견적. 회신 견적 ID 를 순서대로 돌려준다.
727     품목은 request_line(PR 줄 번호)으로 가리키고, 견적요청서 줄 번호도 같은 번호로 둔다. ERP 에 없는 공급사·품목은 400.
728     shortcut: 새 approval_key 로 다시 보내면 견적요청서가 하나 더 생긴다. 기존 발송 건에 revision 으로 쌓아야 하면 바꾼다."""
729     key = pr_key(pr["id"])
730     nos = sorted({int(ln.get("request_line", 0)) for off in offers for ln in off.get("lines", [])})
731     made = make_rfq(c, user, {"title": f"Ven:Fit 추천 견적 {key}", "due_at": f"{date.today()} 23:59",
732                               "lines": [{"request_key": key, "request_line": n, "line_no": n} for n in nos],
733                               "suppliers": [{"supplier": need(off, "supplier")[0], "contact": off.get("contact", "S1")} for off in offers]})
734     out = []
735     for off, doc in zip(offers, made["documents"]):
736         _sent(c, user, doc["order_id"], "Ven:Fit 으로 견적요청·회신")
737         out.append(record_offer(c, user, doc["order_id"], {**off, "lines": [{**ln, "order_line": ln.get("request_line")} for ln in off.get("lines", [])]}))
738     return out
739 
740 
741 def handoff_view(c, company: str, approval_key: str, replay: bool) -> dict:
742     h = one(c.execute("SELECT * FROM quote_handoff WHERE company_id=? AND approval_key=?", (company, approval_key)))
743     offers = rows(c.execute("SELECT native_offer_key, rank FROM quote_handoff_offer WHERE company_id=? AND approval_key=? ORDER BY rank", (company, approval_key)))
744     return {"receipt_no": h["receipt_no"], "approval_key": approval_key, "request_key": h["request_key"], "actor": h["actor"], "selection_reason": h["selection_reason"],
745             "received_at": h["created_at"], "replay": replay,
746             "offers": [{"rank": o["rank"], **offer_view(c, company, int(o["native_offer_key"]), pr_id(h["request_key"]))} for o in offers]}
747 
748 
749 @app.route("GET", "/quote-handoffs")
750 def list_handoffs(req):
751     user = resolve_user(req)
752     with store.read() as c:
753         sql = "SELECT approval_key FROM quote_handoff WHERE company_id=? AND plant_code=?"
754         args: list = [user.company, user.plant]
755         if req.query.get("request_key"):
756             sql += " AND request_key=?"; args.append(req.query["request_key"].upper())
757         return [handoff_view(c, user.company, r["approval_key"], replay=False) for r in rows(c.execute(sql + " ORDER BY created_at", args))]
```

