"""
Job deduplication using JSON file storage.
Tracks previously seen job IDs to avoid sending duplicate alerts.
Uses /tmp on Vercel (ephemeral but persists within same instance).
"""
import json
import os
import time
import logging
from typing import List, Dict, Any, Set

logger = logging.getLogger(__name__)

# On Vercel, /tmp is the writable directory
# Locally, use the project directory
SEEN_JOBS_FILE = os.path.join(
    "/tmp" if os.path.exists("/tmp") else os.path.dirname(os.path.dirname(__file__)),
    "seen_jobs.json",
)

# How long to remember seen jobs (7 days in seconds)
TTL_SECONDS = 7 * 24 * 60 * 60


def _load_seen_jobs() -> Dict[str, float]:
    """Load previously seen job IDs with their timestamps."""
    try:
        if os.path.exists(SEEN_JOBS_FILE):
            with open(SEEN_JOBS_FILE, "r") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except (json.JSONDecodeError, IOError) as e:
        logger.warning(f"Could not load seen jobs file: {e}")
    return {}


def _save_seen_jobs(seen: Dict[str, float]) -> None:
    """Save seen job IDs with timestamps to file."""
    try:
        with open(SEEN_JOBS_FILE, "w") as f:
            json.dump(seen, f, indent=2)
        logger.info(f"Saved {len(seen)} seen job IDs to {SEEN_JOBS_FILE}")
    except IOError as e:
        logger.error(f"Could not save seen jobs file: {e}")


def _purge_old_entries(seen: Dict[str, float]) -> Dict[str, float]:
    """Remove entries older than TTL_SECONDS."""
    now = time.time()
    purged = {
        job_id: ts
        for job_id, ts in seen.items()
        if (now - ts) < TTL_SECONDS
    }
    removed = len(seen) - len(purged)
    if removed > 0:
        logger.info(f"Purged {removed} expired job IDs (older than 7 days)")
    return purged


def filter_new_jobs(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Filter out jobs that have been seen before.
    
    Args:
        jobs: List of normalized job dictionaries
        
    Returns:
        List of jobs not previously seen
    """
    seen = _load_seen_jobs()
    seen = _purge_old_entries(seen)

    new_jobs = []
    for job in jobs:
        job_id = str(job.get("job_id", ""))
        if job_id and job_id not in seen:
            new_jobs.append(job)

    logger.info(
        f"Deduplication: {len(jobs)} total → {len(new_jobs)} new "
        f"({len(jobs) - len(new_jobs)} duplicates removed)"
    )
    return new_jobs


def mark_jobs_seen(jobs: List[Dict[str, Any]]) -> None:
    """
    Mark jobs as seen so they won't appear in future runs.
    
    Args:
        jobs: List of normalized job dictionaries to mark as seen
    """
    seen = _load_seen_jobs()
    seen = _purge_old_entries(seen)

    now = time.time()
    for job in jobs:
        job_id = str(job.get("job_id", ""))
        if job_id:
            seen[job_id] = now

    _save_seen_jobs(seen)
