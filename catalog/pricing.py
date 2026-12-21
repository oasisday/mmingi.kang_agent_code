"""회원 등급별 할인 계산. 할인율은 운영 설정 MEMBER_DISCOUNT_RATES 한 곳에서만 읽는다.

목록 · 상세 · 장바구니 · 주문 · 헤더 배너가 모두 이 모듈의 값을 쓴다.
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(정수 퍼센트). 할인이 없는 등급은 0."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 단가(원)를 계산한다. 할인이 없으면 정가 그대로."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
