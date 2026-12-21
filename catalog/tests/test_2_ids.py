"""ID 검사(문제 2 쪽): CATALOG · PRICING · COMMON 기능과 catalog/tests의 테스트."""

from django.test import SimpleTestCase

from catalog.tests import ids

ROOT = ids.APP / "catalog" / "tests"


def my_rows():
    return [row for row in ids.feature_rows() if not row["id"].startswith("F-PICKUP-")]


class FeatureIdTests(SimpleTestCase):
    # ID 형식: 기능 · 테스트 ID가 CLAUDE.md 「이름 규칙」 형식이다
    def test_id_format(self):
        self.assertEqual(ids.problems_in_format(my_rows()), [])

    # ID 중복: 같은 ID를 두 번 쓰지 않는다
    def test_id_unique(self):
        self.assertEqual(ids.problems_in_uniqueness(my_rows()), [])

    # 매핑과 테스트 주석: 매핑의 테스트가 있고 주석의 ID가 같다
    def test_map_matches_test_comments(self):
        self.assertEqual(ids.problems_in_consistency(my_rows(), ROOT), [])
