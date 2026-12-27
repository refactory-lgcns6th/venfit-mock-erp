"""도담푸드 입고 서비스: 입고의뢰 → 입고 → 입고검사 → 재고 반영.

K-ERP 참고 DDL이 막지 못하던 규칙을 여기서 강제한다.
- 과입고 금지 (누적 입고 ≤ 발주 수량)
- 입고의뢰 필수 사업장이면 의뢰 번호 필수, 의뢰 수량 이내
- 검사 필수 사업장이면 검사 뒤에만 재고 반영, 반영 수량 = 합격 수량
- 같은 입고를 두 번 재고에 반영하지 않음
적용 규칙은 발주에 찍힌 구매 단계 설정 버전을 따른다.
"""
from datetime import datetime
from pathlib import Path

from dodam.common import COMPANY, QC, RCV, SEED_ENV, URLS, authorize, db_env, master
from kit.events import emit, start_relay
from kit.web import App, HttpError, Store, call, need, one, qty, rows

store = Store(db_env("receiving"), Path(__file__).parent, "dodam-receiving.sqlite3", SEED_ENV)
app = App("dodam-receiving")
app.on_startup(store.init)
app.on_startup(lambda: start_relay(store))


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def order_line(site: str, no: str, line: int) -> dict:
    st, ol = call(URLS["purchase"], "GET", f"/internal/orders/{site}/{no}/lines/{line}")
    if st == 404:
        raise HttpError(404, f"발주 라인을 찾을 수 없습니다: {no}/{line}")
    if st != 200:
        raise HttpError(502, "구매 서비스 응답 오류")
    return ol


def policy(site: str, version: int) -> dict:
    st, p = master(f"/internal/policies/{site}/{version}")
    if st != 200:
        raise HttpError(409, f"구매 단계 설정 v{version} 을 찾을 수 없습니다.")
    return p


def open_line(site: str, no: str, line: int) -> dict:
    ol = order_line(site, no, line)
    if ol["order_state"] != "issued":
        raise HttpError(409, f"발행된 발주가 아닙니다. ({ol['order_state']})")
    if ol["closed"]:
        raise HttpError(409, "종결된 발주입니다.")
    return ol


def sums(c, site, no, line) -> dict:
    q = lambda sql: c.execute(sql, (COMPANY, site, no, line)).fetchone()[0]
    w = "WHERE company_code=? AND site_code=? AND order_no=? AND order_line=?"
    return {"advised": q(f"SELECT COALESCE(SUM(advised_qty_milli),0) FROM receipt_advice {w}"),
            "received": q(f"SELECT COALESCE(SUM(received_qty_milli),0) FROM receipt {w}"),
            "accepted": q(f"SELECT COALESCE(SUM(accepted_qty_milli),0) FROM receipt_inspection {w}"),
            "rejected": q(f"SELECT COALESCE(SUM(rejected_qty_milli),0) FROM receipt_inspection {w}"),
            "posted": q(f"SELECT COALESCE(SUM(qty_milli),0) FROM stock_in_event {w}")}


def next_no(c, table, col, prefix, site) -> str:
    base = f"{prefix}{datetime.now():%Y%m%d}"
    n = c.execute(f"SELECT count(*) FROM {table} WHERE company_code=? AND site_code=? AND {col} LIKE ?", (COMPANY, site, base + "%")).fetchone()[0]
    return f"{base}{n + 1:03d}"


@app.route("POST", "/sites/{site}/advices")
def create_advice(req):
    site = req.params["site"]
    emp = authorize(req, RCV, "create")
    d = req.json
    no, line, q_ = need(d, "order_no", "order_line", "qty")
    m = int(round(float(q_) * 1000))
    ol = open_line(site, no, int(line))
    with store.write() as c:
        s = sums(c, site, no, int(line))
        if s["advised"] + m > ol["ordered_qty_milli"]:
            raise HttpError(409, f"입고의뢰 합계가 발주 수량({qty(ol['ordered_qty_milli'])})을 넘습니다.")
        adv = next_no(c, "receipt_advice", "advice_no", "RA", site)
        c.execute("INSERT INTO receipt_advice VALUES (?,?,?,?,?,?,?,?)", (COMPANY, site, no, int(line), adv, m, d.get("advised_on") or now()[:10], emp))
        return 201, {"advice_no": adv, "order_no": no, "order_line": int(line), "advised": qty(m)}


