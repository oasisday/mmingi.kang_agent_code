# 코드 리뷰 2 — 골드 회원가 수정 (review-diff)

비교 기준 `baseline-2`. 리뷰어(서브에이전트)가 `git diff`와 검사 명령으로 확인한 결과를 메인이 옮겨 적었다.

**결론: 필수 수정 없음.** 승인한 수정 파일 4개만 바뀌었고, 계산이 `catalog/pricing.py` 한 곳으로 모였으며, `check.py 2`가 모두 통과했다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일이 승인 목록 안인가 | 통과 | `catalog/pricing.py`(새) · `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html`. 테스트와 `harness/`는 그대로 |
| 기능 | 회귀 테스트 | 통과 | `[회귀 테스트] 4개 중 4개 통과` |
| 요청 | 재현 테스트 | 통과 | `[재현 테스트] 3개 중 3개 통과` |
| 기능 | 그 밖의 테스트 | 통과 | `test_2_ids.py — 3개 중 3개 통과` |
| 제약 2 | 뷰 · 템플릿에 할인율 숫자 · 문구 · 버림 규칙이 없는가 | 통과 | 설정은 `pricing.py:11`에서만 읽고, 버림은 `pricing.py:20`에만 있다. 배너는 `header_extra.html:12`가 `member_rate` 필터로 숫자를 가져온다 |
| 일반 등급 | 할인율 0이면 정가 그대로인가 | 통과 | `pricing.py:17-18` |
| 제약 4 | 표시 형식 | 통과 | `product_list.html` · `product_detail.html`은 그대로 `won` 필터를 쓴다 |
| 코드 정리 | 안 쓰는 import · 죽은 코드 | 통과 | `shop_views.py`의 `Decimal` · `ROUND_HALF_UP` · `settings`를 뺐다 |
| 영향 화면 | 홈 · 예약 화면의 헤더 배너 | 통과 | `header_extra.html` 1행에서 스스로 `{% load member %}`를 한다. 홈 · 예약 화면을 브라우저로 직접 열어 보지는 않았다(추측: `check.py`와 정적 읽기로 확인) |

## 지적

| 구분 | 위치 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `templates/partials/header_extra.html:12` | 배너를 보일지 가르는 `member_tier == "gold"`와 문구 「골드 회원」이 템플릿에 남아 있다(할인율 숫자는 아니라 제약 2 위반은 아니다). 등급이 늘면 템플릿도 고쳐야 한다 | 지금은 등급이 둘뿐이라 그대로 둔다. 등급이 늘 때 할인율이 0이 아닌 경우에 보이게 바꾼다 |
| 참고 | `catalog/pricing.py:11` | 설정에 없는 등급이면 `KeyError`가 난다. 전에 장바구니는 `tier == "gold"` 분기라 모르는 등급도 정가로 처리했다. 지금은 `set_tier`가 `TIERS`의 값만 세션에 저장해 닿지 않는다 | 세션 값이 외부에서 바뀔 수 있게 되면 `.get(tier, 0)`을 검토한다 |

---

# 두 번째 리뷰 (code-review: 규칙 축 + 명세 축)

