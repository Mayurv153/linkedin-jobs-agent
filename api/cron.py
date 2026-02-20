"""
Vercel Serverless Cron Handler.
GET /api/cron — Full pipeline: fetch → deduplicate → score → email.
"""
import json
import logging
import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from http.server import BaseHTTPRequestHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cron")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Handle cron trigger."""
        from lib.config import CRON_SECRET
        from lib.scraper import fetch_all_jobs
        from lib.deduplicator import filter_new_jobs, mark_jobs_seen
        from lib.scorer import filter_quality_jobs
        from lib.emailer import send_report

        # ── Verify cron secret (optional, for security) ──
        auth_header = self.headers.get("Authorization", "")
        if CRON_SECRET and f"Bearer {CRON_SECRET}" != auth_header:
            # Also check query param for manual testing
            from urllib.parse import urlparse, parse_qs
            query = parse_qs(urlparse(self.path).query)
            secret_param = query.get("secret", [""])[0]
            if secret_param != CRON_SECRET:
                logger.warning("Unauthorized cron request")
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Unauthorized"}).encode())
                return

        try:
            logger.info("=" * 60)
            logger.info("🚀 LinkedIn Jobs Agent — Starting daily run")
            logger.info("=" * 60)

            # Step 1: Fetch all jobs
            logger.info("\n📡 Step 1: Fetching jobs from LinkedIn via ScrapingDog...")
            all_jobs = fetch_all_jobs()
            logger.info(f"   Fetched {len(all_jobs)} total jobs")

            if not all_jobs:
                logger.info("   No jobs found from API. Sending empty report.")
                send_report([])
                self._respond(200, {
                    "status": "success",
                    "message": "No jobs found from API",
                    "jobs_fetched": 0,
                })
                return

            # Step 2: Deduplicate
            logger.info("\n🔄 Step 2: Deduplicating against previous runs...")
            new_jobs = filter_new_jobs(all_jobs)
            logger.info(f"   {len(new_jobs)} new jobs after deduplication")

            # Step 3: Score quality
            logger.info("\n⭐ Step 3: Scoring job quality...")
            quality_jobs = filter_quality_jobs(new_jobs)
            logger.info(f"   {len(quality_jobs)} jobs passed quality filter")

            # Step 4: Send email
            logger.info("\n📧 Step 4: Sending email report...")
            email_sent = send_report(quality_jobs)

            # Step 5: Mark jobs as seen (only after successful email)
            if email_sent:
                logger.info("\n💾 Step 5: Marking jobs as seen...")
                mark_jobs_seen(all_jobs)  # Mark ALL fetched jobs, not just quality ones

            logger.info("\n" + "=" * 60)
            logger.info("✅ Daily run complete!")
            logger.info("=" * 60)

            self._respond(200, {
                "status": "success",
                "jobs_fetched": len(all_jobs),
                "jobs_new": len(new_jobs),
                "jobs_quality": len(quality_jobs),
                "email_sent": email_sent,
            })

        except Exception as e:
            logger.error(f"❌ Pipeline error: {e}", exc_info=True)
            self._respond(500, {
                "status": "error",
                "error": str(e),
            })

    def _respond(self, status_code: int, data: dict):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())
