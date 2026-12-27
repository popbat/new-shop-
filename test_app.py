import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module

class TestShop(unittest.TestCase):

    def setUp(self):
        app_module.DB_PATH = "test_shop.db"
        app_module.init_db()
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def tearDown(self):
        if os.path.exists("test_shop.db"):
            os.remove("test_shop.db")

    def test_index(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)

    def test_search(self):
        r = self.client.get("/?q=apple")
        self.assertEqual(r.status_code, 200)

    def test_product_page(self):
        r = self.client.get("/product/1")
        self.assertEqual(r.status_code, 200)

    def test_cart_add(self):
        r = self.client.get("/cart/add/1", follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        r = self.client.get("/cart")
        self.assertEqual(r.status_code, 200)

    def test_edit_product(self):
        r = self.client.post("/product/1/edit", data={
            "name": "Test Product",
            "price": "12345",
            "category": "Ноутбук",
            "description": "test",
            "image": "images/laptop.svg",
        }, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        r = self.client.get("/product/1")
        self.assertIn(b"Test Product", r.data)

if __name__ == "__main__":
    unittest.main()