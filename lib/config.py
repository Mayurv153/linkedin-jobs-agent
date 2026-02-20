"""
Configuration for LinkedIn Jobs Monitoring Agent.
Keywords, locations, filters, and environment variables.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ─── ScrapingDog API ─────────────────────────────────────────────
SCRAPINGDOG_API_KEY = os.getenv("SCRAPINGDOG_API_KEY", "")
SCRAPINGDOG_JOBS_URL = "https://api.scrapingdog.com/jobs/"
SCRAPINGDOG_JOB_DETAIL_URL = "https://api.scrapingdog.com/jobs"

# ─── Gmail SMTP ──────────────────────────────────────────────────
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", "")

# ─── Cron Secret ─────────────────────────────────────────────────
CRON_SECRET = os.getenv("CRON_SECRET", "")

# ─── Search Configuration ────────────────────────────────────────
SEARCH_KEYWORDS = [
    "data science",
    "fullstack developer",
    "web developer",
    "react developer",
    "backend engineer",
    "frontend engineer",
    "prompt engineer",
    "generative AI",
    "AI ML engineer",
]

# India GeoID on LinkedIn
GEOID_INDIA = "102713980"

# Experience levels to search (ScrapingDog values)
EXPERIENCE_LEVELS = [
    "internship",
    "entry_level",
    "associate",
]

# Sort by posting date — "day" = last 24 hours
SORT_BY = "day"

# Job type filters (search all of these)
JOB_TYPES = [
    "full_time",
    "internship",
]

# ─── Quality Scoring ─────────────────────────────────────────────
QUALITY_THRESHOLD = 40  # Minimum score (0-100) to include in report

# Known reputable companies (bonus points in scoring)
REPUTABLE_COMPANIES = [
    "google", "microsoft", "amazon", "meta", "apple", "netflix",
    "flipkart", "swiggy", "zomato", "razorpay", "phonepe", "cred",
    "freshworks", "zoho", "infosys", "tcs", "wipro", "hcl",
    "cognizant", "accenture", "deloitte", "capgemini", "ibm",
    "oracle", "salesforce", "adobe", "nvidia", "intel", "samsung",
    "uber", "ola", "paytm", "myntra", "meesho", "groww",
    "zerodha", "juspay", "dream11", "unacademy", "byju",
    "atlassian", "thoughtworks", "hashedin", "tekion",
    "goldman sachs", "morgan stanley", "jp morgan", "barclays",
    "deutsche bank", "hsbc", "mastercard", "visa",
    "airbnb", "spotify", "twitter", "linkedin", "stripe",
]

# Blocklisted companies (scams, training institutes, fake postings)
BLOCKED_COMPANIES = [
    "besant technologies", "intellipaat", "edureka", "simplilearn",
    "ducat", "cetpa", "aptron", "croma campus", "webtrackker",
    "quality thought", "janbask training", "h2k infosys training",
    "naresh i technologies", "koenig solutions", "apponix",
    "training institute", "placement guarantee", "100% job guarantee",
    "work from home jobs", "free training", "no experience needed apply now",
]

# Keywords that indicate scam/low-quality postings
SCAM_INDICATORS = [
    "training provided", "no experience required apply",
    "work from home earn", "guaranteed placement",
    "registration fee", "refundable deposit",
    "multi level marketing", "mlm", "network marketing",
    "data entry operator", "typing job", "form filling",
    "paid internship guaranteed", "free laptop",
]

# ─── Job Categories (for grouping in email) ──────────────────────
JOB_CATEGORIES = {
    "🤖 AI / ML / Gen AI": [
        "ai engineer", "ml engineer", "machine learning",
        "artificial intelligence", "deep learning", "nlp",
        "computer vision", "ai ml", "aiml",
        "generative ai", "gen ai", "llm", "prompt engineer",
        "langchain", "rag", "chatgpt",
    ],
    "📊 Data Science": [
        "data scientist", "data analyst", "data science",
        "analytics", "business intelligence", "data engineer",
    ],
    "🌐 Full-Stack / Web Development": [
        "full stack", "fullstack", "full-stack",
        "web developer", "web development",
        "mern", "mean", "react developer",
    ],
    "🎨 Frontend Development": [
        "frontend", "front-end", "front end",
        "react", "angular", "vue", "nextjs", "next.js",
        "ui developer", "ui engineer",
    ],
    "⚙️ Backend Development": [
        "backend", "back-end", "back end",
        "backend engineer", "python developer", "java developer",
        "node.js", "golang", "django", "flask",
        "spring boot", "microservices", "fastapi",
    ],
}
