# 한빛유통 가상 ERP 테이블 설명서

- 파일: `hanbit_erp.db` (SQLite) · 생성 스크립트: `build_erp_db.py`
- 데이터 기간: 2026-09-01 ~ 2026-11-30 (3개월), 기준일 2026-11-30
- 모든 회사·인물·사업자번호·전화번호·수치는 실습용 가상 데이터다.
- `python build_erp_db.py hanbit_erp.db`로 언제든 같은 데이터를 다시 만들 수 있다 (시드 고정).

## 1. 테이블 한눈에 보기

| 모듈 | 테이블 | 설명 | 행 수 |
|---|---|---|---:|
| 기준정보 | `departments` | 부서 | 6 |
| 기준정보 | `erp_users` | ERP 사용자와 권한 | 61 |
| 기준정보 | `stores` | 매장 | 12 |
| 기준정보 | `item_categories` | 품목 분류 | 8 |
| 기준정보 | `partners` | 거래처 (매입처 30 + 매출처 20) | 50 |
| 기준정보 | `items` | 품목 | 200 |
| 재고 | `inventory` | 매장별 현재고 | 2,400 |
| 판매 | `sales_orders` | 판매 헤더 (매장 판매 + B2B) | 17,777 |
| 판매 | `sales_order_lines` | 판매 품목 명세 | 44,303 |
| 구매 | `purchase_orders` | 발주 헤더 | 368 |
| 구매 | `purchase_order_lines` | 발주 품목 명세 | 1,400 |
| 회계 | `receivables` | 매출채권(미수금) | 76 |
| 회계 | `vouchers` | 전표 | 1,554 |
| 경영 | `sales_targets` | 월·매장별 매출 목표 | 36 |

## 2. 관계도

```
departments ─< erp_users >─ stores
item_categories ─< items >─ partners(매입처)
stores ─< inventory >─ items
stores ─< sales_orders ─< sales_order_lines >─ items
partners(매출처) ─< sales_orders(B2B) ─< receivables
partners(매입처) ─< purchase_orders ─< purchase_order_lines >─ items
partners ─< vouchers        stores ─< sales_targets
```

## 3. 테이블 상세

### departments (부서)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| dept_code | TEXT PK | D10 경영지원, D20 영업, D30 구매, D40 재무, D50 IT, D60 매장운영 |
| dept_name | TEXT | 부서명 |

### erp_users (ERP 사용자)
개인정보·급여 컬럼은 일부러 두지 않았다 (AI 조회 대상 제외 원칙).

| 컬럼 | 형식 | 설명 |
|---|---|---|
| user_id | TEXT PK | U001~U061. U001 정우진(IT, 관리), U002 한지수(구매, 담당) |
| user_name | TEXT | 이름 |
| dept_code | TEXT FK | 소속 부서 |
| role | TEXT | `조회` / `담당` / `승인` / `관리` |
| store_code | TEXT FK | 매장 직원만 값이 있음 (매장별 점장 1 + 직원 2) |
| is_active | INTEGER | 1 사용, 0 중지 |

### stores (매장)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| store_code | TEXT PK | S01 강남점 ~ S12 광주점 |
| store_name | TEXT | 매장명 |
| region | TEXT | 서울·경기·인천·대전·대구·부산·광주 |
| store_type | TEXT | `직영` / `가맹` |
| open_date | TEXT | 개점일 (YYYY-MM-DD) |
| is_active | INTEGER | 1 영업 |

### item_categories (품목 분류)
C01 주방용품, C02 욕실용품, C03 세탁·청소, C04 수납·정리, C05 생활잡화, C06 식품·음료, C07 문구·사무, C08 반려동물 (분류별 25개 품목).

### partners (거래처)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| partner_code | TEXT PK | 매입처 V001~V030, 매출처 C001~C020 |
| partner_name | TEXT | 거래처명 |
| partner_type | TEXT | `매입처`(공급사) / `매출처`(B2B 고객) |
| biz_no | TEXT | 사업자번호 (가상) |
| contact_name, phone | TEXT | 담당자·연락처 (가상) |
| payment_days | INTEGER | 결제 조건(일). 매출처는 이 값으로 미수금 만기일을 계산 |
| credit_limit | INTEGER | 여신 한도(원). 매출처만 값이 있음 |
| is_active | INTEGER | 1 거래 중 |

### items (품목)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| item_code | TEXT PK | P-0001 ~ P-0200 |
| item_name | TEXT | 품목명 (예: 냄비 2입) |
| category_code | TEXT FK | 품목 분류 |
| unit | TEXT | 단위 (개, 박스) |
| cost_price | INTEGER | 매입 단가(원) |
| sale_price | INTEGER | 판매 단가(원) |
| supplier_code | TEXT FK | 주 공급처(매입처) |
| safety_stock | INTEGER | 매장별 안전재고 수량 |
| is_active | INTEGER | 1 판매 중 |

### inventory (매장별 현재고)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| store_code, item_code | PK | 매장 × 품목 (12 × 200) |
| qty_on_hand | INTEGER | 현재고 수량 |
| updated_at | TEXT | 마지막 갱신 시각 (2026-11-30 22:00:00) |

### sales_orders (판매 헤더)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| order_no | TEXT PK | SO + 날짜 + 일련번호 (예: SO260901-000001) |
| order_date | TEXT | 판매일 |
| channel | TEXT | `매장`(일반 고객) / `B2B`(매출처 납품) |
| store_code | TEXT FK | 판매·출고 매장 |
| customer_code | TEXT FK | B2B일 때만 매출처 코드 |
| total_amount | INTEGER | 주문 합계(원) = 명세 amount 합 |
| status | TEXT | `완료` / `취소` (약 1%가 취소) |

