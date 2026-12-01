from datetime import datetime
from pathlib import Path

from fetchers import ArbeitnowJobFetcher, BundesagenturJobFetcher, MultiJobFetcher
from reporter import JobReportPDF

if __name__ == "__main__":
    # 1. Select the site fetchers to use (replace this section to add other sites later)
    multi_fetcher = MultiJobFetcher([ArbeitnowJobFetcher(days_limit=7),
                BundesagenturJobFetcher(days_limit=7)
                ])

    # 2. Define search-condition variables (declaring them here allows reuse below)
    keyword = "simulation"
    level = ""
    location = ""
    remote_only = False
    max_pages = 3

    matched_jobs = multi_fetcher.search(
        keyword=keyword,
        level=level,
        location=location,
        remote_only=remote_only,
        max_pages=max_pages
    )

    print(f"\n🎯 Search results: found {len(matched_jobs)} job postings in total.")

    # 3. Generate and save the PDF report
    if matched_jobs:
        save_dir = Path.home() / "Downloads"
        # Use "All" as a fallback when keyword is empty
        prefix = keyword.capitalize() if keyword else "All"
        pdf_filename = f"{prefix}_Jobs_{datetime.now().strftime('%Y%m%d')}.pdf"
        pdf_path = str(save_dir / pdf_filename)

        pdf_reporter = JobReportPDF(output_path=pdf_path)
        pdf_reporter.generate(matched_jobs)

