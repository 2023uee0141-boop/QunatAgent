import os
import json
import logging
from dotenv import load_dotenv

# Ensure we import correctly from shoppilot package
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shoppilot.agent.shoppilot_brain import ShoppilotBrain

logging.basicConfig(level=logging.INFO, format="%(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def main():
    # Load environment variables from shoppilot/.env
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    load_dotenv(env_path)
    
    # Check for Groq API key
    if not os.environ.get("GROQ_API_KEY"):
        logger.error("Please set GROQ_API_KEY in the shoppilot/.env file.")
        return

    logger.info("Initializing ShopPilot Brain...")
    try:
        brain = ShoppilotBrain()
    except Exception as e:
        logger.error(f"Failed to initialize ShopPilot: {e}")
        return

    query = "Find the best gaming mouse"
    requirements = {
        "max_budget": 2000,
        "min_rating": 4.3,
        "min_reviews": 1000,
        "delivery_days": 3,
        "preferred": "wireless"
    }

    logger.info(f"Starting ShopPilot request: {query} under ₹{requirements['max_budget']}")
    
    # Run the pipeline
    final_state = brain.run(query, requirements)
    
    # Print out the structured results
    print("\n" + "="*50)
    print("SHOPPILOT RESULTS")
    print("="*50 + "\n")
    
    print("1. TOP 3 PRODUCTS:")
    for idx, rec in enumerate(final_state.get("recommendations", [])):
        pid = rec.get("id")
        reason = rec.get("reason", "No reason provided")
        product = next((p for p in final_state.get("search_results", []) if p["id"] == pid), None)
        if product:
            print(f"  {idx+1}. {product['product_name']}")
            print(f"     Price: ₹{product['price']} | Rating: {product['rating']} ({product['reviews_count']} reviews)")
            print(f"     Reason: {reason}\n")
            
    print("2. REVIEW SUMMARY:")
    for pid, rev_data in final_state.get("reviews_data", {}).items():
        product = next((p for p in final_state.get("search_results", []) if p["id"] == pid), None)
        if product:
            print(f"  - {product['product_name']}")
            print(f"    Pros: {', '.join(rev_data.get('pros', []))}")
            print(f"    Cons: {', '.join(rev_data.get('cons', []))}")
            print(f"    Sentiment: {rev_data.get('sentiment_score')}/10 | Trust: {rev_data.get('trust_score')}/10\n")
            
    print("3. PRICE COMPARISON:")
    for pid, price_info in final_state.get("price_data", {}).items():
        product = next((p for p in final_state.get("search_results", []) if p["id"] == pid), None)
        if product:
            print(f"  - {product['product_name']}: Best Price ₹{price_info.get('best_price')} at {price_info.get('marketplace')}")
            if price_info.get('discount'):
                print(f"    Discount: ₹{price_info.get('discount')} (Coupon: {price_info.get('coupon')})")
            print()

    print("4. DELIVERY ESTIMATE:")
    for pid, del_info in final_state.get("delivery_data", {}).items():
        product = next((p for p in final_state.get("search_results", []) if p["id"] == pid), None)
        if product:
            print(f"  - {product['product_name']}: {del_info.get('availability')} (Delivery in {del_info.get('delivery_days')} days)")
            print()
            
    print("5. FINAL RECOMMENDATION:")
    final_rec = final_state.get("final_recommendation", {})
    if final_rec:
        pid = final_rec.get("id")
        reason = final_rec.get("reason", "")
        product = next((p for p in final_state.get("search_results", []) if p["id"] == pid), None)
        if product:
            print(f"  {product['product_name']} is the best choice!")
            print(f"  Reason: {reason}\n")
    
    print("6. CHECKOUT LINK:")
    cart = final_state.get("cart_summary", {})
    if cart:
        print(f"  Product: {cart.get('product_name')}")
        print(f"  Total Price: ₹{cart.get('total_price')}")
        if cart.get("discount_applied"):
            print(f"  Coupon applied: {cart.get('discount_applied')}")
        print(f"  Buy Here: {cart.get('checkout_url')}")
    else:
        print("  No checkout link available.")

    print("\n" + "="*50)
    print("ShopPilot finished. Please confirm checkout manually. Agent stops here.")
    print("="*50 + "\n")

if __name__ == "__main__":
    main()