> 매출 집계는 항상 `status = '완료'`만 쓴다.

### sales_order_lines (판매 명세)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| order_no, line_no | PK | 판매번호 + 줄 번호 |
| item_code | TEXT FK | 품목 |
| qty | INTEGER | 수량 |
| unit_price | INTEGER | 판매 단가 (B2B는 정가의 90%) |
| amount | INTEGER | qty × unit_price |

### purchase_orders (발주 헤더)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| po_no | TEXT PK | PO + 날짜 + 일련번호 |
| po_date | TEXT | 발주일 (매주 월·목) |
| supplier_code | TEXT FK | 매입처 |
| store_code | TEXT FK | 입고 매장 |
| total_amount | INTEGER | 발주 합계(원) |
| status | TEXT | `발주`(미입고) / `입고완료` / `취소` |
| created_by | TEXT FK | 작성자 (구매팀) |

### purchase_order_lines (발주 명세)
po_no, line_no(PK), item_code, qty, unit_cost, amount — 구조는 판매 명세와 같다.

### receivables (매출채권·미수금)
B2B 판매 1건마다 세금계산서 1건이 생긴다.

| 컬럼 | 형식 | 설명 |
|---|---|---|
| invoice_no | TEXT PK | INV-00001 ~ |
| order_no | TEXT FK | 원 판매번호 |
| customer_code | TEXT FK | 매출처 |
| invoice_date | TEXT | 발행일 |
| due_date | TEXT | 만기일 = 발행일 + 거래처 payment_days |
| amount | INTEGER | 청구 금액 |
| paid_amount | INTEGER | 회수 금액 |
| last_paid_date | TEXT | 마지막 입금일 (미입금이면 NULL) |

> 미수 잔액 = `amount - paid_amount`. 연체일 = 기준일 − due_date.

### vouchers (전표)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| voucher_no | TEXT PK | V + 날짜 + 일련번호 |
| voucher_date | TEXT | 전표일 |
| voucher_type | TEXT | `매출` / `매입` / `입금` / `출금` |
| partner_code | TEXT FK | 거래처 (매장 일일 매출 집계 전표는 NULL) |
| amount | INTEGER | 금액 |
| ref_no | TEXT | 근거 문서 번호 (INV-, PO-, 또는 매장 코드) |
| description | TEXT | 적요 |
| created_by | TEXT FK | 작성자 |

### sales_targets (매출 목표)
| 컬럼 | 형식 | 설명 |
|---|---|---|
| target_month, store_code | PK | YYYY-MM × 매장 |
| target_amount | INTEGER | 월 매출 목표(원). 실적의 92~112% 범위에서 정해 매장마다 달성률이 다르게 나온다 |

## 4. 현재 데이터 상태 (기준선)

| 항목 | 값 |
|---|---|
| 3개월 매출 (완료 기준) | 매장 약 7.71억 원 + B2B 약 1.95억 원 |
| 월별 매출 | 9월 약 3.24억, 10월 약 3.33억, 11월 약 3.10억 |
| 미수 잔액 | 22건, 약 4,123만 원 (최장 연체 59일) |
| 달성률 90% 미만 (월·매장) | 1건: 2026-11 S06 일산점 89.8% (매장 + B2B 완료 매출 기준) |
| 안전재고 미달 | **0건** |
| 90일 초과 미수금 | **0건** |
| 같은 유형·거래처·금액 전표 | **0건** |

이상 데이터는 일부러 넣지 않았다. STEP 2(4주차)에서 재고 부족 5건, 장기 미수금 3건, 중복 전표 2건을 심으면, 점검 쿼리가 찾아야 할 정답이 정확히 10건이 된다.

## 5. 자주 쓰는 조회 예시

```sql
-- 지난달(11월) 매장별 매출 상위 5곳
SELECT s.store_name, SUM(o.total_amount) AS 매출
FROM sales_orders o JOIN stores s USING (store_code)
WHERE o.status = '완료' AND o.order_date BETWEEN '2026-11-01' AND '2026-11-30'
GROUP BY s.store_name ORDER BY 매출 DESC LIMIT 5;

-- 안전재고 미달 품목
SELECT i.store_code, t.item_code, t.item_name, i.qty_on_hand, t.safety_stock
FROM inventory i JOIN items t USING (item_code)
WHERE i.qty_on_hand < t.safety_stock;

-- 90일 초과 미수금
SELECT r.invoice_no, p.partner_name, r.amount - r.paid_amount AS 잔액,
       CAST(julianday('2026-11-30') - julianday(r.due_date) AS INTEGER) AS 연체일
FROM receivables r JOIN partners p ON p.partner_code = r.customer_code
WHERE r.amount > r.paid_amount
  AND julianday('2026-11-30') - julianday(r.due_date) > 90;

-- 매장별 11월 목표 대비 달성률
SELECT t.store_code, t.target_amount, SUM(o.total_amount) AS 실적,
       ROUND(100.0 * SUM(o.total_amount) / t.target_amount, 1) AS 달성률
FROM sales_targets t
JOIN sales_orders o ON o.store_code = t.store_code
 AND substr(o.order_date, 1, 7) = t.target_month AND o.status = '완료'
WHERE t.target_month = '2026-11'
GROUP BY t.store_code;
```
