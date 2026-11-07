from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.rate_limiters import InMemoryRateLimiter

# read .env
load_dotenv()

# Max RPM = 3, so max RPS = 0.05
rate_limiter = InMemoryRateLimiter(requests_per_second=0.05)

# Use Gemini AI, retry once if fails, and rate limit to avoid exceeding the quota
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    rate_limiter=rate_limiter, 
    max_retries=1,
    max_tokens=None
)