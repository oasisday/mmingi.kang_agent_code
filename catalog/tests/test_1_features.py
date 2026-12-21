"""문제 1 회귀 테스트: 상품 목록에 보이는 값은 고친 뒤에도 업무 규칙(R1~R7) 그대로여야 한다.

기대값은 docs/rules-1.md로 계산한 값이다(지금 화면 값을 베끼지 않았다).
"""

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


class ProductListFeatureTests(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 5)
        self.assertNotIn("중지 상품", names(rows))

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_sorted_by_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)  # 먼저 등록하지만 표시 순서는 뒤
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        rows = list_rows(self.client)
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤", "우유 식빵"])
        self.assertEqual([row["category"] for row in rows], ["케이크", "케이크", "식빵"])

    # 주요 재료는 가나다순으로 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_limit_and_sort(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료3", cake, ingredients=["호두", "달걀", "버터"])
        make_product("재료4", cake, ingredients=["호두", "달걀", "버터", "설탕"])
        make_product("재료5", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료3"]["ingredients"], "달걀, 버터, 호두")
        self.assertEqual(rows["재료4"]["ingredients"], "달걀, 버터, 설탕 외 1개")
        self.assertEqual(rows["재료5"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_open_stores_only_and_soldout(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        make_product("합산", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[5, 4])
        make_product("휴업만", cake, stocks=[(suwon, 5)])
        make_product("영업0", cake, stocks=[(main, 0)])
        make_product("영업1", cake, stocks=[(main, 1)])
        make_product("재고행없음", cake)
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["합산"]["stock"], "7개")
        self.assertEqual(rows["휴업만"]["stock"], "품절")
        self.assertEqual(rows["영업0"]["stock"], "품절")
        self.assertEqual(rows["영업1"]["stock"], "1개")
        self.assertEqual(rows["재고행없음"]["stock"], "품절")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (상품 상세의 별점 포함)
    def test_r5_rating_excludes_hidden_and_detail_matches(self):
        cake = make_category("케이크", "cake", 1)
        a = make_product("네개", cake, reviews=[4, 4, 5, 4, (1, True)])
        b = make_product("없음", cake)
        c = make_product("하나", cake, reviews=[5])
        d = make_product("숨김만", cake, reviews=[(2, True)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["네개"]["rating"], "4.3 (4)")
        self.assertEqual(rows["없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["하나"]["rating"], "5.0 (1)")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        for product, text in [(a, "4.3 (4)"), (b, "리뷰 없음"), (c, "5.0 (1)"), (d, "리뷰 없음")]:
            with self.subTest(product=product.name):
                self.assertContains(self.client.get(f"/products/{product.slug}/"), text)

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("링크 상품", cake, slug="cake-001")
        row = list_rows(self.client)[0]
        self.assertEqual(row["href"], f"/products/{product.slug}/")
        self.assertEqual(self.client.get(row["href"]).status_code, 200)

    # 재고나 리뷰를 바꾸면 새로 고침에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("바뀌는 상품", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        row = list_rows(self.client)[0]
        self.assertEqual((row["stock"], row["rating"]), ("7개", "4.0 (1)"))
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        row = list_rows(self.client)[0]
        self.assertEqual((row["stock"], row["rating"]), ("12개", "4.5 (2)"))
