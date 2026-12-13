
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

"""
Test cases for Product Model

Test cases can be run with:
    nosetests
    coverage report -m
"""

import os
import logging
import unittest
from decimal import Decimal

from service.models import Product, Category, db
from service import app
from tests.factories import ProductFactory

DATABASE_URI = os.getenv(
    "DATABASE_URI", "postgresql://postgres:postgres@localhost:5432/postgres"
)


######################################################################
#  P R O D U C T   M O D E L   T E S T   C A S E S
######################################################################

# pylint: disable=too-many-public-methods
class TestProductModel(unittest.TestCase):
    """Test Cases for Product Model"""

    @classmethod
    def setUpClass(cls):
        """This runs once before the entire test suite"""
        app.config["TESTING"] = True
        app.config["DEBUG"] = False
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
        app.logger.setLevel(logging.CRITICAL)
        Product.init_db(app)

    @classmethod
    def tearDownClass(cls):
        """This runs once after the entire test suite"""
        db.session.close()

    def setUp(self):
        """This runs before each test"""
        db.session.query(Product).delete()
        db.session.commit()

    def tearDown(self):
        """This runs after each test"""
        db.session.remove()

    ######################################################################
    #  T E S T   C A S E S
    ######################################################################

    def test_create_a_product(self):
        """It should Create a product and assert that it exists"""
        product = Product(
            name="Fedora",
            description="A red hat",
            price=12.50,
            available=True,
            category=Category.CLOTHS,
        )
        self.assertEqual(str(product), "<Product Fedora id=[None]>")
        self.assertIsNotNone(product)
        self.assertIsNone(product.id)
        self.assertEqual(product.name, "Fedora")
        self.assertEqual(product.description, "A red hat")
        self.assertEqual(product.available, True)
        self.assertEqual(product.price, 12.50)
        self.assertEqual(product.category, Category.CLOTHS)

    def test_add_a_product(self):
        """It should Create a product and add it to the database"""
        products = Product.all()
        self.assertEqual(products, [])

        product = ProductFactory()
        product.id = None
        product.create()

        self.assertIsNotNone(product.id)
        products = Product.all()
        self.assertEqual(len(products), 1)

        new_product = products[0]
        self.assertEqual(new_product.name, product.name)
        self.assertEqual(new_product.description, product.description)
        self.assertEqual(Decimal(new_product.price), product.price)
        self.assertEqual(new_product.available, product.available)
        self.assertEqual(new_product.category, product.category)

    def test_read_a_product(self):
        """It should Read a Product"""
        product = ProductFactory()
        product.id = None
        product.create()

        found_product = Product.find(product.id)

        self.assertIsNotNone(found_product)
        self.assertEqual(found_product.id, product.id)
        self.assertEqual(found_product.name, product.name)

    def test_update_a_product(self):
        """It should Update a Product"""
        product = ProductFactory()
        product.id = None
        product.create()

        product.name = "Updated Product"
        product.description = "Updated description"
        product.price = Decimal("99.99")
        product.available = False
        product.category = Category.TOOLS
        product.update()

        updated_product = Product.find(product.id)

        self.assertEqual(updated_product.name, "Updated Product")
        self.assertEqual(updated_product.description, "Updated description")
        self.assertEqual(updated_product.price, Decimal("99.99"))
        self.assertFalse(updated_product.available)
        self.assertEqual(updated_product.category, Category.TOOLS)

    def test_delete_a_product(self):
        """It should Delete a Product"""
        product = ProductFactory()
        product.id = None
        product.create()

        product_id = product.id
        product.delete()

        self.assertIsNone(Product.find(product_id))

    def test_list_all_products(self):
        """It should List All Products"""
        products = ProductFactory.create_batch(3)

        for product in products:
            product.id = None
            product.create()

        all_products = Product.all()

        self.assertEqual(len(all_products), 3)

    def test_find_by_name(self):
        """It should Find Products by Name"""
        product = ProductFactory()
        product.id = None
        product.name = "Hat"
        product.create()

        found_products = Product.find_by_name("Hat").all()

        self.assertEqual(len(found_products), 1)
        self.assertEqual(found_products[0].name, "Hat")

    def test_find_by_availability(self):
        """It should Find Products by Availability"""
        available_product = ProductFactory()
        available_product.id = None
        available_product.available = True
        available_product.create()

        unavailable_product = ProductFactory()
        unavailable_product.id = None
        unavailable_product.available = False
        unavailable_product.create()

        found_products = Product.find_by_availability(True).all()

        self.assertEqual(len(found_products), 1)
        self.assertTrue(found_products[0].available)

    def test_find_by_category(self):
        """It should Find Products by Category"""
        product = ProductFactory()
        product.id = None
        product.category = Category.FOOD
        product.create()

        found_products = Product.find_by_category(Category.FOOD).all()

        self.assertEqual(len(found_products), 1)
        self.assertEqual(found_products[0].category, Category.FOOD)
