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
