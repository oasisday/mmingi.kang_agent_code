# 문제 1 수정 리뷰 (review-diff, 별도 서브에이전트)

결론: 필수 수정 없음.

## 필수 수정
없음

## 참고
- `catalog/models.py:58-70` — prefetch가 없는 곳(상품 상세)에서는 합계·평균을 DB 집계 대신 행을 읽어 파이썬으로 계산한다. 값은 같고 상품 1개 단위라 비용은 무시할 만하다.
- `catalog/models.py` — `Count`/`Sum` import를 지웠고 다른 곳에서 쓰지 않는다(정적 검사는 못 했고, 검사 명령 통과로 import 오류 없음을 확인).

## 확인한 근거
- `git status`: 수정된 앱 파일 3개(models.py, views.py, product_list.html)뿐, 테스트·harness·seed 변경 없음
- `check.py 1`: [회귀 테스트] 7개 중 7개 통과 · [재현 테스트] 1개 중 1개 통과
- 제약 1(페이지 나누기 없음)·제약 2(캐시 없음) 준수
