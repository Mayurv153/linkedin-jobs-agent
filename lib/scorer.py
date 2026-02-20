"""
Job quality scoring engine.
Scores jobs 0-100 based on company reputation, description quality,
relevance, and legitimacy. Filters out scams and low-quality postings.
"""
import re
import logging
from typing import List, Dict, Any

from lib.config import (
    REPUTABLE_COMPANIES,
    BLOCKED_COMPANIES,
    SCAM_INDICATORS,
    QUALITY_THRESHOLD,
)

logger = logging.getLogger(__name__)

# Tech stack keywords that indicate a real engineering role
TECH_KEYWORDS = [
    "python", "java", "javascript", "typescript", "react", "angular",
    "vue", "node.js", "django", "flask", "spring", "docker",
    "kubernetes", "aws", "azure", "gcp", "sql", "nosql", "mongodb",
    "postgresql", "redis", "kafka", "microservices", "rest api",
    "graphql", "git", "ci/cd", "agile", "scrum", "tensorflow",
    "pytorch", "scikit-learn", "pandas", "numpy", "spark",
    "hadoop", "airflow", "mlflow", "linux", "rust", "golang",
    "c++", "c#", ".net", "swift", "kotlin", "flutter", "dart",
    "html", "css", "sass", "webpack", "nextjs", "fastapi",
]


def _score_company(job: Dict[str, Any]) -> int:
    """
    Score company quality (0-30 points).
    """
    company = job.get("company", "").lower().strip()
    score = 15  # Base score for any company

    # Check blocklist (immediate disqualification)
    for blocked in BLOCKED_COMPANIES:
        if blocked.lower() in company:
            return 0  # Zero score = will be filtered out

    # Bonus for reputable companies
    for reputable in REPUTABLE_COMPANIES:
        if reputable.lower() in company:
            score = 30
            break

    # Slight bonus for companies with longer names (more likely real)
    if len(company) > 5:
        score = min(score + 2, 30)

    return score


def _score_description(job: Dict[str, Any]) -> int:
    """
    Score description quality (0-30 points).
    """
    description = job.get("description", "").lower()

    if not description:
        return 5  # Minimal score if no description from search results

    score = 0
    word_count = len(description.split())

    # Length score (longer = more detailed = better)
    if word_count > 200:
        score += 10
    elif word_count > 100:
        score += 7
    elif word_count > 50:
        score += 4
    else:
        score += 2

    # Tech stack mentions
    tech_count = sum(1 for tech in TECH_KEYWORDS if tech in description)
    tech_score = min(tech_count * 2, 10)
    score += tech_score

    # Salary/compensation mention (transparency bonus)
    if any(kw in description for kw in ["salary", "ctc", "lpa", "compensation", "₹", "$"]):
        score += 5

    # Clear responsibilities
    if any(kw in description for kw in ["responsibilities", "requirements", "qualifications", "what you'll do", "your role"]):
        score += 5

    return min(score, 30)


def _score_relevance(job: Dict[str, Any]) -> int:
    """
    Score relevance to target roles (0-20 points).
    """
    title = job.get("title", "").lower()
    keyword = job.get("search_keyword", "").lower()
    seniority = job.get("seniority", "").lower()
    score = 10  # Base relevance (since we searched for it)

    # Title matches search keyword closely
    if keyword in title:
        score += 5

    # Seniority level match (entry-level / intern / fresher)
    if any(
        kw in seniority
        for kw in ["entry", "intern", "junior", "associate", "fresher"]
    ):
        score += 5
    elif any(kw in title.lower() for kw in ["intern", "fresher", "junior", "entry", "graduate", "trainee"]):
        score += 5

    return min(score, 20)


def _score_legitimacy(job: Dict[str, Any]) -> int:
    """
    Score legitimacy (0-20 points).
    Filters out scams, training institutes, and fake postings.
    """
    score = 10  # Base legitimacy score
    title = job.get("title", "").lower()
    company = job.get("company", "").lower()
    description = job.get("description", "").lower()
    job_link = job.get("job_link", "")

    combined_text = f"{title} {company} {description}"

    # Check scam indicators
    scam_hits = sum(1 for indicator in SCAM_INDICATORS if indicator in combined_text)
    if scam_hits > 0:
        score -= scam_hits * 5

    # Has a valid job link
    if job_link and ("linkedin.com" in job_link or "http" in job_link):
        score += 5

    # Has real job function / industries listed
    if job.get("job_function") or job.get("industries"):
        score += 5

    # Penalize if title has excessive punctuation / caps (spammy)
    original_title = job.get("title", "")
    if original_title.isupper():
        score -= 3
    if original_title.count("!") > 1 or original_title.count("$") > 0:
        score -= 3

    return max(min(score, 20), 0)


def score_job(job: Dict[str, Any]) -> int:
    """
    Calculate overall quality score for a job (0-100).
    
    Scoring breakdown:
    - Company quality: 0-30 pts
    - Description quality: 0-30 pts
    - Relevance: 0-20 pts
    - Legitimacy: 0-20 pts
    """
    company_score = _score_company(job)

    # If company is blocklisted, return 0 immediately
    if company_score == 0:
        return 0

    desc_score = _score_description(job)
    relevance_score = _score_relevance(job)
    legitimacy_score = _score_legitimacy(job)

    total = company_score + desc_score + relevance_score + legitimacy_score
    return max(min(total, 100), 0)


def filter_quality_jobs(
    jobs: List[Dict[str, Any]],
    threshold: int = QUALITY_THRESHOLD,
) -> List[Dict[str, Any]]:
    """
    Score all jobs and filter out low-quality ones.
    Adds 'quality_score' field to each job.
    
    Args:
        jobs: List of normalized job dictionaries
        threshold: Minimum score to include (default from config)
        
    Returns:
        Filtered and scored list, sorted by score descending
    """
    scored_jobs = []
    filtered_count = 0

    for job in jobs:
        score = score_job(job)
        job["quality_score"] = score

        if score >= threshold:
            scored_jobs.append(job)
        else:
            filtered_count += 1
            logger.debug(
                f"Filtered out (score={score}): {job.get('title')} at {job.get('company')}"
            )

    # Sort by quality score descending
    scored_jobs.sort(key=lambda j: j["quality_score"], reverse=True)

    logger.info(
        f"Quality filter: {len(jobs)} total → {len(scored_jobs)} passed "
        f"(threshold={threshold}, filtered={filtered_count})"
    )
    return scored_jobs
