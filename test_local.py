"""
Local test script for LinkedIn Jobs Agent.
Tests the full pipeline: fetch → deduplicate → score → email.
"""
import sys
import os
import logging

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger("test")


def test_single_search():
    """Test a single keyword search to verify API connectivity."""
    from lib.scraper import search_jobs
    
    logger.info("=" * 60)
    logger.info("TEST 1: Single keyword search")
    logger.info("=" * 60)
    
    jobs = search_jobs(
        field="software engineer",
        exp_level="entry_level",
        sort_by="day",
    )
    
    logger.info(f"Results: {len(jobs)} jobs found")
    if jobs:
        for i, job in enumerate(jobs[:3], 1):
            title = job.get("job_position") or job.get("title") or "N/A"
            company = job.get("company_name") or job.get("company") or "N/A"
            location = job.get("job_location") or job.get("location") or "N/A"
            logger.info(f"  {i}. {title} @ {company} — {location}")
    
    return jobs


def test_full_pipeline():
    """Test the full pipeline with all keywords."""
    from lib.scraper import fetch_all_jobs
    from lib.deduplicator import filter_new_jobs, mark_jobs_seen
    from lib.scorer import filter_quality_jobs
    from lib.emailer import send_report
    
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Full pipeline")
    logger.info("=" * 60)
    
    # Step 1: Fetch
    logger.info("\n📡 Fetching all jobs...")
    all_jobs = fetch_all_jobs()
    logger.info(f"   Total fetched: {len(all_jobs)}")
    
    if not all_jobs:
        logger.warning("   No jobs fetched. Check API key and connectivity.")
        return
    
    # Step 2: Deduplicate
    logger.info("\n🔄 Deduplicating...")
    new_jobs = filter_new_jobs(all_jobs)
    logger.info(f"   New jobs: {len(new_jobs)}")
    
    # Step 3: Score
    logger.info("\n⭐ Scoring quality...")
    quality_jobs = filter_quality_jobs(new_jobs)
    logger.info(f"   Quality jobs: {len(quality_jobs)}")
    
    if quality_jobs:
        logger.info("\n📋 Top 5 jobs:")
        for i, job in enumerate(quality_jobs[:5], 1):
            logger.info(
                f"  {i}. [{job['quality_score']}pts] {job['title']} "
                f"@ {job['company']} — {job['location']}"
                f"{' 🏠' if job.get('is_remote') else ''}"
            )
    
    # Step 4: Send email
    logger.info("\n📧 Sending email report...")
    success = send_report(quality_jobs)
    
    if success:
        logger.info("✅ Email sent successfully!")
    else:
        logger.error("❌ Email failed to send")
    
    # Step 5: Mark seen
    logger.info("\n💾 Marking jobs as seen...")
    mark_jobs_seen(all_jobs)
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ Full pipeline test complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="LinkedIn Jobs Agent - Local Test")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run only a single search test (no email)",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run the full pipeline including email (default)",
    )
    args = parser.parse_args()
    
    if args.quick:
        test_single_search()
    else:
        test_full_pipeline()
