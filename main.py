import asyncio
import os
from dotenv import load_dotenv
from src.browser.engine import BrowserEngine
from src.agent.brain import BrainAgent
from src.memory.db import Database
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_agent():
    load_dotenv(override=True)
    
    # Initialize components
    browser = BrowserEngine(headless=False)
    brain = BrainAgent()
    db = Database()
    
    # Configuration
    IDE_URL = os.getenv("BRAIN_IDE_URL", "https://platform.worldquantbrain.com/simulate")
    MAX_ITERATIONS = 10
    
    await browser.start()
    
    # Open the login page and wait for the user to manually log in
    print("\n--- ACTION REQUIRED ---")
    print("1. A browser window will open.")
    print("2. Please log into WorldQuant Brain manually.")
    print("3. Once you are logged in and see the dashboard/IDE, return to this terminal.")
    await browser.page.goto("https://platform.worldquantbrain.com/sign-in")
    
    # Wait for the user to press Enter in the terminal before proceeding
    await asyncio.to_thread(input, "Press ENTER here when you are ready to start the AI loop...")
    
    await browser.navigate_to_ide(IDE_URL)
    
    feedback = "Generate an initial alpha using price momentum over the last 10 days."
    context = "Available fields: close, open, high, low, volume."
    
    for i in range(0, MAX_ITERATIONS, 3):
        logger.info(f"--- Batch {i//3 + 1} ---")
        
        # 1. Run the Multi-Agent Pipeline to generate exactly 3 alphas
        logger.info("Running Multi-Agent Pipeline to generate 3 alphas...")
        batch_alphas = brain.generate_alpha_batch(feedback=feedback, context=context)
        
        if not batch_alphas or len(batch_alphas) < 3:
            logger.warning("Pipeline did not return 3 alphas. Falling back to simple momentum.")
            # Fallback just in case pipeline fails
            batch_alphas = ["close / delay(close, 5)", "rank(close)", "ts_rank(volume, 10)"]
            
        # 2. Inject and Trigger 3 alphas
        for j, alpha_code in enumerate(batch_alphas):
            alpha_idx = i + j
            
            # Manage tabs
            if alpha_idx > 0 and alpha_idx < 3:
                await browser.new_simulation_tab()
            elif alpha_idx >= 3:
                await browser.switch_to_tab_by_index(j)
                
            logger.info(f"Injecting Alpha {alpha_idx + 1}: {alpha_code}")
            await browser.inject_alpha(alpha_code)
            await asyncio.sleep(2)
            
            # We skip the inner generation loop since the Quality agent handles syntax
            invalid_tokens = await browser.get_invalid_tokens()
            if invalid_tokens:
                logger.warning(f"Found invalid tokens: {invalid_tokens}. Quality agent missed this.")
            
            await browser.trigger_simulation()
            await asyncio.sleep(2)
            
        # 3. Wait and extract results for the batch
        logger.info("Waiting for batch results...")
        batch_feedback = []
        for j, alpha_code in enumerate(batch_alphas):
            logger.info(f"Extracting results for Alpha {i + j + 1}...")
            await browser.switch_to_tab_by_index(j)
            
            result = await browser.extract_results(wait_time=300)
            db.log_attempt(alpha_code, result, i + j + 1)
            
            if result["status"] == "success":
                sharpe = result.get("sharpe")
                logger.info(f"Simulation {i + j + 1} Succeeded! Sharpe: {sharpe}")
                batch_feedback.append(f"Alpha '{alpha_code}' worked with Sharpe {sharpe}.")
            elif result["status"] == "error":
                error_msg = result.get("message")
                logger.info(f"Simulation {i + j + 1} Failed: {error_msg}")
                batch_feedback.append(f"Alpha '{alpha_code}' failed: {error_msg}.")
            else:
                logger.warning(f"Simulation {i + j + 1} timed out or unknown status.")
                batch_feedback.append(f"Alpha '{alpha_code}' timed out.")

        # Consolidate feedback for the Knowledge/Research agents
        feedback = "\n".join(batch_feedback)
        logger.info(f"Feedback for next iteration: {feedback}")

    await browser.stop()

if __name__ == "__main__":
    asyncio.run(run_agent())
