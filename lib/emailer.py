"""
Gmail HTML email builder and sender.
Sends a premium dark-themed job report email via Gmail SMTP.
"""
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Dict, Any
from datetime import datetime

from lib.config import (
    GMAIL_ADDRESS,
    GMAIL_APP_PASSWORD,
    RECIPIENT_EMAIL,
    JOB_CATEGORIES,
)

logger = logging.getLogger(__name__)


def _categorize_jobs(jobs: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Group jobs by category based on title and search keyword."""
    categorized: Dict[str, List[Dict[str, Any]]] = {}
    uncategorized: List[Dict[str, Any]] = []

    for job in jobs:
        title_lower = job.get("title", "").lower()
        keyword_lower = job.get("search_keyword", "").lower()
        combined = f"{title_lower} {keyword_lower}"
        placed = False

        for category, keywords in JOB_CATEGORIES.items():
            if any(kw in combined for kw in keywords):
                if category not in categorized:
                    categorized[category] = []
                categorized[category].append(job)
                placed = True
                break

        if not placed:
            uncategorized.append(job)

    if uncategorized:
        categorized["🔧 Other Roles"] = uncategorized

    return categorized


def _get_quality_badge(score: int) -> str:
    """Return an HTML badge based on quality score."""
    if score >= 75:
        return '<span style="background:linear-gradient(135deg,#f59e0b,#ef4444);color:#fff;padding:3px 10px;border-radius:12px;font-size:11px;font-weight:700;">🔥 TOP PICK</span>'
    elif score >= 55:
        return '<span style="background:linear-gradient(135deg,#3b82f6,#8b5cf6);color:#fff;padding:3px 10px;border-radius:12px;font-size:11px;font-weight:700;">⚡ GOOD</span>'
    else:
        return '<span style="background:#374151;color:#9ca3af;padding:3px 10px;border-radius:12px;font-size:11px;font-weight:700;">📋 NEW</span>'


def _truncate_description(desc: str, max_words: int = 60) -> str:
    """Truncate description to max_words."""
    if not desc:
        return "No description available"
    words = desc.split()
    if len(words) <= max_words:
        return desc
    return " ".join(words[:max_words]) + "..."


def _build_job_card(job: Dict[str, Any]) -> str:
    """Build HTML for a single job card."""
    title = job.get("title", "Unknown")
    company = job.get("company", "Unknown")
    location = job.get("location", "Not specified")
    is_remote = job.get("is_remote", False)
    posting_time = job.get("posting_time", "")
    job_link = job.get("job_link", "#")
    description = job.get("description", "")
    quality_score = job.get("quality_score", 0)
    seniority = job.get("seniority", "")
    employment_type = job.get("employment_type", "")

    badge = _get_quality_badge(quality_score)
    remote_badge = ' <span style="background:#059669;color:#fff;padding:2px 8px;border-radius:8px;font-size:10px;font-weight:600;">🏠 REMOTE</span>' if is_remote else ""
    desc_text = _truncate_description(description)

    meta_parts = []
    if seniority:
        meta_parts.append(seniority)
    if employment_type:
        meta_parts.append(employment_type)
    if posting_time:
        meta_parts.append(f"Posted: {posting_time}")
    meta_line = " · ".join(meta_parts) if meta_parts else ""

    return f"""
    <div style="background:#1e293b;border:1px solid #334155;border-radius:12px;padding:20px;margin-bottom:16px;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;">
            <div style="flex:1;">
                <h3 style="color:#f1f5f9;font-size:16px;margin:0 0 4px 0;font-weight:700;">{title}</h3>
                <p style="color:#60a5fa;font-size:14px;margin:0 0 6px 0;font-weight:600;">🏢 {company}</p>
            </div>
            <div>{badge}</div>
        </div>
        <p style="color:#94a3b8;font-size:13px;margin:0 0 8px 0;">
            📍 {location}{remote_badge}
        </p>
        {"<p style='color:#64748b;font-size:12px;margin:0 0 10px 0;'>" + meta_line + "</p>" if meta_line else ""}
        <p style="color:#cbd5e1;font-size:13px;line-height:1.5;margin:0 0 14px 0;">
            {desc_text}
        </p>
        <a href="{job_link}" target="_blank"
           style="display:inline-block;background:linear-gradient(135deg,#3b82f6,#8b5cf6);color:#fff;text-decoration:none;padding:8px 20px;border-radius:8px;font-size:13px;font-weight:600;">
            Apply Now →
        </a>
    </div>
    """


def build_email_html(jobs: List[Dict[str, Any]]) -> str:
    """Build the complete HTML email body."""
    now = datetime.now().strftime("%B %d, %Y")
    total_jobs = len(jobs)
    categorized = _categorize_jobs(jobs)

    # Stats
    remote_count = sum(1 for j in jobs if j.get("is_remote"))
    top_picks = sum(1 for j in jobs if j.get("quality_score", 0) >= 75)

    # Build category sections
    category_html = ""
    for category, cat_jobs in categorized.items():
        cards = "\n".join(_build_job_card(job) for job in cat_jobs)
        category_html += f"""
        <div style="margin-bottom:32px;">
            <h2 style="color:#f1f5f9;font-size:20px;margin:0 0 16px 0;padding-bottom:8px;border-bottom:2px solid #334155;">
                {category} <span style="color:#64748b;font-size:14px;font-weight:400;">({len(cat_jobs)} jobs)</span>
            </h2>
            {cards}
        </div>
        """

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin:0;padding:0;background:#0f172a;font-family:'Segoe UI',Roboto,Arial,sans-serif;">
        <div style="max-width:680px;margin:0 auto;padding:24px 16px;">
            
            <!-- Header -->
            <div style="text-align:center;padding:32px 20px;background:linear-gradient(135deg,#1e3a5f,#312e81);border-radius:16px;margin-bottom:24px;">
                <h1 style="color:#f1f5f9;font-size:28px;margin:0 0 8px 0;font-weight:800;">
                    🔍 LinkedIn Jobs Report
                </h1>
                <p style="color:#94a3b8;font-size:14px;margin:0;">
                    {now} · Your daily curated job digest
                </p>
            </div>

            <!-- Stats Bar -->
            <div style="display:flex;gap:12px;margin-bottom:24px;">
                <div style="flex:1;background:#1e293b;border-radius:12px;padding:16px;text-align:center;border:1px solid #334155;">
                    <div style="color:#3b82f6;font-size:28px;font-weight:800;">{total_jobs}</div>
                    <div style="color:#94a3b8;font-size:12px;margin-top:4px;">New Jobs</div>
                </div>
                <div style="flex:1;background:#1e293b;border-radius:12px;padding:16px;text-align:center;border:1px solid #334155;">
                    <div style="color:#8b5cf6;font-size:28px;font-weight:800;">{top_picks}</div>
                    <div style="color:#94a3b8;font-size:12px;margin-top:4px;">Top Picks</div>
                </div>
                <div style="flex:1;background:#1e293b;border-radius:12px;padding:16px;text-align:center;border:1px solid #334155;">
                    <div style="color:#059669;font-size:28px;font-weight:800;">{remote_count}</div>
                    <div style="color:#94a3b8;font-size:12px;margin-top:4px;">Remote</div>
                </div>
            </div>

            <!-- Job Listings -->
            {category_html}

            <!-- Footer -->
            <div style="text-align:center;padding:24px;color:#64748b;font-size:12px;border-top:1px solid #1e293b;margin-top:16px;">
                <p style="margin:0;">LinkedIn Jobs Agent · Automated daily report</p>
                <p style="margin:4px 0 0 0;">Filtering for fresher/entry-level roles in India</p>
            </div>
        </div>
    </body>
    </html>
    """
    return html


def build_no_jobs_email() -> str:
    """Build email HTML for when no new jobs are found."""
    now = datetime.now().strftime("%B %d, %Y")
    return f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8"></head>
    <body style="margin:0;padding:0;background:#0f172a;font-family:'Segoe UI',Roboto,Arial,sans-serif;">
        <div style="max-width:680px;margin:0 auto;padding:24px 16px;">
            <div style="text-align:center;padding:40px 20px;background:linear-gradient(135deg,#1e3a5f,#312e81);border-radius:16px;">
                <h1 style="color:#f1f5f9;font-size:28px;margin:0 0 8px 0;font-weight:800;">
                    🔍 LinkedIn Jobs Report
                </h1>
                <p style="color:#94a3b8;font-size:14px;margin:0 0 24px 0;">{now}</p>
                <div style="background:#1e293b;border-radius:12px;padding:32px;border:1px solid #334155;">
                    <p style="color:#f59e0b;font-size:40px;margin:0 0 12px 0;">📭</p>
                    <p style="color:#f1f5f9;font-size:18px;font-weight:600;margin:0 0 8px 0;">No New Jobs Today</p>
                    <p style="color:#94a3b8;font-size:14px;margin:0;">
                        All jobs found today were already in previous reports.<br>
                        Check back tomorrow for fresh listings!
                    </p>
                </div>
            </div>
        </div>
    </body>
    </html>
    """


def send_report(
    jobs: List[Dict[str, Any]],
    recipient: str = "",
) -> bool:
    """
    Send the job report email via Gmail SMTP.
    
    Args:
        jobs: List of scored job dictionaries
        recipient: Override recipient email (defaults to config)
        
    Returns:
        True if email sent successfully
    """
    recipient = recipient or RECIPIENT_EMAIL
    if not recipient:
        logger.error("No recipient email configured")
        return False

    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        logger.error("Gmail credentials not configured")
        return False

    # Build email
    msg = MIMEMultipart("alternative")
    now = datetime.now().strftime("%B %d, %Y")

    if jobs:
        msg["Subject"] = f"🔍 {len(jobs)} New Jobs Found — LinkedIn Report ({now})"
        html = build_email_html(jobs)
    else:
        msg["Subject"] = f"📭 No New Jobs Today — LinkedIn Report ({now})"
        html = build_no_jobs_email()

    msg["From"] = f"LinkedIn Jobs Agent <{GMAIL_ADDRESS}>"
    msg["To"] = recipient

    msg.attach(MIMEText(html, "html"))

    try:
        logger.info(f"Sending email to {recipient}...")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, recipient, msg.as_string())

        logger.info(f"✅ Email sent successfully to {recipient}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error("❌ Gmail authentication failed — check email/app password")
        return False
    except smtplib.SMTPException as e:
        logger.error(f"❌ SMTP error: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Unexpected error sending email: {e}")
        return False
