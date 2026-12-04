"""한빛유통 가상 ERP 데이터베이스 생성 스크립트 (실습용, 모든 데이터는 가상)

- 기간: 2026-09-01 ~ 2026-11-30 (3개월)
- 품목 200, 거래처 50(매입처 30 + 매출처 20), 매장 12
- 같은 시드로 실행하면 항상 같은 데이터가 만들어진다.
- 이상 데이터(재고 부족·장기 미수금·중복 전표)는 STEP 2에서 따로 심는다. 이 스크립트는 정상 데이터만 만든다.
"""
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

SEED = 20261203
START = date(2026, 9, 1)
END = date(2026, 11, 30)

random.seed(SEED)
db_path = Path(sys.argv[1] if len(sys.argv) > 1 else "hanbit_erp.db")
if db_path.exists():
    db_path.unlink()
con = sqlite3.connect(db_path)
cur = con.cursor()

cur.executescript("""
PRAGMA foreign_keys = ON;

CREATE TABLE departments (
    dept_code   TEXT PRIMARY KEY,
    dept_name   TEXT NOT NULL
);

CREATE TABLE erp_users (
    user_id     TEXT PRIMARY KEY,
    user_name   TEXT NOT NULL,
    dept_code   TEXT NOT NULL REFERENCES departments(dept_code),
    role        TEXT NOT NULL CHECK (role IN ('조회','담당','승인','관리')),
    store_code  TEXT REFERENCES stores(store_code),
    is_active   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE stores (
    store_code  TEXT PRIMARY KEY,
    store_name  TEXT NOT NULL,
    region      TEXT NOT NULL,
    store_type  TEXT NOT NULL CHECK (store_type IN ('직영','가맹')),
    open_date   TEXT NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE item_categories (
    category_code TEXT PRIMARY KEY,
    category_name TEXT NOT NULL
);

CREATE TABLE partners (
    partner_code  TEXT PRIMARY KEY,
    partner_name  TEXT NOT NULL,
    partner_type  TEXT NOT NULL CHECK (partner_type IN ('매입처','매출처')),
    biz_no        TEXT NOT NULL,
    contact_name  TEXT,
    phone         TEXT,
    payment_days  INTEGER NOT NULL,
    credit_limit  INTEGER,
    is_active     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE items (
    item_code     TEXT PRIMARY KEY,
    item_name     TEXT NOT NULL,
    category_code TEXT NOT NULL REFERENCES item_categories(category_code),
    unit          TEXT NOT NULL,
    cost_price    INTEGER NOT NULL,
    sale_price    INTEGER NOT NULL,
    supplier_code TEXT NOT NULL REFERENCES partners(partner_code),
    safety_stock  INTEGER NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE inventory (
    store_code  TEXT NOT NULL REFERENCES stores(store_code),
    item_code   TEXT NOT NULL REFERENCES items(item_code),
    qty_on_hand INTEGER NOT NULL,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (store_code, item_code)
);

CREATE TABLE sales_orders (
    order_no      TEXT PRIMARY KEY,
    order_date    TEXT NOT NULL,
    channel       TEXT NOT NULL CHECK (channel IN ('매장','B2B')),
    store_code    TEXT NOT NULL REFERENCES stores(store_code),
    customer_code TEXT REFERENCES partners(partner_code),
    total_amount  INTEGER NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('완료','취소'))
);

CREATE TABLE sales_order_lines (
    order_no   TEXT NOT NULL REFERENCES sales_orders(order_no),
    line_no    INTEGER NOT NULL,
    item_code  TEXT NOT NULL REFERENCES items(item_code),
    qty        INTEGER NOT NULL,
    unit_price INTEGER NOT NULL,
    amount     INTEGER NOT NULL,
    PRIMARY KEY (order_no, line_no)
);

CREATE TABLE purchase_orders (
    po_no         TEXT PRIMARY KEY,
    po_date       TEXT NOT NULL,
    supplier_code TEXT NOT NULL REFERENCES partners(partner_code),
    store_code    TEXT NOT NULL REFERENCES stores(store_code),
    total_amount  INTEGER NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('발주','입고완료','취소')),
    created_by    TEXT NOT NULL REFERENCES erp_users(user_id)
);

CREATE TABLE purchase_order_lines (
    po_no      TEXT NOT NULL REFERENCES purchase_orders(po_no),
    line_no    INTEGER NOT NULL,
    item_code  TEXT NOT NULL REFERENCES items(item_code),
    qty        INTEGER NOT NULL,
    unit_cost  INTEGER NOT NULL,
    amount     INTEGER NOT NULL,
    PRIMARY KEY (po_no, line_no)
);

CREATE TABLE receivables (
    invoice_no    TEXT PRIMARY KEY,
    order_no      TEXT NOT NULL REFERENCES sales_orders(order_no),
    customer_code TEXT NOT NULL REFERENCES partners(partner_code),
    invoice_date  TEXT NOT NULL,
    due_date      TEXT NOT NULL,
    amount        INTEGER NOT NULL,
    paid_amount   INTEGER NOT NULL DEFAULT 0,
    last_paid_date TEXT
);

CREATE TABLE vouchers (
    voucher_no    TEXT PRIMARY KEY,
    voucher_date  TEXT NOT NULL,
    voucher_type  TEXT NOT NULL CHECK (voucher_type IN ('매출','매입','입금','출금')),
    partner_code  TEXT REFERENCES partners(partner_code),
    amount        INTEGER NOT NULL,
    ref_no        TEXT,
    description   TEXT,
    created_by    TEXT NOT NULL REFERENCES erp_users(user_id)
);

CREATE TABLE sales_targets (
    target_month TEXT NOT NULL,
    store_code   TEXT NOT NULL REFERENCES stores(store_code),
    target_amount INTEGER NOT NULL,
    PRIMARY KEY (target_month, store_code)
);

CREATE INDEX idx_so_date ON sales_orders(order_date);
CREATE INDEX idx_so_store ON sales_orders(store_code);
CREATE INDEX idx_sol_item ON sales_order_lines(item_code);
CREATE INDEX idx_po_date ON purchase_orders(po_date);
CREATE INDEX idx_rcv_customer ON receivables(customer_code);
CREATE INDEX idx_vch_partner ON vouchers(partner_code, amount);
""")

