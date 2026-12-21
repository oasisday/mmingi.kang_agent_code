"""문제 2 재현 테스트: 골드 회원 금액이 화면마다 다르다 — 고치기 전에는 실패하는 것이 맞다.

기대값은 docs/rules-2.md로 계산한 값이다(지금 화면 값을 베끼지 않았다).
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTests(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard-bread", 1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개
        # When: 상세 → 장바구니 → 주문 흐름을 따라 한다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 규칙(4,350 × 90 ÷ 100 = 3,915 → 3,910원, 2개 7,820원)대로 같은 금액이 보인다
        self.assertEqual(seen["detail"], "3,910원")
        self.assertEqual(seen["cart_unit"], seen["detail"])
        self.assertEqual(seen["cart_total"], "7,820원")
        self.assertEqual(seen["cart_total"], seen["order_total"])

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_discount_rate_setting_reaches_all_five_screens(self):
        # Given: 테스트 안에서만 할인율을 15%로 덮어쓴다(4,350 × 85 ÷ 100 = 3,697.5 → 3,690원)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 등급으로 호두 깜빠뉴 2개의 흐름을 따라 한다
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 새 할인율을 따른다
        for screen, (following, shown) in report.items():
            with self.subTest(screen=screen):
                self.assertTrue(following, f"{screen}: {shown}")
        self.assertEqual(sum(ok for ok, _ in report.values()), 5, describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting_and_no_hardcoding(self):
        # Given: 앱 코드(catalog의 .py · templates의 .html)
        # When: 설정 참조와 하드코딩 위치를 찾는다
        found = source_report()
        # Then: 설정 참조는 1곳, 하드코딩은 0곳이다
        self.assertEqual(len(found["setting_reads"]), 1, found["setting_reads"])
        self.assertEqual(found["literals"], [])
