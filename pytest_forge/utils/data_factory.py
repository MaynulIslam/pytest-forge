"""
DataFactory: Generates realistic, reproducible fake test data.

Uses the Faker library under the hood.  Pass a fixed ``seed`` to make all
generated data deterministic — useful for snapshot tests and debugging.
"""
from __future__ import annotations

import random
import string
from typing import Any, Dict, Optional

from faker import Faker


class DataFactory:
    """
    Factory for generating fake test data with optional seeded randomness.

    Attributes:
        fake: The underlying Faker instance.
    """

    def __init__(self, seed: Optional[int] = None) -> None:
        """
        Initialise the DataFactory.

        Args:
            seed: Optional integer seed for reproducible data generation.
                  Pass ``42`` to always get the same values.
        """
        self.fake: Faker = Faker()
        if seed is not None:
            Faker.seed(seed)
            random.seed(seed)

    # ------------------------------------------------------------------
    # Domain objects
    # ------------------------------------------------------------------

    def user(self) -> Dict[str, Any]:
        """
        Generate a fake user profile.

        Returns:
            Dict with keys: name, email, password, phone, address.
        """
        return {
            "name": self.fake.name(),
            "email": self.fake.email(),
            "password": self.fake.password(length=12, special_chars=True),
            "phone": self.fake.phone_number(),
            "address": {
                "street": self.fake.street_address(),
                "city": self.fake.city(),
                "state": self.fake.state(),
                "zip": self.fake.zipcode(),
                "country": self.fake.country(),
            },
        }

    def product(self) -> Dict[str, Any]:
        """
        Generate a fake product listing.

        Returns:
            Dict with keys: name, price, sku, category, description.
        """
        return {
            "name": self.fake.catch_phrase(),
            "price": round(random.uniform(1.0, 9999.99), 2),
            "sku": self.fake.bothify("???-####-???").upper(),
            "category": self.fake.word(
                ext_word_list=["Electronics", "Clothing", "Books", "Home", "Sports", "Toys"]
            ),
            "description": self.fake.paragraph(nb_sentences=3),
        }

    def order(self) -> Dict[str, Any]:
        """
        Generate a fake order.

        Returns:
            Dict with keys: order_id, user, items, total, status.
        """
        items = [self.product() for _ in range(random.randint(1, 5))]
        total = sum(item["price"] for item in items)
        return {
            "order_id": self.fake.uuid4(),
            "user": self.user(),
            "items": items,
            "total": round(total, 2),
            "status": random.choice(["pending", "processing", "shipped", "delivered", "cancelled"]),
        }

    def credit_card(self) -> Dict[str, Any]:
        """
        Generate a fake credit card (never real card data).

        Returns:
            Dict with keys: number, cvv, expiry, holder.
        """
        return {
            "number": self.fake.credit_card_number(card_type=None),
            "cvv": self.fake.credit_card_security_code(),
            "expiry": self.fake.credit_card_expire(start="now", end="+10y", date_format="%m/%y"),
            "holder": self.fake.name(),
        }

    # ------------------------------------------------------------------
    # Primitives
    # ------------------------------------------------------------------

    def random_string(self, length: int = 10) -> str:
        """
        Generate a random alphanumeric string.

        Args:
            length: Number of characters (default 10).

        Returns:
            A string of random ASCII letters and digits.
        """
        return "".join(random.choices(string.ascii_letters + string.digits, k=length))

    def random_email(self) -> str:
        """
        Generate a random email address.

        Returns:
            A valid-looking random email string.
        """
        return self.fake.email()

    def random_phone(self) -> str:
        """
        Generate a random phone number.

        Returns:
            A random phone number string.
        """
        return self.fake.phone_number()