# ---------- 부서·매장 ----------
depts = [("D10", "경영지원팀"), ("D20", "영업팀"), ("D30", "구매팀"),
         ("D40", "재무팀"), ("D50", "IT팀"), ("D60", "매장운영팀")]
cur.executemany("INSERT INTO departments VALUES (?,?)", depts)

store_defs = [
    ("S01", "강남점", "서울", "직영", "2015-03-02"), ("S02", "잠실점", "서울", "직영", "2016-05-10"),
    ("S03", "홍대점", "서울", "직영", "2017-04-01"), ("S04", "노원점", "서울", "가맹", "2018-09-15"),
    ("S05", "분당점", "경기", "직영", "2016-11-20"), ("S06", "일산점", "경기", "가맹", "2019-02-11"),
    ("S07", "수원점", "경기", "직영", "2018-06-01"), ("S08", "인천점", "인천", "가맹", "2020-03-16"),
    ("S09", "대전점", "대전", "직영", "2019-08-05"), ("S10", "대구점", "대구", "가맹", "2021-04-12"),
    ("S11", "부산점", "부산", "직영", "2017-10-23"), ("S12", "광주점", "광주", "가맹", "2022-07-04"),
]
cur.executemany("INSERT INTO stores (store_code,store_name,region,store_type,open_date) VALUES (?,?,?,?,?)", store_defs)
store_codes = [s[0] for s in store_defs]
# 매장 규모 가중치 (매출 차이를 만들기 위함)
store_weight = dict(zip(store_codes, [1.5, 1.4, 1.2, 0.8, 1.3, 0.9, 1.1, 0.8, 1.0, 0.85, 1.25, 0.7]))

# ---------- ERP 사용자 (개인정보·급여 없음) ----------
surnames = "김이박최정강조윤장임한오서신권황안송류홍"
given = ["민준", "서연", "도윤", "지우", "하준", "서윤", "지호", "하은", "준우", "수아", "현우", "지민",
         "우진", "지수", "예준", "채원", "시우", "다은", "건우", "유나"]
used_names = set()

def person():
    while True:
        n = random.choice(surnames) + random.choice(given)
        if n not in used_names:
            used_names.add(n)
            return n

users = [("U001", "정우진", "D50", "관리", None), ("U002", "한지수", "D30", "담당", None)]
used_names.update(["정우진", "한지수"])
uid = 3
for dept, cnt, role_pool in [("D10", 4, ["조회", "담당"]), ("D20", 8, ["조회", "담당", "승인"]),
                             ("D30", 5, ["담당", "승인"]), ("D40", 5, ["담당", "승인"]),
                             ("D50", 1, ["관리"])]:
    for _ in range(cnt):
        users.append((f"U{uid:03d}", person(), dept, random.choice(role_pool), None))
        uid += 1
