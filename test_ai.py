from dotenv import load_dotenv
from src.agent.brain import BrainAgent

def test_generation():
    print("Loading environment variables...")
    load_dotenv()
    
    print("Initializing Brain Agent (connecting to Gemini)...")
    try:
        agent = BrainAgent()
        
        print("\nRequesting an alpha expression...")
        alpha = agent.generate_alpha(
            feedback="Create a simple initial alpha using price momentum", 
            context="Available fields: close, open, high, low, volume."
        )
        
        print("\n--- Success! ---")
        print(f"Generated Alpha: {alpha}")
        
    except Exception as e:
        print(f"\n--- Error ---")
        print(f"Failed to generate alpha. Error: {e}")
        print("Please ensure your GOOGLE_API_KEY in the .env file is correct.")

if __name__ == "__main__":
    test_generation()
