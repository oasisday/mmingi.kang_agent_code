# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

(코드는 고치지 않았다. 근거는 파일:줄.)

## 1. 왜 느린가

요청 주소 `/products/` → `catalog/urls.py:10` → `catalog/views.py:product_list`(24~36) → `templates/catalog/product_list.html` 순서로 따라갔다.

- 뷰는 상품 목록 쿼리 1개만 만들고(`views.py:26`), 반복문 안의 값은 템플릿이 상품마다 따로 조회한다.
- 템플릿 반복문(`product_list.html:19~28`)이 상품 1개마다 쿼리를 5번 보낸다.

| 칸 | 코드 | 상품 1개당 쿼리 |
|---|---|---|
| 종류 | `product.category.name` (`product_list.html:21`) — `select_related` 없음 | 1 |
| 주요 재료 | `ingredient_names` → `self.ingredients.order_by("name")` (`models.py:54`) | 1 |
| 재고 | `stock_total` → `self.stocks.filter(...).aggregate(...)` (`models.py:62`) | 1 |
| 평균 별점 | `rating_summary`를 템플릿에서 2번 부른다(`product_list.html:27`, `class` 판단 + 값 출력). 부를 때마다 `self.reviews...aggregate` 실행(`models.py:68`) | 2 |

- 고정 쿼리: 종류 필터용 `category_nav`(1) + 상품 목록(1), 종류를 고르면 `get_object_or_404(Category)`(1)이 더해진다(`views.py:14~16, 26, 31`).
- 케이크 20개: 3 + 20 × 5 = 103, 식빵·하드빵 120개: 3 + 120 × 5 = 603, 전체 600개: 2 + 600 × 5 = 3,002 → 측정값과 모두 같다.
- 따라서 쿼리 수가 상품 수에 비례(N+1)하는 것이 원인이다.

## 2. 어떻게 고칠까 (두 방법 비교)

| | A. 한 번에 조회 (추천) | B. 템플릿에서 캐시/페이지 나누기 |
|---|---|---|
| 방법 | 뷰에서 `select_related("category")`, `prefetch_related`(재료·재고·리뷰) 또는 `annotate`(재고 합계·리뷰 합계/개수)로 쿼리 수를 상수로 만들고, 속성은 미리 읽어 둔 값을 쓴다 | 화면 결과를 저장하거나 페이지를 나눈다 |
| 화면 값 | 그대로 | 제약 1 · 2 위반(페이지 나눔 금지, 화면 결과 저장 금지, R7 위반) |
| 결론 | 가능. 쿼리가 상품 수와 무관해진다 | 불가 |

A 안 안에서도 두 갈래가 있다.
- A-1: `models.py`의 세 속성이 미리 읽어 둔 값이 있으면 그것을 쓰도록 바꾼다 → 템플릿은 그대로 쓸 수 있고 상세 화면과 같은 코드를 공유한다.
- A-2: 템플릿만 바꿔 뷰가 넘긴 값을 직접 쓴다 → 모델 코드는 건드리지 않지만 상세 화면의 별점 계산과 목록의 계산이 따로 생겨 규칙이 두 곳에 갈라진다.
- 추천: A-1. 규칙(R3, R4, R5)의 계산이 모델 한 곳에 남는다.

## 3. 영향 범위

- `Product.ingredient_names` → 목록 「주요 재료」 칸
- `Product.stock_total` → 목록 「재고」 칸
- `Product.rating_summary` → 목록 「평균 별점」 칸, 상품 상세 화면의 리뷰 옆 별점(`templates/catalog/product_detail.html:21`, 같은 속성 사용)
- `views.py:product_list` → 목록에 나오는 상품(R1)과 정렬(R2)
- 템플릿의 `product.category.name` → 목록 「종류」 칸

## 건드리지 않을 파일
`catalog/shop_views.py`(상세 · 회원가 · 장바구니, 다른 요청), `catalog/templatetags/*`, `reservations/*`, `catalog/seeding.py`, `bakery/diagnostics.py`, `docs/`, `harness/*.py`, `catalog/tests/` 제공 도구.
