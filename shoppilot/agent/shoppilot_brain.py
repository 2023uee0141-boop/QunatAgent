import os
import json
import logging
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_groq import ChatGroq

from shoppilot.agent.shoppilot_state import ShoppilotState
from shoppilot.agent.shoppilot_tools import (
    search_products,
    get_product_reviews,
    get_price_comparison,
    get_delivery_estimate
)

logger = logging.getLogger(__name__)

class ShoppilotBrain:
    def __init__(self):
        groq_key = os.environ.get("GROQ_API_KEY")
        if not groq_key:
            raise ValueError("GROQ_API_KEY environment variable not found. Please set it in .env")
        
        # We use a Groq model for fast reasoning across agents
        self.llm = ChatGroq(temperature=0, model_name="llama3-70b-8192", api_key=groq_key)
        self.workflow = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(ShoppilotState)
        
        # Add the 6 agents as nodes
        workflow.add_node("search_agent", self._search_node)
        workflow.add_node("review_analysis_agent", self._review_analysis_node)
        workflow.add_node("price_comparison_agent", self._price_comparison_node)
        workflow.add_node("delivery_agent", self._delivery_node)
        workflow.add_node("recommendation_agent", self._recommendation_node)
        workflow.add_node("cart_agent", self._cart_node)
        
        # Define edges
        workflow.set_entry_point("search_agent")
        workflow.add_edge("search_agent", "review_analysis_agent")
        workflow.add_edge("review_analysis_agent", "price_comparison_agent")
        workflow.add_edge("price_comparison_agent", "delivery_agent")
        workflow.add_edge("delivery_agent", "recommendation_agent")
        workflow.add_edge("recommendation_agent", "cart_agent")
        workflow.add_edge("cart_agent", END)
        
        return workflow.compile()

    # ----------------------------------------------------------------
    # AGENT 1: SEARCH AGENT
    # ----------------------------------------------------------------
    def _search_node(self, state: ShoppilotState) -> Dict[str, Any]:
        logger.info("--- Agent 1: Search Agent ---")
        requirements = state.get("requirements", {})
        query = state.get("query", "gaming mouse")
        max_budget = requirements.get("max_budget", 2000)
        min_rating = requirements.get("min_rating", 4.3)
        min_reviews = requirements.get("min_reviews", 1000)
        
        # Fetch raw data
        raw_products = search_products(query, max_price=max_budget)
        
        # LLM can be used to filter or analyze, but for structured tool usage, we filter directly:
        filtered_products = [
            p for p in raw_products
            if p["price"] <= max_budget
            and p["rating"] >= min_rating
            and p["reviews_count"] >= min_reviews
        ]
        
        return {"search_results": filtered_products}

    # ----------------------------------------------------------------
    # AGENT 2: REVIEW ANALYSIS AGENT
    # ----------------------------------------------------------------
    def _review_analysis_node(self, state: ShoppilotState) -> Dict[str, Any]:
        logger.info("--- Agent 2: Review Analysis Agent ---")
        search_results = state.get("search_results", [])
        reviews_data = {}
        
        prompt = PromptTemplate.from_template(
            "You are a Review Analysis Agent. Analyze the following reviews for a product.\n"
            "Reviews: {reviews}\n"
            "Extract recurring complaints (cons), recurring strengths (pros), calculate a sentiment_score (1-10), and a trust_score (1-10).\n"
            "Output ONLY valid JSON like: {{\"pros\": [\"x\"], \"cons\": [\"y\"], \"sentiment_score\": 8, \"trust_score\": 9}}"
        )
        chain = prompt | self.llm | StrOutputParser()
        
        for product in search_results:
            pid = product["id"]
            raw_reviews = get_product_reviews(pid)
            try:
                response = chain.invoke({"reviews": json.dumps(raw_reviews["reviews"])})
                cleaned = response.replace("```json", "").replace("```", "").strip()
                analysis = json.loads(cleaned)
                reviews_data[pid] = analysis
            except Exception as e:
                logger.warning(f"Failed to parse review analysis for {pid}: {e}")
                reviews_data[pid] = {"pros": [], "cons": [], "sentiment_score": 5, "trust_score": 5}
                
        return {"reviews_data": reviews_data}

    # ----------------------------------------------------------------
    # AGENT 3: PRICE COMPARISON AGENT
    # ----------------------------------------------------------------
    def _price_comparison_node(self, state: ShoppilotState) -> Dict[str, Any]:
        logger.info("--- Agent 3: Price Comparison Agent ---")
        search_results = state.get("search_results", [])
        price_data = {}
        
        for product in search_results:
            pid = product["id"]
            price_info = get_price_comparison(pid)
            price_data[pid] = price_info
            
        return {"price_data": price_data}

    # ----------------------------------------------------------------
    # AGENT 4: DELIVERY AGENT
    # ----------------------------------------------------------------
    def _delivery_node(self, state: ShoppilotState) -> Dict[str, Any]:
        logger.info("--- Agent 4: Delivery Agent ---")
        search_results = state.get("search_results", [])
        delivery_data = {}
        
        for product in search_results:
            pid = product["id"]
            del_info = get_delivery_estimate(pid)
            delivery_data[pid] = del_info
            
        return {"delivery_data": delivery_data}

    # ----------------------------------------------------------------
    # AGENT 5: RECOMMENDATION AGENT
    # ----------------------------------------------------------------
    def _recommendation_node(self, state: ShoppilotState) -> Dict[str, Any]:
        logger.info("--- Agent 5: Recommendation Agent ---")
        prompt = PromptTemplate.from_template(
            "You are a Recommendation Agent. Rank the following products based on these weights:\n"
            "30% Review Quality, 25% Price, 20% Product Rating, 15% Delivery Speed, 10% Discounts.\n"
            "Here is the data:\n"
            "Products: {products}\n"
            "Reviews Data: {reviews}\n"
            "Price Data: {prices}\n"
            "Delivery Data: {delivery}\n\n"
            "Provide the TOP 3 recommendations and the FINAL overall recommendation.\n"
            "Output ONLY valid JSON: {{\"top_3\": [{{\"id\": \"id\", \"rank\": 1, \"reason\": \"str\"}}], \"final_recommendation\": {{\"id\": \"id\", \"rank\": 1, \"reason\": \"str\"}}}}"
        )
        chain = prompt | self.llm | StrOutputParser()
        
        try:
            response = chain.invoke({
                "products": json.dumps(state["search_results"]),
                "reviews": json.dumps(state["reviews_data"]),
                "prices": json.dumps(state["price_data"]),
                "delivery": json.dumps(state["delivery_data"])
            })
            cleaned = response.replace("```json", "").replace("```", "").strip()
            result = json.loads(cleaned)
            top_3 = result.get("top_3", [])
            final_rec = result.get("final_recommendation", {})
        except Exception as e:
            logger.error(f"Failed to parse recommendation output: {e}")
            top_3 = []
            final_rec = {}
            
        return {"recommendations": top_3, "final_recommendation": final_rec}

    # ----------------------------------------------------------------
    # AGENT 6: CART AGENT
    # ----------------------------------------------------------------
    def _cart_node(self, state: ShoppilotState) -> Dict[str, Any]:
        logger.info("--- Agent 6: Cart Agent ---")
        final_rec = state.get("final_recommendation", {})
        pid = final_rec.get("id")
        
        if not pid:
            return {"cart_summary": {}}
            
        # Find product details
        product = next((p for p in state.get("search_results", []) if p["id"] == pid), None)
        price_info = state.get("price_data", {}).get(pid, {})
        
        if not product:
            return {"cart_summary": {}}
            
        cart_summary = {
            "checkout_url": f"{product['url']}?tag=shoppilot-checkout",
            "total_price": price_info.get("best_price", product["price"]),
            "discount_applied": price_info.get("coupon", None),
            "product_name": product["product_name"]
        }
        
        return {"cart_summary": cart_summary}

    def run(self, query: str, requirements: dict) -> ShoppilotState:
        initial_state = {
            "query": query,
            "requirements": requirements,
            "search_results": [],
            "reviews_data": {},
            "price_data": {},
            "delivery_data": {},
            "recommendations": [],
            "final_recommendation": {},
            "cart_summary": {}
        }
        return self.workflow.invoke(initial_state)
