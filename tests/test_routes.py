
######################################################################
# Copyright 2016, 2023 John J. Rofrano. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
######################################################################

"""
Product API Service Test Suite
"""

import os
import logging
from decimal import Decimal
from unittest import TestCase

from service import app
from service.common import status
from service.models import db, init_db, Product, Category
from tests.factories import ProductFactory

DATABASE_URI = os.getenv(
    "DATABASE_URI", "postgresql://postgres:postgres@localhost:5432/postgres"
)
BASE_URL = "/products"


######################################################################
#  T E S T   C A S E S
######################################################################

# pylint: disable=too-many-public-methods
class TestProductRoutes(TestCase):
    """Product Service tests"""

    @classmethod
    def setUpClass(cls):
        """Run once before all tests"""
        app.config["TESTING"] = True
        app.config["DEBUG"] = False
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
        app.logger.setLevel(logging.CRITICAL)
        init_db(app)

    @classmethod
    def tearDownClass(cls):
        """Run once after all tests"""
        db.session.close()

    def setUp(self):
        """Runs before each test"""
        self.client = app.test_client()
        db.session.query(Product).delete()
        db.session.commit()

    def tearDown(self):
        db.session.remove()

    ############################################################
    # Utility functions
    ############################################################

    def _create_product(self, **kwargs):
        """Factory method to create a product through the API"""
        test_product = ProductFactory(**kwargs)
        response = self.client.post(BASE_URL, json=test_product.serialize())

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            "Could not create test product",
        )

        new_product = response.get_json()
        test_product.id = new_product["id"]
        return test_product

    def _create_products(self, count: int = 1) -> list:
        """Factory method to create products in bulk"""
        products = []
        for _ in range(count):
            products.append(self._create_product())
        return products

    def get_product_count(self):
        """Save the current number of products"""
        response = self.client.get(BASE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()
        return len(data)

    ############################################################
    # BASIC TEST CASES
    ############################################################

    def test_index(self):
        """It should return the index page"""
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(b"Product Catalog Administration", response.data)

    def test_health(self):
        """It should be healthy"""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()
        self.assertEqual(data["message"], "OK")

    ############################################################
    # TEST CREATE
    ############################################################

    def test_create_product(self):
        """It should Create a new Product"""
        test_product = ProductFactory()
        response = self.client.post(BASE_URL, json=test_product.serialize())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        location = response.headers.get("Location")
        self.assertIsNotNone(location)

        new_product = response.get_json()
        self.assertEqual(new_product["name"], test_product.name)
        self.assertEqual(new_product["description"], test_product.description)
        self.assertEqual(Decimal(new_product["price"]), test_product.price)
        self.assertEqual(new_product["available"], test_product.available)
        self.assertEqual(new_product["category"], test_product.category.name)

    def test_create_product_with_no_name(self):
        """It should not Create a Product without a name"""
        product = self._create_products()[0]
        new_product = product.serialize()
        del new_product["name"]

        response = self.client.post(BASE_URL, json=new_product)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_product_no_content_type(self):
        """It should not Create a Product with no Content-Type"""
        response = self.client.post(BASE_URL, data="bad data")
        self.assertEqual(
            response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        )

    def test_create_product_wrong_content_type(self):
        """It should not Create a Product with wrong Content-Type"""
        response = self.client.post(
            BASE_URL, data={}, content_type="plain/text"
        )
        self.assertEqual(
            response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        )

    ############################################################
    # TEST READ
    ############################################################

    def test_get_product(self):
        """It should Read a Product"""
        product = self._create_products()[0]

        response = self.client.get(f"{BASE_URL}/{product.id}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()
        self.assertEqual(data["id"], product.id)
        self.assertEqual(data["name"], product.name)
        self.assertEqual(data["description"], product.description)

    def test_get_product_not_found(self):
        """It should return 404 for a Product that does not exist"""
        response = self.client.get(f"{BASE_URL}/999999")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    ############################################################
    # TEST UPDATE
    ############################################################

    def test_update_product(self):
        """It should Update an existing Product"""
        product = self._create_products()[0]

        update_data = product.serialize()
        update_data["name"] = "Updated Product"
        update_data["description"] = "Updated description"
        update_data["price"] = "99.99"
        update_data["available"] = False
        update_data["category"] = Category.TOOLS.name

        response = self.client.put(
            f"{BASE_URL}/{product.id}", json=update_data
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.get_json()
        self.assertEqual(data["id"], product.id)
        self.assertEqual(data["name"], "Updated Product")
        self.assertEqual(data["description"], "Updated description")
        self.assertEqual(Decimal(data["price"]), Decimal("99.99"))
        self.assertFalse(data["available"])
        self.assertEqual(data["category"], Category.TOOLS.name)

    ############################################################
    # TEST DELETE
    ############################################################

    def test_delete_product(self):
        """It should Delete a Product"""
        product = self._create_products()[0]

        response = self.client.delete(f"{BASE_URL}/{product.id}")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        response = self.client.get(f"{BASE_URL}/{product.id}")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    ############################################################
    # TEST LIST ALL
    ############################################################

    def test_get_product_list(self):
        """It should Get a list of Products"""
        self._create_products(3)

        response = self.client.get(BASE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()
        self.assertEqual(len(data), 3)

    ############################################################
    # TEST QUERY BY NAME
    ############################################################

    def test_query_by_name(self):
        """It should Query Products by Name"""
        self._create_product(name="Hat")
        self._create_product(name="Shoes")

        response = self.client.get(f"{BASE_URL}?name=Hat")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()

        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "Hat")

    ############################################################
    # TEST QUERY BY CATEGORY
    ############################################################

    def test_query_by_category(self):
        """It should Query Products by Category"""
        self._create_product(category=Category.FOOD)
        self._create_product(category=Category.TOOLS)

        response = self.client.get(f"{BASE_URL}?category=FOOD")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()

        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["category"], Category.FOOD.name)

    ############################################################
    # TEST QUERY BY AVAILABILITY
    ############################################################

    def test_query_by_availability(self):
        """It should Query Products by Availability"""
        self._create_product(available=True)
        self._create_product(available=False)

        response = self.client.get(f"{BASE_URL}?available=true")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()

        self.assertEqual(len(data), 1)
        self.assertTrue(data[0]["available"])
