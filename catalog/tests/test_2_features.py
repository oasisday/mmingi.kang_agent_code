"""문제 2 회귀 테스트: 회원가는 고친 뒤에도 업무 규칙(P1~P4) 그대로여야 한다.

기대값은 docs/rules-2.md로 계산한 값이다(지금 화면 값을 베끼지 않았다).
골드 4,350원 상품의 장바구니 단가는 지금 틀리게 나오는 알려진 버그라서(재현 테스트 C1이 맡는다) 여기서는 확인하지 않는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class MemberPriceFeatureTests(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard-bread", 1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")
        make_product("소금 버터 롤", bread, price=5000, slug="butter-roll")
        make_product("우유 식빵", bread, price=2995, slug="milk-loaf")
        make_product("단팥빵", bread, price=2990, slug="red-bean-bun")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = 한 행 (등급, 상품, 수량, 화면별 정답)
            ("basic", "walnut-campagne", 2,
             {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원", "banner": ""}),
            ("gold", "walnut-campagne", 2,  # 장바구니 단가는 지금 틀려서 뺀다(재현 테스트 C1)
             {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", "milk-loaf", 3,
             {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
              "cart_total": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for tier, slug, quantity, expected in rows:
            with self.subTest(tier=tier, slug=slug, quantity=quantity):
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)  # When: 제공 도구로 화면을 연다
                for screen, text in expected.items():
                    with self.subTest(screen=screen):
                        self.assertEqual(seen[screen], text)  # Then: 화면에 보이는 금액 · 문구

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        rows = [  # Given: 정답 데이터셋 + 규칙 예시(2,990원). 장바구니 단가는 지금 맞는 5,000 · 2,990원만 본다
            ("walnut-campagne", ("list", "detail", "order_unit"), "3,910원"),  # 4,350 → 3,915 → 3,910
            ("butter-roll", ("list", "detail", "cart_unit", "order_unit"), "4,500원"),  # 5,000 → 4,500
            ("red-bean-bun", ("list", "detail", "cart_unit", "order_unit"), "2,690원"),  # 2,990 → 2,691 → 2,690
        ]
        for slug, screens, expected in rows:
            with self.subTest(slug=slug):
                seen = screen_prices(self.client, slug, quantity=1, tier="gold")  # When
                for screen in screens:
                    with self.subTest(screen=screen):
                        self.assertEqual(seen[screen], expected)  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_and_total_amounts(self):
        rows = [  # Given: (등급, [(상품, 수량)], 장바구니 줄 금액, 장바구니 합계, 주문 완료 줄 금액, 주문 금액)
            ("gold", [("walnut-campagne", 2)], None, None,
             {"walnut-campagne": "7,820원"}, "7,820원"),  # 3,910 × 2
            ("gold", [("walnut-campagne", 2), ("butter-roll", 1)], None, None,
             {"walnut-campagne": "7,820원", "butter-roll": "4,500원"}, "12,320원"),  # 7,820 + 4,500
            ("gold", [("butter-roll", 2)], {"butter-roll": "9,000원"}, "9,000원",
             {"butter-roll": "9,000원"}, "9,000원"),  # 4,500 × 2
            ("basic", [("milk-loaf", 3), ("butter-roll", 1)], {"milk-loaf": "8,985원", "butter-roll": "5,000원"}, "13,985원",
             {"milk-loaf": "8,985원", "butter-roll": "5,000원"}, "13,985원"),  # 2,995 × 3 + 5,000
        ]
        for tier, items, cart_lines, cart_total, order_lines, order_total in rows:
            with self.subTest(tier=tier, items=items):
                set_tier(self.client, tier)  # When: 등급 선택 → 담기 → 장바구니 → 주문
                self.client.post("/cart/clear/")
                for slug, quantity in items:
                    self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
                cart = self.client.get("/cart/").content.decode("utf-8")
                order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then: 화면에 보이는 줄 금액과 합계
                if cart_lines is not None:
                    seen_cart = {row["slug"]: row["line_total"] for row in _rows(cart, "data-line")}
                    self.assertEqual(seen_cart, cart_lines)
                    self.assertEqual(_text(cart, "cart-total"), cart_total)
                seen_order = {row["slug"]: row["line_total"] for row in _rows(order_page, "data-line")}
                self.assertEqual(seen_order, order_lines)
                self.assertEqual(_text(order_page, "order-total"), order_total)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        # Given: 할인율 10%인 골드 등급
        set_tier(self.client, "gold")
        # When: 머리글이 있는 화면을 연다
        for url in ["/", "/products/", "/products/walnut-campagne/", "/cart/"]:
            with self.subTest(url=url):
                html = self.client.get(url).content.decode("utf-8")
                # Then: 배너에 「골드 회원 10% 할인」이 보인다
                self.assertEqual(_text(html, "member-banner"), "골드 회원 10% 할인")
        # When/Then: 일반 등급이면 배너가 없다
        set_tier(self.client, "basic")
        html = self.client.get("/products/walnut-campagne/").content.decode("utf-8")
        self.assertEqual(_text(html, "member-banner"), "")