for sc in store_codes:  # 매장별 점장(승인) 1 + 직원(담당) 2
    users.append((f"U{uid:03d}", person(), "D60", "승인", sc)); uid += 1
    for _ in range(2):
        users.append((f"U{uid:03d}", person(), "D60", "담당", sc)); uid += 1
cur.executemany("INSERT INTO erp_users (user_id,user_name,dept_code,role,store_code) VALUES (?,?,?,?,?)", users)
purchase_staff = [u[0] for u in users if u[2] == "D30"]
finance_staff = [u[0] for u in users if u[2] == "D40"]

# ---------- 품목 분류 ----------
categories = [
    ("C01", "주방용품", ["프라이팬", "냄비", "도마", "밀폐용기", "수저세트", "주방가위", "물병", "머그컵"], "개", (3000, 35000)),
    ("C02", "욕실용품", ["샴푸", "바디워시", "칫솔", "치약", "수건", "욕실화", "비누", "샤워볼"], "개", (1500, 15000)),
    ("C03", "세탁·청소", ["세탁세제", "섬유유연제", "주방세제", "물티슈", "고무장갑", "청소포", "락스", "수세미"], "개", (1000, 18000)),
    ("C04", "수납·정리", ["수납박스", "옷걸이", "정리함", "선반", "압축팩", "바구니", "서랍장", "후크"], "개", (2000, 40000)),
    ("C05", "생활잡화", ["우산", "건전지", "멀티탭", "슬리퍼", "쿠션", "방향제", "양초", "휴지"], "개", (1500, 25000)),
    ("C06", "식품·음료", ["생수", "커피믹스", "라면", "과자", "즉석밥", "차", "견과류", "음료"], "박스", (2000, 20000)),
    ("C07", "문구·사무", ["볼펜", "노트", "테이프", "가위", "파일", "포스트잇", "스테이플러", "형광펜"], "개", (800, 9000)),
    ("C08", "반려동물", ["사료", "간식", "배변패드", "모래", "장난감", "급식기", "샴푸", "하네스"], "개", (2000, 45000)),
]
cur.executemany("INSERT INTO item_categories VALUES (?,?)", [(c[0], c[1]) for c in categories])

# ---------- 거래처 ----------
sup_prefix = ["대한", "한솔", "우리", "미래", "동방", "새한", "제일", "청운", "하나", "태성",
              "삼진", "금강", "현대", "세종", "신일"]
sup_suffix = ["산업", "물산", "상사", "리빙", "생활"]
cust_names = ["(주)오피스원", "(주)스마트빌딩관리", "그린호텔", "바른학원", "(주)누리카페", "행복요양원",
              "(주)탑건설", "서울헬스클럽", "(주)드림오피스", "하늘어린이집", "(주)한결병원", "온누리교회",
              "(주)블루펜션", "새봄유치원", "(주)코리아물류", "미소치과", "(주)제이텍", "참좋은복지관",
              "(주)리더스호텔", "푸른고시원"]

partners = []
used_sup = set()
for i in range(30):
    while True:
        n = random.choice(sup_prefix) + random.choice(sup_suffix)
        if n not in used_sup:
            used_sup.add(n); break
    partners.append((f"V{i+1:03d}", f"(주){n}", "매입처",
                     f"{random.randint(100,899)}-{random.randint(10,99)}-{random.randint(10000,99999)}",
                     person(), f"02-{random.randint(200,999)}-{random.randint(1000,9999)}",
                     random.choice([30, 45, 60]), None))
for i, n in enumerate(cust_names):
    partners.append((f"C{i+1:03d}", n, "매출처",
                     f"{random.randint(100,899)}-{random.randint(10,99)}-{random.randint(10000,99999)}",
                     person(), f"0{random.choice([2,31,32,51,53])}-{random.randint(200,999)}-{random.randint(1000,9999)}",
                     random.choice([30, 30, 45, 60]), random.choice([5, 10, 20, 30]) * 1_000_000))
cur.executemany("INSERT INTO partners (partner_code,partner_name,partner_type,biz_no,contact_name,phone,payment_days,credit_limit) VALUES (?,?,?,?,?,?,?,?)", partners)
supplier_codes = [p[0] for p in partners if p[2] == "매입처"]
customer_codes = [p[0] for p in partners if p[2] == "매출처"]
customer_terms = {p[0]: p[6] for p in partners if p[2] == "매출처"}
# 분류별 주 공급처 배정
cat_suppliers = {c[0]: random.sample(supplier_codes, 4) for c in categories}

