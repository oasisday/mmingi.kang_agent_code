# 기능–코드–테스트 매핑

고칠 때 「바뀐 파일 → 영향받는 기능 → 먼저 돌릴 테스트」를 찾는 표다. 한 행 = 기능 하나. 수정이 생길 때마다 갱신한다(CLAUDE.md 「공통 규칙」 매핑 유지).

- 기능 ID · 테스트 ID 규칙은 CLAUDE.md 「이름 규칙」을 따른다. 테스트 칸은 `T-… → 테스트 이름`을 `;`로 잇는다.
- 코드 칸은 `파일:함수`. 모든 화면이 실행하는 파일은 아래 「공용 코드」에 둔다.
- 바뀐 파일이 이 표에 없거나 「공용 코드」에 있으면 테스트를 전부 돌린다. 끝에는 늘 `check.py all`.
- 두 담당 서브에이전트가 함께 쓰는 파일이라, 담당은 직접 쓰지 않고 메인 대화가 한 번에 적는다.

## 기능

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed | 문제 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (종류 칸 포함) | `catalog/views.py:product_list`; `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_sorted_by_category_order_then_name | 문제 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names`; `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_ingredients_limit_and_sort | 문제 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total`; `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_stock_open_stores_only_and_soldout | 문제 1 · R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (상품 상세 포함) | `catalog/models.py:Product.rating_summary`; `templates/catalog/product_list.html`; `templates/catalog/product_detail.html` | T-CATALOG-005-FUNC-001 → test_r5_rating_excludes_hidden_and_detail_matches | 문제 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html`; `catalog/urls.py` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 문제 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | 문제 1 · R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list`; `catalog/models.py`; `templates/catalog/product_list.html` | T-CATALOG-008-REG-001 → test_g1_query_count_does_not_grow_with_products | 문제 1 · G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/pricing.py:member_price`; `catalog/templatetags/member.py:member_price`; `catalog/shop_views.py:product_detail`; `catalog/shop_views.py:cart_view`; `catalog/shop_views.py:order_create` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price | 문제 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (목록 · 상세 · 장바구니 · 주문) | `catalog/pricing.py:member_price`; `catalog/templatetags/member.py:member_price`; `catalog/shop_views.py:product_detail`; `catalog/shop_views.py:cart_view`; `catalog/shop_views.py:order_create`; `templates/catalog/product_list.html`; `templates/catalog/product_detail.html` | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 문제 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (장바구니 · 주문 완료) | `catalog/shop_views.py:cart_view`; `catalog/shop_views.py:order_create`; `templates/catalog/cart.html`; `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_and_total_amounts | 문제 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html` (공용); `catalog/pricing.py`; `catalog/templatetags/member.py` | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | 문제 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 (장바구니 합계 = 주문 금액) | `catalog/shop_views.py:cart_view`; `catalog/shop_views.py:order_create`; `catalog/shop_views.py:product_detail` | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | 문제 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/pricing.py`; `catalog/templatetags/member.py`; `catalog/shop_views.py`; `templates/partials/header_extra.html` (공용); `bakery/settings.py` (공용) | T-PRICING-006-REG-001 → test_g1_discount_rate_setting_reaches_all_five_screens | 문제 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/pricing.py`; `catalog/templatetags/member.py`; `catalog/shop_views.py`; `templates/partials/header_extra.html` (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_from_one_setting_and_no_hardcoding | 문제 2 · G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`; `templates/reservations/done.html`; `reservations/models.py:Reservation` · `Notification` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_is_saved_with_notification | 문제 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_business_hours | 문제 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_pickup_at_least_two_hours_ahead | 문제 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 문제 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 문제 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`; `reservations/models.py:DailyCapacity` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit | 문제 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | 문제 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`; `reservations/models.py:PickupSetting.closed_weekday` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_days_accepted | 문제 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`; `reservations/models.py:DailyCapacity` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day | 문제 3 · C2 |

- 「예약 현황」 표(`reservations/status.py:daily_status`, `templates/reservations/_status.html`)는 지킬 기능 표에 없어 번호를 아직 붙이지 않았다. 3단계에서 체크리스트에 더할지 정할 때 F-PICKUP-010으로 올린다.
- 테스트 칸이 빈 행은 3단계(기능 중심 테스트)에서 채운다. ID 검사 테스트는 빈 행을 건너뛴다.
- 문제 2 수정으로 `catalog/pricing.py`가 생겼다. 이 파일과 `catalog/templatetags/member.py`는 머리글 배너를 통해 모든 화면이 실행하므로 아래 「공용 코드」에 올렸다.

## 공용 코드 (바뀌면 테스트를 전부 돌린다)

| 코드 | 왜 공용인가 |
|---|---|
| `templates/base.html` | 모든 화면의 뼈대 |
| `templates/partials/header_extra.html` | 모든 화면 머리글의 회원 등급 선택과 할인 배너 |
| `templates/partials/nav_extra.html` | 모든 화면의 메뉴 |
| `catalog/context_processors.py` | 모든 화면에 회원 등급 · 장바구니 수를 넘긴다 |
| `catalog/templatetags/member.py` · `catalog/pricing.py` | 문제 2 수정 뒤 머리글 배너(`header_extra.html`)가 `member_rate` 필터로 할인율을 가져온다. 모든 화면이 실행한다 |
| `bakery/settings.py` · `bakery/urls.py` | 앱 전체 설정 · 주소 |
