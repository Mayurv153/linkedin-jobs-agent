"""
ScrapingDog LinkedIn Jobs API client.
Fetches job listings for configured keywords and filters.
"""
import requests
import time
import logging
from typing import List, Dict, Any, Optional

from lib.config import (
    SCRAPINGDOG_API_KEY,
    SCRAPINGDOG_JOBS_URL,
    SEARCH_KEYWORDS,
    GEOID_INDIA,
    EXPERIENCE_LEVELS,
    SORT_BY,
    JOB_TYPES,
)

logger = logging.getLogger(__name__)


def search_jobs(
    field: str,
    geoid: str = GEOID_INDIA,
    exp_level: str = "entry_level",
    sort_by: str = SORT_BY,
    job_type: str = "full_time",
    page: int = 1,
) -> List[Dict[str, Any]]:
    """
    Search LinkedIn jobs via ScrapingDog API.
    
    Args:
        field: Job title / keyword to search
        geoid: LinkedIn location ID (default: India)
        exp_level: Experience level filter
        sort_by: Date filter (day/week/month)
        job_type: Employment type filter
        page: Page number (starts at 1)
    
    Returns:
        List of job dictionaries from API response
    """
    params = {
        "api_key": SCRAPINGDOG_API_KEY,
        "field": field,
        "geoid": geoid,
        "page": str(page),
        "sort_by": sort_by,
        "job_type": job_type,
        "exp_level": exp_level,
    }

    try:
        logger.info(f"Searching: '{field}' | exp={exp_level} | page={page}")
        response = requests.get(SCRAPINGDOG_JOBS_URL, params=params, timeout=30)

        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                logger.info(f"  → Found {len(data)} jobs")
                return data
            elif isinstance(data, dict):
                # Some responses wrap in a dict
                jobs = data.get("jobs", data.get("data", []))
                if isinstance(jobs, list):
                    logger.info(f"  → Found {len(jobs)} jobs")
                    return jobs
                return [data] if data else []
            return []
        else:
            logger.warning(
                f"  → API returned status {response.status_code}: {response.text[:200]}"
            )
            return []

    except requests.exceptions.Timeout:
        logger.error(f"  → Timeout searching '{field}'")
        return []
    except requests.exceptions.RequestException as e:
        logger.error(f"  → Request error for '{field}': {e}")
        return []
    except ValueError as e:
        logger.error(f"  → JSON decode error for '{field}': {e}")
        return []


def normalize_job(raw_job: Dict[str, Any], search_keyword: str) -> Optional[Dict[str, Any]]:
    """
    Normalize a raw API job result into a standard format.
    """
    # The API may return different field names - handle gracefully
    job_title = (
        raw_job.get("job_position")
        or raw_job.get("job_title")
        or raw_job.get("title")
        or ""
    )
    company = (
        raw_job.get("company_name")
        or raw_job.get("company")
        or ""
    )
    location = (
        raw_job.get("job_location")
        or raw_job.get("location")
        or "Not specified"
    )
    posting_time = (
        raw_job.get("job_posting_time")
        or raw_job.get("posted_time")
        or raw_job.get("posting_date")
        or ""
    )
    job_link = (
        raw_job.get("job_link")
        or raw_job.get("job_apply_link")
        or raw_job.get("link")
        or raw_job.get("url")
        or ""
    )
    description = (
        raw_job.get("job_description")
        or raw_job.get("description")
        or ""
    )
    seniority = (
        raw_job.get("Seniority_level")
        or raw_job.get("seniority_level")
        or ""
    )
    employment_type = (
        raw_job.get("Employment_type")
        or raw_job.get("employment_type")
        or ""
    )
    job_function = (
        raw_job.get("Job_function")
        or raw_job.get("job_function")
        or ""
    )
    industries = (
        raw_job.get("Industries")
        or raw_job.get("industries")
        or ""
    )

    if not job_title or not company:
        return None

    # Generate a unique ID from the job link or title+company
    job_id = job_link or f"{job_title}|{company}|{location}"
    # Extract numeric ID from LinkedIn URL if possible
    if "jobs/view/" in job_link:
        try:
            job_id = job_link.split("jobs/view/")[1].split("?")[0].split("/")[0]
        except (IndexError, AttributeError):
            pass

    # Detect if remote-friendly
    location_lower = location.lower()
    is_remote = any(
        kw in location_lower
        for kw in ["remote", "hybrid", "work from home", "wfh"]
    )
    if not is_remote and description:
        desc_lower = description.lower()
        is_remote = any(
            kw in desc_lower
            for kw in ["remote", "hybrid", "work from home", "wfh"]
        )

    return {
        "job_id": job_id,
        "title": job_title.strip(),
        "company": company.strip(),
        "location": location.strip(),
        "is_remote": is_remote,
        "posting_time": posting_time.strip(),
        "job_link": job_link.strip(),
        "description": description.strip(),
        "seniority": seniority.strip(),
        "employment_type": employment_type.strip(),
        "job_function": job_function.strip(),
        "industries": industries.strip(),
        "search_keyword": search_keyword,
    }


def fetch_all_jobs() -> List[Dict[str, Any]]:
    """
    Fetch jobs for all configured keywords and experience levels.
    Returns deduplicated list of normalized job dictionaries.
    """
    all_jobs: List[Dict[str, Any]] = []
    seen_ids: set = set()

    for keyword in SEARCH_KEYWORDS:
        for exp_level in EXPERIENCE_LEVELS:
            for job_type in JOB_TYPES:
                raw_jobs = search_jobs(
                    field=keyword,
                    exp_level=exp_level,
                    job_type=job_type,
                )

                for raw_job in raw_jobs:
                    normalized = normalize_job(raw_job, keyword)
                    if normalized and normalized["job_id"] not in seen_ids:
                        seen_ids.add(normalized["job_id"])
                        all_jobs.append(normalized)

                # Small delay to be respectful to the API
                time.sleep(0.5)

    logger.info(f"Total unique jobs fetched: {len(all_jobs)}")
    return all_jobs
