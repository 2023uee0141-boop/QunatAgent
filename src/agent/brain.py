import os
import json
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

# Define the State for the workflow
class AgentState(TypedDict):
    context: str
    feedback: str
    research_brief: str
    hypotheses: List[str]
    base_expressions: List[str]
    candidate_expressions: List[str]
    final_alphas: List[str]

class BrainAgent:
    def __init__(self):
        # 1. Research Agent (Gemini Flash)
        self.research_llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7)
        
        # 2. Idea Agent & 5. Quality Agent (Groq instead of DeepSeek directly)
        groq_key = os.environ.get("Groq_API_KEY", "")
        self.reasoning_llm = ChatOpenAI(
            model="llama-3.3-70b-versatile", # Switched to a supported high-reasoning model on Groq
            api_key=groq_key, 
            base_url="https://api.groq.com/openai/v1"
        )
        
        # 3. Expression (Qwen3 235B), 4. Mutation (Qwen3 32B), 6. Knowledge (Qwen3 14B) via OpenRouter
        openrouter_key = os.environ.get("Openroter_API_KEY", "")
        
        self.expression_llm = ChatOpenAI(
            model="llama-3.3-70b-versatile", 
            api_key=groq_key, 
            base_url="https://api.groq.com/openai/v1"
        )
        self.mutation_llm = ChatOpenAI(
            model="llama-3.3-70b-versatile", 
            api_key=groq_key, 
            base_url="https://api.groq.com/openai/v1"
        )
        self.knowledge_llm = ChatOpenAI(
            model="llama-3.3-70b-versatile", 
            api_key=groq_key, 
            base_url="https://api.groq.com/openai/v1"
        )
        
        self.workflow = self._build_graph()
        
    def _build_graph(self):
        workflow = StateGraph(AgentState)
        
        workflow.add_node("research", self._research_node)
        workflow.add_node("idea", self._idea_node)
        workflow.add_node("expression", self._expression_node)
        workflow.add_node("mutation", self._mutation_node)
        workflow.add_node("quality", self._quality_node)
        workflow.add_node("knowledge", self._knowledge_node)
        
        workflow.set_entry_point("research")
        workflow.add_edge("research", "idea")
        workflow.add_edge("idea", "expression")
        workflow.add_edge("expression", "mutation")
        workflow.add_edge("mutation", "quality")
        workflow.add_edge("quality", "knowledge")
        workflow.add_edge("knowledge", END)
        
        return workflow.compile()

    def _research_node(self, state: AgentState):
        prompt = PromptTemplate.from_template(
            "You are a Research Agent. Analyze the market context and simulation feedback. "
            "Context: {context}\nFeedback: {feedback}\n"
            "Output a structured research brief proposing market anomalies to target."
        )
        chain = prompt | self.research_llm | StrOutputParser()
        brief = chain.invoke({"context": state["context"], "feedback": state.get("feedback", "Initial run")})
        return {"research_brief": brief}

    def _idea_node(self, state: AgentState):
        prompt = PromptTemplate.from_template(
            "You are an Idea Agent. Based on the following research, generate 20 distinct alpha hypotheses.\n"
            "Research: {research_brief}\n"
            "Output ONLY a valid JSON list of strings, e.g. [\"hypothesis 1\", \"hypothesis 2\", ...]."
        )
        chain = prompt | self.reasoning_llm | StrOutputParser()
        response = chain.invoke({"research_brief": state["research_brief"]})
        try:
            # Simple cleanup in case DeepSeek wraps in markdown
            cleaned = response.replace("```json", "").replace("```", "").strip()
            hypotheses = json.loads(cleaned)
        except:
            hypotheses = [response]
        return {"hypotheses": hypotheses}

    def _expression_node(self, state: AgentState):
        prompt = PromptTemplate.from_template(
            "You are an Expression Agent. Translate these hypotheses into WorldQuant Brain alpha expressions.\n"
            "Hypotheses: {hypotheses}\n"
            "Use operators like ts_rank(), decay_linear(), group_neutralize().\n"
            "Output ONLY a JSON list of strings representing the raw formulas."
        )
        chain = prompt | self.expression_llm | StrOutputParser()
        response = chain.invoke({"hypotheses": json.dumps(state["hypotheses"])})
        try:
            cleaned = response.replace("```json", "").replace("```", "").strip()
            expressions = json.loads(cleaned)
        except:
            expressions = [response]
        return {"base_expressions": expressions}

    def _mutation_node(self, state: AgentState):
        prompt = PromptTemplate.from_template(
            "You are a Mutation Agent. Given these base alpha expressions, generate 2 variations for each (e.g., changing lookback periods or operators).\n"
            "Base Expressions: {base_expressions}\n"
            "Output ONLY a JSON list of ALL candidate strings (base + variations)."
        )
        chain = prompt | self.mutation_llm | StrOutputParser()
        response = chain.invoke({"base_expressions": json.dumps(state["base_expressions"])})
        try:
            cleaned = response.replace("```json", "").replace("```", "").strip()
            candidates = json.loads(cleaned)
        except:
            candidates = state["base_expressions"]
        return {"candidate_expressions": candidates}

    def _quality_node(self, state: AgentState):
        prompt = PromptTemplate.from_template(
            "You are a Quality Agent. Review these candidate alpha expressions for syntax errors, logical soundness, and overfitting.\n"
            "Candidates: {candidate_expressions}\n"
            "Select the TOP 3 most robust and distinct alphas.\n"
            "Output ONLY a JSON list containing exactly 3 strings of the chosen alphas."
        )
        chain = prompt | self.reasoning_llm | StrOutputParser()
        response = chain.invoke({"candidate_expressions": json.dumps(state["candidate_expressions"])})
        try:
            cleaned = response.replace("```json", "").replace("```", "").strip()
            final_alphas = json.loads(cleaned)
            # Ensure it's max 3
            final_alphas = final_alphas[:3]
        except:
            final_alphas = state["candidate_expressions"][:3]
        return {"final_alphas": final_alphas}

    def _knowledge_node(self, state: AgentState):
        # The Knowledge Agent finalizes the output. In a full loop, it would also process simulation results.
        # Here it just formats the final output to pass back to main.py
        return {"final_alphas": state["final_alphas"]}

    def generate_alpha_batch(self, feedback="Initial generation", context="") -> List[str]:
        """
        Runs the full LangGraph pipeline and returns a list of 3 alpha strings.
        """
        initial_state = {
            "context": context,
            "feedback": feedback,
            "research_brief": "",
            "hypotheses": [],
            "base_expressions": [],
            "candidate_expressions": [],
            "final_alphas": []
        }
        
        final_state = self.workflow.invoke(initial_state)
        return final_state.get("final_alphas", [])
