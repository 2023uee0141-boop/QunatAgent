from playwright.async_api import async_playwright, Page, BrowserContext
import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BrowserEngine:
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.context: BrowserContext = None
        self.page: Page = None

    async def start(self):
        logger.info("Starting browser engine...")
        self.playwright = await async_playwright().start()
        # Using chromium for better compatibility with monaco
        self.browser = await self.playwright.chromium.launch(headless=self.headless)
        self.context = await self.browser.new_context(
            no_viewport=True,
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        self.page = await self.context.new_page()

    async def navigate_to_ide(self, url: str):
        logger.info(f"Navigating to {url}")
        await self.page.goto(url, wait_until="networkidle")
        # Give Monaco time to initialize
        await asyncio.sleep(3)

    async def inject_alpha(self, alpha_code: str):
        logger.info("Injecting alpha into Monaco editor...")
        try:
            # Click on the editor to focus it
            await self.page.locator('.view-lines').first.click()
            
            # Select all text (Meta+a works on Mac)
            await self.page.keyboard.press('Meta+a')
            await self.page.keyboard.press('Backspace')
            
            # Type the new alpha code
            await self.page.keyboard.type(alpha_code)
            
        except Exception as e:
            logger.error(f"Failed to inject alpha: {e}")
            raise

    async def get_invalid_tokens(self) -> list[str]:
        """Scans the editor for white-colored tokens (mtk1) that are alphabetic, indicating unrecognized variables."""
        logger.info("Checking for invalid (white) tokens in editor...")
        try:
            invalid_tokens = await self.page.evaluate('''() => {
                const invalidTokens = [];
                const spans = document.querySelectorAll('.view-lines span[class*="mtk"]');
                for (let span of spans) {
                    // Check if it's the default color (mtk1) which means unrecognized by compiler
                    if (span.classList.contains('mtk1') && span.innerText.trim() !== '') {
                        const text = span.innerText;
                        // Extract all words from the span, ignoring punctuation like '(' or ','
                        const matches = text.match(/[a-zA-Z_][a-zA-Z0-9_]*/g);
                        if (matches) {
                            invalidTokens.push(...matches);
                        }
                    }
                }
                return [...new Set(invalidTokens)];
            }''')
            return invalid_tokens
        except Exception as e:
            logger.error(f"Error checking tokens: {e}")
            return []

    async def new_simulation_tab(self):
        """Clicks the button to open a new simulation tab in the IDE."""
        logger.info("Opening new simulation tab...")
        try:
            # 1. Try the explicit "Clone this Alpha in a new tab" button
            clone_btn = self.page.locator('text=Clone this Alpha in a new tab')
            if await clone_btn.count() > 0:
                await clone_btn.first.click()
                await asyncio.sleep(2)
                return
            
            # 2. Try the + button in the tab list
            plus_btn = self.page.locator('.add-tab-button, [title*="New"], [title*="Add"], svg.plus, .plus-icon').first
            if await plus_btn.count() > 0:
                await plus_btn.click()
                await asyncio.sleep(2)
                return
                
            logger.warning("Could not find a 'new tab' button, continuing in current tab.")
        except Exception as e:
            logger.error(f"Failed to open new tab: {e}")

    async def switch_to_tab_by_index(self, index: int):
        """Switches to the simulation tab by its 0-based index."""
        try:
            # The tabs are literally named "Simulation 1", "Simulation 2", etc.
            tab_name = f"Simulation {index + 1}"
            tab_locator = self.page.locator(f'text="{tab_name}"').first
            if await tab_locator.count() > 0:
                await tab_locator.click()
                await asyncio.sleep(1)
            else:
                logger.warning(f"Could not find tab {tab_name}")
        except Exception as e:
            logger.error(f"Failed to switch tab: {e}")

    async def trigger_simulation(self, button_selector: str = 'button:has-text("Simulate")'):
        logger.info("Triggering simulation...")
        # Since the simulate button might be disabled, wait for it to be enabled first if necessary
        try:
            await self.page.locator(button_selector).first.click()
        except Exception as e:
            logger.error(f"Failed to click simulate: {e}")
        
    async def extract_results(self, wait_time: int = 400) -> dict:
        """
        Poll the page for results or errors after simulation.
        Wait time extended to handle long simulations.
        """
        logger.info("Waiting for simulation results...")
        try:
            # Wait for either success container or error modal
            # We wait up to wait_time seconds
            await self.page.wait_for_selector('.simulation-results, .error-message, .metric-sharpe', timeout=wait_time * 1000)
            
            error_el = await self.page.query_selector('.error-message')
            if error_el:
                error_text = await error_el.inner_text()
                return {"status": "error", "message": error_text}
                
            sharpe_el = await self.page.query_selector('.metric-sharpe')
            returns_el = await self.page.query_selector('.metric-returns')
            
            return {
                "status": "success",
                "sharpe": await sharpe_el.inner_text() if sharpe_el else "N/A",
                "returns": await returns_el.inner_text() if returns_el else "N/A"
            }
        except Exception as e:
            logger.error(f"Timeout or error extracting results: {e}")
            return {"status": "timeout", "message": str(e)}

    async def stop(self):
        logger.info("Stopping browser engine...")
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