# ---------- 품목 200 ----------
variants = ["", "대", "소", "프리미엄", "실속형", "2입", "리필"]
items = []
n = 1
for cat_code, _, bases, unit, (lo, hi) in categories:
    names = set()
    while len(names) < 25:
        names.add((random.choice(bases) + " " + random.choice(variants)).strip())
    for name in sorted(names):
        sale = round(random.randint(lo, hi), -2)
        cost = round(sale * random.uniform(0.55, 0.75), -1)
        items.append((f"P-{n:04d}", name, cat_code, unit, int(cost), int(sale),
                      random.choice(cat_suppliers[cat_code]), random.choice([5, 10, 10, 15, 20, 30])))
        n += 1
cur.executemany("INSERT INTO items (item_code,item_name,category_code,unit,cost_price,sale_price,supplier_code,safety_stock) VALUES (?,?,?,?,?,?,?,?)", items)
item_by_code = {it[0]: it for it in items}
# 인기도 가중치: 저가 품목이 더 잘 팔리게
item_codes = [it[0] for it in items]
popularity = [1 / (it[5] ** 0.5) * random.uniform(0.5, 1.5) for it in items]

# ---------- 판매 (매장 + B2B) ----------
sales_orders, sales_lines = [], []
sold_qty = {}  # (store,item) -> qty
day = START
seq = 0
while day <= END:
    wd = day.weekday()
    day_factor = 1.35 if wd >= 5 else 1.0
    if day.month == 11 and day.day >= 20:
        day_factor *= 1.15  # 연말 준비 수요
    for sc in store_codes:
        n_orders = max(3, int(random.gauss(14, 3) * store_weight[sc] * day_factor))
        for _ in range(n_orders):
            seq += 1
            ono = f"SO{day:%y%m%d}-{seq:06d}"
            status = "취소" if random.random() < 0.01 else "완료"
            chosen = random.choices(item_codes, weights=popularity, k=random.randint(1, 4))
            total = 0
            for ln, ic in enumerate(dict.fromkeys(chosen), 1):
                q = random.choices([1, 2, 3, 4], weights=[60, 25, 10, 5])[0]
                price = item_by_code[ic][5]
                amt = q * price
                sales_lines.append((ono, ln, ic, q, price, amt))
                total += amt
                if status == "완료":
                    sold_qty[(sc, ic)] = sold_qty.get((sc, ic), 0) + q
            sales_orders.append((ono, day.isoformat(), "매장", sc, None, total, status))
    # B2B 주문: 평일에 하루 0~3건
    if wd < 5:
        for _ in range(random.choices([0, 1, 2, 3], weights=[25, 40, 25, 10])[0]):
            seq += 1
            ono = f"SO{day:%y%m%d}-{seq:06d}"
            cc = random.choice(customer_codes)
            sc = random.choice(store_codes[:3] + ["S05", "S11"])  # 출고 담당 매장
            chosen = random.sample(item_codes, random.randint(3, 8))
            total = 0
            for ln, ic in enumerate(chosen, 1):
                q = random.randint(10, 60)
                price = int(round(item_by_code[ic][5] * 0.9, -1))  # B2B 10% 할인
                amt = q * price
                sales_lines.append((ono, ln, ic, q, price, amt))
                total += amt
                sold_qty[(sc, ic)] = sold_qty.get((sc, ic), 0) + q
            sales_orders.append((ono, day.isoformat(), "B2B", sc, cc, total, "완료"))
    day += timedelta(days=1)
cur.executemany("INSERT INTO sales_orders VALUES (?,?,?,?,?,?,?)", sales_orders)
cur.executemany("INSERT INTO sales_order_lines VALUES (?,?,?,?,?,?)", sales_lines)

# ---------- 발주 (매입) ----------
pos, po_lines = [], []
po_seen = set()
pseq = 0
day = START
while day <= END:
    if day.weekday() in (0, 3):  # 월·목 발주
        for sc in store_codes:
            # 매장당 발주 1~2건, 공급처별
            for sup in random.sample(supplier_codes, random.randint(1, 2)):
                sup_items = [it for it in items if it[6] == sup]
                if not sup_items:
                    continue
                pseq += 1
                pno = f"PO{day:%y%m%d}-{pseq:05d}"
                # 같은 공급처·같은 금액 발주가 우연히 생기지 않게 다시 뽑는다 (STEP 2 중복 전표 점검의 기준선을 0건으로 유지)
                while True:
                    lines = []
                    for ln, it in enumerate(random.sample(sup_items, min(len(sup_items), random.randint(2, 6))), 1):
                        q = random.choice([10, 15, 20, 25, 30, 40, 50])
                        lines.append((pno, ln, it[0], q, it[4], q * it[4]))
                    total = sum(l[5] for l in lines)
                    if (sup, total) not in po_seen:
                        po_seen.add((sup, total))
                        break
                po_lines.extend(lines)
                status = "발주" if (END - day).days < 5 else random.choices(["입고완료", "취소"], weights=[97, 3])[0]
                pos.append((pno, day.isoformat(), sup, sc, total, status, random.choice(purchase_staff)))
    day += timedelta(days=1)
