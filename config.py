import os
from dotenv import load_dotenv

load_dotenv()

# AI Provider
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai")  # "openai" or "anthropic"
AI_MODEL = os.getenv("AI_MODEL", "gpt-5")

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Screenshot settings
VIEWPORT_WIDTH = 1280
VIEWPORT_HEIGHT = 800
SCREENSHOT_TIMEOUT = 30000  # ms
PAGE_LOAD_TIMEOUT = 30000  # ms

# Output paths
OUTPUT_DIR = "output"

# Common page paths to try when discovering site pages
COMMON_ABOUT_PATHS = ["/about", "/about-us", "/about-me", "/who-we-are", "/our-story"]
COMMON_SERVICES_PATHS = ["/services", "/what-we-do", "/our-services", "/solutions", "/contact", "/contact-us"]
