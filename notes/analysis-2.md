# 원인 분석 2 — 골드 회원 금액이 화면마다 다르다

담당 서브에이전트(문제 2)의 분석 보고를 메인이 옮겨 적었다. 코드 근거 중 아래는 메인이 직접 다시 열어 확인했다: `catalog/shop_views.py:14-19, 66-70, 89-92`, `catalog/templatetags/member.py:10-18`, `templates/partials/header_extra.html:11`, 장바구니 · 주문 식의 계산(4,350원 → 3,920 / 3,910).

## 요청에서 코드까지 (흐름)

| 화면 | 주소 → 뷰 | 금액을 만드는 곳 | 설정을 읽나 |
|---|---|---|---|
| 목록 | `/products/` → `views.product_list` | 템플릿 `product_list.html:22`의 필터 `member_price` → `templatetags/member.py:16-18` | 읽음 |
| 상세 | `/products/<slug>/` → `shop_views.product_detail` | `shop_views.py:17-19` (같은 식을 한 번 더 씀) | 읽음 |
| 장바구니 | `/cart/` → `shop_views.cart_view` | `shop_views.py:68-70` `product.price * 0.9`, `ROUND_HALF_UP` | **안 읽음** |
| 주문 | `/order/` → `shop_views.order_create` | `shop_views.py:91-92` `int(product.price * 0.9) // 10 * 10` | **안 읽음** |
| 헤더 배너 | 모든 화면 `base.html:57` → `header_extra.html` | 11행에 「골드 회원 10% 할인」 글자 그대로 | **안 읽음** |

## 원인

화면마다 금액 계산을 따로 구현했고, 셋은 설정(`MEMBER_DISCOUNT_RATES`)을 읽지 않고 10%를 직접 적었다.

1. 장바구니 단가가 다르다: 4,350 × 0.9 = 3,915.0. 반올림(`ROUND_HALF_UP`)이라 3,920원이다. 규칙 P2는 10원 미만 버림 → 3,910원. 일의 자리가 5 이상인 정가에서만 어긋난다(5,000원 · 2,990원에서는 같다).
2. 주문 단가는 버림이라 값은 맞지만 설정을 읽지 않는다. 배너도 같다. 그래서 15%로 바꾸면 장바구니 · 주문 · 배너가 안 따라온다(2/5).
3. 상세와 목록은 같은 식이 둘로 복제돼 있다. 값은 맞지만 설정을 읽는 곳이 둘이고 뷰에 「10원 미만 버림」이 적혀 있어 제약 1 · 2에 어긋난다.

## 계산 검증 (정가 4,350원 · 골드 10%)

| 화면 | 코드로 계산 | 화면값 |
|---|---|---|
| 목록 · 상세 | 4350 × 90 // 100 = 3915 → 3915 − 5 = 3,910 | 3,910원 |
| 장바구니 | `Decimal(3915.0).quantize(1E1, HALF_UP)` = 3,920, × 2 = 7,840 | 3,920원 / 7,840원 |
| 주문 | `int(3915.0) // 10 * 10` = 3,910, × 2 = 7,820 | 7,820원 |
| 규칙(P2 · P3) | 3,910원, 2개 7,820원 | — |

## 15%로 바꾸려면 몇 곳? — 4곳

- 설정 1곳: `bakery/settings.py:69` (이번에는 제약 3 때문에 바꾸지 않는다).
- 따라오지 않는 곳 3곳: `shop_views.py:68-70` 장바구니 · `shop_views.py:91-92` 주문 · `header_extra.html:11` 배너.

## 수정 방법 두 가지

| | 방법 A: 새 `catalog/pricing.py` | 방법 B (추천): `templatetags/member.py`를 계산의 한 곳으로 |
|---|---|---|
| 내용 | 계산 함수를 새 파일에 두고 다섯 곳이 부른다 | 이미 설정을 읽는 필터 `member_price`를 그대로 두고 할인율 필터를 하나 더한다. 뷰가 그 함수를 불러 쓰고, 배너가 할인율 필터로 숫자를 채운다 |
| 수정 파일 | 4개 (새 파일 포함) | 3개 (`member.py` · `shop_views.py` · `header_extra.html`) |
| 제약 1~4 | 지킨다 | 지킨다 |
| 단점 | 파일이 늘고 새 모듈이 생긴다 | 뷰가 templatetags 모듈을 가져다 쓰는 것은 관례가 아니다 |

서브에이전트의 추천은 B(수정 파일이 적다)였다. **참여자가 방법 A로 확정했다**(계산이 한 모듈에 모이고 뷰가 templatetags를 가져다 쓰는 관례 문제가 없다). 수정 파일은 `catalog/pricing.py`(새 파일) · `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html` 4개다. `member.py`는 `pricing.py`를 부르는 필터(목록 · 배너)만 남긴다.

## 문제 3과 충돌할 수 있는 점

- 실행 경로: `shop_views.py` · `member.py`는 예약 화면이 import하지 않는다(`reservations/` 앱 코드에 참조 없음). 다만 `header_extra.html`은 예약 화면에도 들어가므로, 골드 등급 세션으로 예약 화면을 열면 새 필터를 거친다.
- 공유 자원: `bakery/settings.py`(문제 2는 안 바꾼다), `templates/partials/header_extra.html`(문제 2가 고친다 — 문제 3은 안 고친다), `db.sqlite3`(테이블이 다르다), `notes/FEATURE_MAP.md`(메인이 적는다).
- 수정 뒤 `member.py`도 모든 화면이 실행하게 되므로 매핑에서 「공용」으로 올리는 것을 추천한다.

## 추측 (직접 확인하지 못함)

- 주문의 `int(price * 0.9)`는 float 오차로 일부 정가에서 10원이 틀릴 수 있다. 4,350 · 5,000 · 2,990원에서는 맞는 것만 확인했다.
- 설정에 소수 할인율(7.5 등)이 오면 배너가 「7.5%」로 찍힌다.
