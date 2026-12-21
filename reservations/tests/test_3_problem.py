"""문제 3 재현 테스트: 휴무 요일 판단과 하루 한도 합산. 고치기 전에는 실패하는 것이 맞다.

기대값은 docs/rules-3.md(RP1 · RP6)로 계산한 값이다. 지금 화면에 나오는 결과를 베끼지 않았다.
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 호두 깜빠뉴(하루 한도 12개) · 지금 = 2026-12-01(화) 14:00.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

SLUG = "walnut-campagne"
NOW = "2026-12-01 14:00"


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def reserve(self, quantity, pickup_date, pickup_time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        # Given: 본점은 월요일 휴무. 월요일(12-07) · 일요일(12-06) 11:00, 2개
        # When: 월요일에 예약한다
        monday = self.reserve(2, "2026-12-07", "11:00")
        # Then: 휴무 안내로 거절하고 아무것도 저장하지 않는다
        self.assertEqual(monday["message"], "선택한 날(월요일)은 본점 휴무일입니다.")
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
        # When: 일요일에 예약한다
        sunday = self.reserve(2, "2026-12-06", "11:00")
        # Then: 일요일은 휴무가 아니라서 예약 완료
        self.assertTrue(sunday["ok"], sunday["message"])
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        # Given: 한도 12개, 같은 날(수요일) 11:00에 10개가 이미 있다
        self.assertTrue(self.reserve(10, "2026-12-02", "11:00")["ok"])
        # When: 12:00에 3개를 예약한다
        over = self.reserve(3, "2026-12-02", "12:00")
        # Then: 그날 합계로 세어 「남은 수량 2개」 안내로 거절하고 저장은 그대로다
        self.assertEqual(over["message"], "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        # When: 12:00에 2개를 예약한다
        exact = self.reserve(2, "2026-12-02", "12:00")
        # Then: 10 + 2 = 12로 한도를 딱 채워 예약 완료
        self.assertTrue(exact["ok"], exact["message"])
        self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 2})
