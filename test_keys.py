import os
from dotenv import load_dotenv
from src.agent.brain import BrainAgent

def test_pipeline():
    load_dotenv(override=True)
    print("Initializing BrainAgent...")
    try:
        brain = BrainAgent()
        print("Running the pipeline (this may take a minute as 6 agents interact)...")
        alphas = brain.generate_alpha_batch(feedback="Initial test", context="Available fields: close, open")
        print("\n--- PIPELINE SUCCESS ---")
        print(f"Generated {len(alphas)} alphas:")
        for idx, alpha in enumerate(alphas):
            print(f"{idx+1}: {alpha}")
    except Exception as e:
        print("\n--- PIPELINE ERROR ---")
        print(e)

if __name__ == "__main__":
    test_pipeline()