cur.executemany("INSERT INTO purchase_orders VALUES (?,?,?,?,?,?,?)", pos)
cur.executemany("INSERT INTO purchase_order_lines VALUES (?,?,?,?,?,?)", po_lines)

# ---------- 현재고 (정상 상태: 모두 안전재고 이상) ----------
inv = []
for sc in store_codes:
    for it in items:
        base = it[7] + random.randint(5, 80)
        inv.append((sc, it[0], base, "2026-11-30 22:00:00"))
cur.executemany("INSERT INTO inventory VALUES (?,?,?,?)", inv)

# ---------- 미수금 (B2B 주문마다 세금계산서 1건) ----------
receivables = []
rseq = 0
for so in sales_orders:
    if so[2] != "B2B":
        continue
    rseq += 1
    inv_date = date.fromisoformat(so[1])
    due = inv_date + timedelta(days=customer_terms[so[4]])
    # 기한이 지난 건은 대부분 회수, 기한 전 건은 일부만 회수 (정상 상태: 90일 초과 미회수 없음)
    if due <= END:
        paid = so[5] if random.random() < 0.9 else int(so[5] * random.choice([0.5, 0.7]))
        pd = min(END, due + timedelta(days=random.randint(-5, 10)))
    else:
        paid = so[5] if random.random() < 0.2 else 0
        pd = min(END, inv_date + timedelta(days=random.randint(5, 20))) if paid else None
    receivables.append((f"INV-{rseq:05d}", so[0], so[4], inv_date.isoformat(), due.isoformat(),
                        so[5], paid, pd.isoformat() if pd else None))
cur.executemany("INSERT INTO receivables VALUES (?,?,?,?,?,?,?,?)", receivables)

# ---------- 전표 ----------
vouchers = []
vseq = 0
def add_voucher(d, vtype, partner, amount, ref, desc, who):
    global vseq
    vseq += 1
    vouchers.append((f"V{d.replace('-', '')[2:]}-{vseq:06d}", d, vtype, partner, amount, ref, desc, who))

for r in receivables:
    add_voucher(r[3], "매출", r[2], r[5], r[0], "B2B 매출 세금계산서 발행", random.choice(finance_staff))
    if r[6] > 0:
        add_voucher(r[7], "입금", r[2], r[6], r[0], "매출채권 입금", random.choice(finance_staff))
for p in pos:
    if p[5] == "입고완료":
        add_voucher(p[1], "매입", p[2], p[4], p[0], "상품 매입", random.choice(purchase_staff))
# 매장 일일 매출 집계 전표
daily = {}
for so in sales_orders:
    if so[2] == "매장" and so[6] == "완료":
        daily[(so[1], so[3])] = daily.get((so[1], so[3]), 0) + so[5]
for (d, sc), amt in sorted(daily.items()):
    add_voucher(d, "매출", None, amt, sc, f"{sc} 매장 일일 매출 집계", random.choice(finance_staff))
vouchers.sort(key=lambda v: (v[1], v[0]))
cur.executemany("INSERT INTO vouchers VALUES (?,?,?,?,?,?,?,?)", vouchers)

# ---------- 매출 목표 (월·매장별) ----------
actual = {}
for so in sales_orders:
    if so[6] == "완료":
        k = (so[1][:7], so[3])
        actual[k] = actual.get(k, 0) + so[5]
targets = []
for (m, sc), amt in sorted(actual.items()):
    # 목표는 실적의 92~110% 사이 → 일부 매장은 달성률 90% 미만이 나오도록
    targets.append((m, sc, int(round(amt * random.uniform(0.92, 1.12), -5))))
cur.executemany("INSERT INTO sales_targets VALUES (?,?,?)", targets)

con.commit()

# ---------- 요약 ----------
for t in ["departments", "erp_users", "stores", "item_categories", "partners", "items", "inventory",
          "sales_orders", "sales_order_lines", "purchase_orders", "purchase_order_lines",
          "receivables", "vouchers", "sales_targets"]:
    print(f"{t:22s} {cur.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>7,}")
con.close()