범위 `baseline-2...fixed-2`(커밋 `527ad0d` 하나, 6개 파일 +62/−22). 리뷰어(서브에이전트)가 두 축을 차례로 리뷰했고 메인이 옮겨 적었다. 코딩 표준 문서(`CODING_STANDARDS.md` · `CONTRIBUTING.md`) · 용어집 · ADR · 이슈 트래커는 없어서, 규칙은 `CLAUDE.md`로 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`로 봤다.

**결론: 필수 수정 없음.** 규칙 축은 필수 0건에 참고(판단) 3건, 명세 축은 필수 0건이다. 검사: `[회귀 테스트] 4개 중 4개 통과` · `[재현 테스트] 3개 중 3개 통과` · `[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과`.

## 규칙 축 (Standards)

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 규칙 | 수정 파일이 확정 목록 안인가 | 통과 | 앱 코드 변경은 `catalog/pricing.py`(새) · `member.py` · `shop_views.py` · `header_extra.html` 4개뿐 |
| 규칙 | 테스트 · harness · seed · diagnostics 미변경 | 통과 | diff에 없음 |
| 규칙 | 건드리지 않을 파일이 그대로인가 | 통과 | `settings.py` · `context_processors.py` · `reservations/` 등이 diff에 없음 |
| 규칙 | 원인에 직접 관련된 일반 코드인가 | 통과 | `pricing.py`가 어떤 정가 · 등급에도 같은 식을 쓴다 |
| 규칙 | 매핑 유지 | 통과 | `pricing.py` · `member.py`를 「공용 코드」로 올렸다 |
| 냄새(판단) | Duplicated Code | 해소 | 상세 · 목록 · 장바구니 · 주문의 중복 계산식이 `pricing.py` 한 곳으로 모였다 |
| 냄새(판단) | Mysterious Name | 약한 의심 | `member_price`가 함수 · 템플릿 필터 · 뷰 컨텍스트 키 세 곳에 쓰인다 |
| 냄새(판단) | Middle Man 외 | 해당 없음 | `member.py` 필터는 템플릿이 모듈 함수를 직접 못 부르므로 필요한 어댑터다 |

## 명세 축 (Spec)

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 요청 | 골드 금액이 모든 화면에서 같다 | 통과 | 상세 · 장바구니 · 주문 · 목록이 모두 `pricing.member_price`를 부른다 |
| 요청 | 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 통과 | G1 통과, 설정은 `pricing.py:11`에서만 읽는다 |
| P1 | 일반 등급은 정가 그대로 | 통과 | `pricing.py:17-18`의 `if not rate` 분기. 없으면 2,995원이 2,990원으로 깎인다 |
| P2 · P3 | 10원 미만 버림 · 줄 금액과 합계 | 통과 | 장바구니의 반올림(3,920원 오류)이 사라졌다 |
| P4 | 배너 할인율 = 실제 적용 할인율 | 통과 | `header_extra.html`이 `member_rate`로 같은 설정값을 읽는다. 예약 화면은 브라우저로 열어 보지 않았다(추측) |
| 제약 1~4 | 설정 한 곳 · 숫자 · 문구 없음 · 설정값 그대로 · 표시 형식 그대로 | 통과 | grep으로 `MEMBER_DISCOUNT_RATES` 참조가 `pricing.py` 한 곳임을 확인, `settings.py` diff 없음 |

## 지적

| 구분 | 위치 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고(판단) | `catalog/pricing.py:11` · `catalog/templatetags/member.py` | 첫 리뷰의 `KeyError` 지적과 같은 뿌리이지만 영향 범위가 더 넓다. `member_rate`는 배너로 모든 화면 머리글에서 실행되므로, 세션에 미등록 등급이 들어오면 모든 화면이 500이 된다(이전에는 배너가 설정을 읽지 않아 안전했다). 지금은 `set_tier`가 허용된 등급만 저장해서 닿지 않는다 | 세션 값이 외부에서 바뀔 수 있게 되면 `.get(tier, 0)` 같은 방어를 둔다 |
| 참고(판단) | `templates/partials/header_extra.html:12` | gold 할인율이 0이 되면 「골드 회원 0% 할인」이 나온다. 운영 요청은 15%뿐이라 지금은 문제없다 | 필요해지면 `{% if member_tier\|member_rate %}`로 조건을 바꾼다 |
| 참고(판단) | `catalog/shop_views.py:17` · `pricing.py:14` · `member.py:15` | 같은 이름 `member_price`가 세 곳에 있다. 뷰의 컨텍스트 키는 `product_detail.html`이 쓰므로 바꾸면 건드리지 않을 템플릿까지 고쳐야 한다 | 이번에는 그대로 둔다. 이름 정리는 별도 작업에서 한다 |
