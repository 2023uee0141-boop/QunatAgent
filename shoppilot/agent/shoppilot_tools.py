import os
import json
import logging

logger = logging.getLogger(__name__)

# Since we don't have a specific RapidAPI endpoint configured yet,
# we will provide a mock implementation that simulates a product search API.
# You can replace the contents of these functions with actual `requests.get()` 
# calls to your chosen RapidAPI endpoint later.

def search_products(query: str, max_price: float = None) -> list:
    """Mock search products from an API."""
    logger.info(f"Searching for: {query} with max price: {max_price}")
    # Mock data returning gaming mice
    return [
        {
            "id": "B082G5SPR5",
            "product_name": "Razer Basilisk X Hyperspeed Wireless Gaming Mouse",
            "price": 1999,
            "rating": 4.5,
            "reviews_count": 15000,
            "seller": "Appario Retail",
            "url": "https://amazon.in/dp/B082G5SPR5",
            "wireless": True
        },
        {
            "id": "B08L8C31Q8",
            "product_name": "Logitech G304 Lightspeed Wireless Gaming Mouse",
            "price": 1895,
            "rating": 4.6,
            "reviews_count": 22000,
            "seller": "Electronics Store",
            "url": "https://amazon.in/dp/B08L8C31Q8",
            "wireless": True
        },
        {
            "id": "B0C1Z83R2Y",
            "product_name": "Razer DeathAdder V2 X HyperSpeed",
            "price": 2499, # Slightly over budget, to test filtering
            "rating": 4.4,
            "reviews_count": 5000,
            "seller": "Appario Retail",
            "url": "https://amazon.in/dp/B0C1Z83R2Y",
            "wireless": True
        },
        {
            "id": "B09VPH7B1K",
            "product_name": "HyperX Pulsefire Haste Gaming Mouse",
            "price": 1490,
            "rating": 4.2, # Below requested rating
            "reviews_count": 3000,
            "seller": "Tech Gadgets",
            "url": "https://amazon.in/dp/B09VPH7B1K",
            "wireless": False
        },
        {
            "id": "B0C27H299F",
            "product_name": "Cosmic Byte Kilonova Wireless",
            "price": 1699,
            "rating": 4.3,
            "reviews_count": 1200,
            "seller": "Cosmic Byte Official",
            "url": "https://amazon.in/dp/B0C27H299F",
            "wireless": True
        }
    ]

def get_product_reviews(product_id: str) -> dict:
    """Mock fetching reviews for a product."""
    logger.info(f"Fetching reviews for product: {product_id}")
    mock_reviews = {
        "B082G5SPR5": {
            "reviews": [
                "Great battery life and sensor.",
                "Sometimes double clicks after a year of use.",
                "Perfect for large hands, very comfortable."
            ]
        },
        "B08L8C31Q8": {
            "reviews": [
                "Best budget wireless mouse hands down.",
                "A bit small for my hands.",
                "Zero latency, love the Hero sensor."
            ]
        },
        "B0C27H299F": {
            "reviews": [
                "Good value for money, RGB is nice.",
                "Build quality feels a bit cheap.",
                "Battery drains fast if RGB is on."
            ]
        }
    }
    return mock_reviews.get(product_id, {"reviews": ["Standard product, works as expected."]})

def get_price_comparison(product_id: str) -> dict:
    """Mock fetching price comparison across marketplaces."""
    logger.info(f"Fetching price comparison for: {product_id}")
    mock_prices = {
        "B082G5SPR5": {"best_price": 1899, "discount": 100, "coupon": "RAZER100", "marketplace": "Amazon"},
        "B08L8C31Q8": {"best_price": 1895, "discount": 0, "coupon": None, "marketplace": "Amazon"},
        "B0C27H299F": {"best_price": 1500, "discount": 199, "coupon": "CB199", "marketplace": "CosmicByteSite"}
    }
    return mock_prices.get(product_id, {"best_price": 2000, "discount": 0, "coupon": None, "marketplace": "Unknown"})

def get_delivery_estimate(product_id: str) -> dict:
    """Mock fetching delivery estimates."""
    logger.info(f"Fetching delivery estimate for: {product_id}")
    mock_delivery = {
        "B082G5SPR5": {"availability": "In Stock", "delivery_days": 2, "shipping_cost": 0},
        "B08L8C31Q8": {"availability": "In Stock", "delivery_days": 1, "shipping_cost": 0},
        "B0C27H299F": {"availability": "Low Stock", "delivery_days": 4, "shipping_cost": 50}
    }
    return mock_delivery.get(product_id, {"availability": "In Stock", "delivery_days": 3, "shipping_cost": 0})