@app.route("POST", "/sites/{site}/receipts")
def create_receipt(req):
    site = req.params["site"]
    emp = authorize(req, RCV, "create")
    d = req.json
    no, line, q_ = need(d, "order_no", "order_line", "qty")
    line, m, advice = int(line), int(round(float(q_) * 1000)), d.get("advice_no")
    ol = open_line(site, no, line)
    pol = policy(site, ol["policy_version"])
    with store.write() as c:
        s = sums(c, site, no, line)
        if s["received"] + m > ol["ordered_qty_milli"]:
            raise HttpError(409, f"과입고입니다. 발주 {qty(ol['ordered_qty_milli'])}, 기존 입고 {qty(s['received'])}, 이번 {qty(m)}",
                            ordered=qty(ol["ordered_qty_milli"]), received=qty(s["received"]))
        if pol["advice_required"] and not advice:
            raise HttpError(409, f"이 사업장은 입고의뢰가 필수입니다 (설정 v{pol['policy_version']}). advice_no 를 넣으세요.")
        if advice:
            a = one(c.execute("SELECT * FROM receipt_advice WHERE company_code=? AND site_code=? AND order_no=? AND order_line=? AND advice_no=?",
                              (COMPANY, site, no, line, advice)))
            if not a:
                raise HttpError(400, f"입고의뢰가 없습니다: {advice}")
            used = c.execute("SELECT COALESCE(SUM(received_qty_milli),0) FROM receipt WHERE company_code=? AND site_code=? AND order_no=? AND order_line=? AND advice_no=?",
                             (COMPANY, site, no, line, advice)).fetchone()[0]
            if used + m > a["advised_qty_milli"]:
                raise HttpError(409, f"입고의뢰 수량({qty(a['advised_qty_milli'])})을 넘습니다.")
        rno = next_no(c, "receipt", "receipt_no", "GR", site)
        c.execute("INSERT INTO receipt(company_code,site_code,order_no,order_line,receipt_no,advice_no,received_qty_milli,recorded_at,recorded_by,policy_version) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (COMPANY, site, no, line, rno, advice, m, d.get("recorded_at") or now(), emp, ol["policy_version"]))
        return 201, {"receipt_no": rno, "order_no": no, "order_line": line, "received": qty(m),
                     "inspection_required": bool(pol["inspection_required"]), "policy_version": pol["policy_version"]}


def load_receipt(c, site, no, line, rno) -> dict:
    r = one(c.execute("SELECT * FROM receipt WHERE company_code=? AND site_code=? AND order_no=? AND order_line=? AND receipt_no=?",
                      (COMPANY, site, no, int(line), rno)))
    if not r:
        raise HttpError(404, "입고를 찾을 수 없습니다.")
    return r


@app.route("POST", "/sites/{site}/receipts/{no}/{line}/{rno}/inspection")
def inspect(req):
    p = req.params
    emp = authorize(req, QC, "create")
    d = req.json
    acc, rej = int(round(float(d.get("accepted", 0)) * 1000)), int(round(float(d.get("rejected", 0)) * 1000))
    with store.write() as c:
        r = load_receipt(c, p["site"], p["no"], p["line"], p["rno"])
        if r["posted_at"]:
            raise HttpError(409, "재고에 반영된 입고는 검사를 등록할 수 없습니다. 검사는 재고 반영 전에 합니다.")
        if acc + rej != r["received_qty_milli"]:
            raise HttpError(409, f"합격 + 불합격 수량이 입고 수량({qty(r['received_qty_milli'])})과 같아야 합니다.")
        if rej and not d.get("reject_reason"):
            raise HttpError(400, "불합격 수량이 있으면 reject_reason 이 필요합니다.")
        c.execute("INSERT INTO receipt_inspection VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (COMPANY, p["site"], p["no"], int(p["line"]), p["rno"], acc, rej, d.get("reject_reason", ""), emp, now()))
        return 201, {"receipt_no": p["rno"], "accepted": qty(acc), "rejected": qty(rej)}


@app.route("POST", "/sites/{site}/receipts/{no}/{line}/{rno}/post")
def post_stock(req):
    """재고 반영. 검사 필수면 합격 수량만, 아니면 (검사가 있으면 합격, 없으면) 입고 수량. 두 번 부르면 처음 결과를 준다."""
    p = req.params
    emp = authorize(req, RCV, "post")
    ol = order_line(p["site"], p["no"], int(p["line"]))
    with store.write() as c:
        r = load_receipt(c, p["site"], p["no"], p["line"], p["rno"])
        done = one(c.execute("SELECT * FROM stock_in_event WHERE company_code=? AND site_code=? AND order_no=? AND order_line=? AND receipt_no=?",
                             (COMPANY, p["site"], p["no"], int(p["line"]), p["rno"])))
        if done:
            return 200, {"receipt_no": p["rno"], "posted": qty(done["qty_milli"]), "replay": True}
        pol = policy(p["site"], r["policy_version"])
        ins = one(c.execute("SELECT * FROM receipt_inspection WHERE company_code=? AND site_code=? AND order_no=? AND order_line=? AND receipt_no=?",
                            (COMPANY, p["site"], p["no"], int(p["line"]), p["rno"])))
        if pol["inspection_required"] and not ins:
            raise HttpError(409, f"이 사업장은 입고검사 뒤에만 재고에 반영합니다 (설정 v{pol['policy_version']}).")
        m = ins["accepted_qty_milli"] if ins else r["received_qty_milli"]
        if m <= 0:
            raise HttpError(409, "합격 수량이 0이라 재고에 반영할 수량이 없습니다.")
        at = now()
        c.execute("INSERT INTO stock_in_event VALUES (?,?,?,?,?,?,?,?,?)", (COMPANY, p["site"], p["no"], int(p["line"]), p["rno"], ol["item_code"], m, at, emp))
        c.execute("UPDATE receipt SET posted_at=? WHERE company_code=? AND site_code=? AND order_no=? AND order_line=? AND receipt_no=?",
                  (at, COMPANY, p["site"], p["no"], int(p["line"]), p["rno"]))
        emit(c, "dodam.receiving.events", "StockPosted", f"{p['site']}/{p['no']}",
             {"site": p["site"], "order_no": p["no"], "order_line": int(p["line"]), "receipt_no": p["rno"],
              "item_code": ol["item_code"], "qty_milli": m, "posted_at": at})
        return 201, {"receipt_no": p["rno"], "posted": qty(m), "replay": False}


@app.route("GET", "/sites/{site}/receipts")
def list_receipts(req):
    """입고 행 조회(?order_no= 로 좁힘). 입고일·입고 수량·검사·재고 반영과 발주 행 참조. Ven:Fit 이 입고 실적 원자료로 읽는다.
    거래처·품목은 발주 행을 구매 서비스 /internal 로 확인해 붙인다(서비스 간 FK 없음). 도담에는 입고 취소(역분개)가 없어 그 표시도 없다."""
    site = req.params["site"]
    authorize(req, RCV, "read")
    sql = ("SELECT r.order_no, r.order_line, r.receipt_no, r.advice_no, r.received_qty_milli, r.recorded_at, i.accepted_qty_milli, i.rejected_qty_milli, "
           "s.qty_milli AS posted_qty_milli, s.posted_at FROM receipt r "
           "LEFT JOIN receipt_inspection i USING (company_code, site_code, order_no, order_line, receipt_no) "
           "LEFT JOIN stock_in_event s USING (company_code, site_code, order_no, order_line, receipt_no) WHERE r.company_code=? AND r.site_code=?")
    args = [COMPANY, site]
    if req.query.get("order_no"):
        sql += " AND r.order_no=?"; args.append(req.query["order_no"])
    with store.read() as c:
        # 조건은 고정 문구만 붙이고 값은 바인딩
        # nosemgrep: sqlalchemy-execute-raw-query
        out = rows(c.execute(sql + " ORDER BY r.recorded_at, r.receipt_no", args))
    lines: dict = {}
    for r in out:
        key = (r["order_no"], r["order_line"])
        ol = lines.get(key) or lines.setdefault(key, order_line(site, *key))
        r.update(vendor_code=ol["vendor_code"], item_code=ol["item_code"])
    return out


@app.route("GET", "/internal/orders/{site}/{no}/received")
def internal_received(req):
    """구매 서비스용. 발주에 입고된 수량 합(발주 취소 전에 확인한다)."""
    p = req.params
    with store.read() as c:
        n = c.execute("SELECT COALESCE(SUM(received_qty_milli),0) FROM receipt WHERE company_code=? AND site_code=? AND order_no=?",
                      (COMPANY, p["site"], p["no"])).fetchone()[0]
    return {"received_milli": n}


@app.route("GET", "/sites/{site}/orders/{no}/lines/{line}/status")
def line_status(req):
    """발주 라인 단계별 수량. 미도착 = 발주 − 입고, 재고 반영 = 합격(또는 입고) 반영분. 화면이 검사 대기를 알도록 발주 때 설정도 준다."""
    p = req.params
    authorize(req, RCV, "read")
    ol = order_line(p["site"], p["no"], int(p["line"]))
    pol = policy(p["site"], ol["policy_version"])
    with store.read() as c:
        s = sums(c, p["site"], p["no"], int(p["line"]))
        receipts = rows(c.execute(
            "SELECT r.receipt_no, r.advice_no, r.received_qty_milli, r.posted_at, i.accepted_qty_milli, i.rejected_qty_milli FROM receipt r "
            "LEFT JOIN receipt_inspection i USING (company_code, site_code, order_no, order_line, receipt_no) "
            "WHERE r.company_code=? AND r.site_code=? AND r.order_no=? AND r.order_line=? ORDER BY r.receipt_no", (COMPANY, p["site"], p["no"], int(p["line"]))))
    for r in receipts:
        for k in ("received_qty_milli", "accepted_qty_milli", "rejected_qty_milli"):
            r[k.replace("_qty_milli", "")] = qty(r.pop(k))
    return {"order_no": p["no"], "order_line": int(p["line"]), "item_code": ol["item_code"], "order_state": ol["order_state"],
            "ordered": qty(ol["ordered_qty_milli"]), "advised": qty(s["advised"]), "received": qty(s["received"]),
            "accepted": qty(s["accepted"]), "rejected": qty(s["rejected"]), "posted": qty(s["posted"]),
            "not_arrived": qty(ol["ordered_qty_milli"] - s["received"]), "inspection_required": bool(pol["inspection_required"]), "receipts": receipts}
