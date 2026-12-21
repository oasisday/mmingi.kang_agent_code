"""문제 1 재현 테스트: 상품이 늘어도 목록을 여는 쿼리 수가 늘지 않는다. 고치기 전에는 실패하는 것이 맞다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store


def query_count(client):
    with CaptureQueriesContext(connection) as captured:
        client.get("/products/")
    return len(captured.captured_queries)


class ProductListQueryTests(TestCase):
    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        small = query_count(self.client)
        make_products(20, category, stores)
        large = query_count(self.client)
        self.assertEqual(large - small, 0, f"상품 5개 {small}개, 25개 {large}개")
        self.assertLessEqual(large, 8)
