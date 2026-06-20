from typing import TypedDict, List, Dict, Any

class ShoppilotState(TypedDict):
    query: str
    requirements: Dict[str, Any]
    search_results: List[Dict[str, Any]]
    reviews_data: Dict[str, Dict[str, Any]]
    price_data: Dict[str, Dict[str, Any]]
    delivery_data: Dict[str, Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    final_recommendation: Dict[str, Any]
    cart_summary: Dict[str, Any]
