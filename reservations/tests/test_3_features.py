"""문제 3 회귀 테스트: 픽업 예약 접수 규칙(RP2~RP6 · 우선순위 · 저장)은 고친 뒤에도 업무 규칙 그대로여야 한다.

기대값은 docs/rules-3.md로 계산한 값이다(지금 화면 값을 베끼지 않았다).
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 호두 깜빠뉴(하루 한도 12개) · 지금 = 2026-12-01(화) 14:00.
픽업 날짜는 화~토요일로 잡는다(월 · 일요일은 재현 테스트가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

SLUG = "walnut-campagne"
NOW = "2026-12-01 14:00"
NONE_SAVED = {"reservations": 0, "notifications": 0}

MSG_RP2 = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_RP3 = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_RP4 = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_RP5 = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_RP6 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def reserve(self, quantity, pickup_date, pickup_time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_is_saved_with_notification(self):
        # Given: 규칙을 모두 지킨 입력(수요일 11:00, 2개) — 정답 데이터셋 한 줄
        # When: 예약한다
        result = self.reserve(2, "2026-12-02", "11:00")
        # Then: 「예약 완료」가 보이고 예약 1건 · 알림 1건이 저장된다
        self.assertTrue(result["ok"], result["message"])
        self.assertTrue(result["message"].startswith("예약 완료: 확인 번호 P"))
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_business_hours(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (시각, 받는가)
        rows = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]
        for pickup_time, accepted in rows:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()
                # When: 수요일 그 시각에 1개를 예약한다
                result = self.reserve(1, "2026-12-02", pickup_time)
                # Then: 받는 시각은 예약 완료, 한 칸 넘은 시각은 안내 · 저장 없음
                if accepted:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_RP2)
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_at_least_two_hours_ahead(self):
        # Given: 지금 14:00(화), 오늘 날짜로 픽업 시각을 고른다
        rows = [("16:00", True), ("15:59", False)]
        for pickup_time, accepted in rows:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()
                # When: 오늘(12-01) 그 시각에 1개를 예약한다
                result = self.reserve(1, "2026-12-01", pickup_time)
                # Then: 정확히 2시간 뒤는 예약 완료, 1분 모자라면 안내 · 저장 없음
                if accepted:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_RP3)
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 7일째(12-08 화)와 8일째(12-09 수)
        rows = [("2026-12-08", True), ("2026-12-09", False)]
        for pickup_date, accepted in rows:
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()
                # When: 그 날 11:00에 2개를 예약한다
                result = self.reserve(2, pickup_date, "11:00")
                # Then: 7일째는 예약 완료, 8일째는 안내 · 저장 없음
                if accepted:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_RP4)
                    self.assertEqual(saved_counts(), before)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # Given: 수량 경계 — 받는 값 1 · 10(날짜를 달리해 하루 한도를 겹치지 않게), 넘는 값 0 · 11
        rows = [(1, "2026-12-02", True), (10, "2026-12-03", True), (0, "2026-12-02", False), (11, "2026-12-02", False)]
        for quantity, pickup_date, accepted in rows:
            with self.subTest(quantity=quantity):
                before = saved_counts()
                # When: 그 수량으로 11:00에 예약한다
                result = self.reserve(quantity, pickup_date, "11:00")
                # Then: 1 · 10개는 예약 완료, 0 · 11개는 안내 · 저장 없음
                if accepted:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_RP5)
                    self.assertEqual(saved_counts(), before)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit(self):
        # Given: 같은 시각(수요일 11:00)에 이미 10개가 예약돼 있다(한도 12개)
        self.assertTrue(self.reserve(10, "2026-12-02", "11:00")["ok"])
        # (이 시각에 이미 예약이 있는 상태에서 같은 시각에 더 예약한다 — 한도 12개)
        rows = [(3, False), (2, True)]
        for quantity, accepted in rows:
            with self.subTest(quantity=quantity):
                before = saved_counts()
                # When: 같은 시각(11:00)에 그 수량을 예약한다
                result = self.reserve(quantity, "2026-12-02", "11:00")
                # Then: 2개는 예약 완료(10+2=12), 3개는 「남은 수량 2개」 안내 · 저장 없음
                if accepted:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_RP6)
                    self.assertEqual(saved_counts(), before)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # Given: 수량 11개 + 8일째(12-09) + 07:59 — 수량(RP5) · 날짜(RP4) · 영업시간(RP2)을 한꺼번에 어긴다
        # When: 예약한다
        result = self.reserve(11, "2026-12-09", "07:59")
        # Then: 수량 안내 하나만 보이고 아무것도 저장하지 않는다
        self.assertEqual(result["message"], MSG_RP5)
        self.assertEqual(saved_counts(), NONE_SAVED)
