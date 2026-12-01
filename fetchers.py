import requests
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import List, Optional
from models import Job
from concurrent.futures import ThreadPoolExecutor


class BaseJobFetcher(ABC):
    """
    Abstract base class for integrating job-site APIs.
    Inherit from and implement this class to add APIs such as StepStone or LinkedIn later.
    """

    def __init__(self, days_limit: int = 7):
        self.time_limit_ts = (datetime.now() - timedelta(days=days_limit)).timestamp()

    @abstractmethod
    def fetch_raw_jobs(self, max_pages: int = 3) -> List[Job]:
        """Call the API according to each site's specification, then convert the results to a list of Job objects"""
        pass

    def search(
        self,
        keyword: str = "",
        level: str = "",
        location: str = "",
        remote_only: bool = False,
        max_pages: int = 3,
        exclude_keywords: tuple = (
            "intern", "internship", "praktikum", "praktikant",
            "abschlussarbeit", "masterarbeit", "bachelorarbeit", "thesis", "werkstudent"
        )
    ) -> List[Job]:
        """Check fetched job data against consistent filtering rules"""
        all_jobs = self.fetch_raw_jobs(max_pages=max_pages)
        filtered_jobs = []

        loc_targets = [location.lower()] if location else []
        if "munich" in location.lower():
            loc_targets.append("münchen")
        elif "münchen" in location.lower():
            loc_targets.append("munich")

        for job in all_jobs:
            if job.created_at < self.time_limit_ts:
                continue

            if remote_only and not job.remote:
                continue

            if loc_targets and not any(t in job.location.lower() for t in loc_targets):
                continue

            header_text = f"{job.title} {' '.join(job.tags)}".lower()
            if any(bad in header_text for bad in exclude_keywords):
                continue

            if level and (level.lower() not in header_text):
                continue

            search_pool = f"{header_text} {job.description}".lower()
            if keyword and (keyword.lower() not in search_pool):
                continue

            filtered_jobs.append(job)

        return filtered_jobs


class ArbeitnowJobFetcher(BaseJobFetcher):
    """Implementation of the Arbeitnow job-site API"""
    BASE_URL = "https://www.arbeitnow.com/api/job-board-api"

    def fetch_raw_jobs(self, max_pages: int = 3) -> List[Job]:
        raw_list = []
        print(f"🔄 [Arbeitnow] Fetching recent job postings (up to {max_pages} pages)...")

        for page in range(1, max_pages + 1):
            try:
                res = requests.get(f"{self.BASE_URL}?page={page}", timeout=10)
                if res.status_code != 200:
                    break

                data = res.json().get("data", [])
                if not data:
                    break

                for item in data:
                    raw_list.append(
                        Job(
                            title=item.get("title", ""),
                            company_name=item.get("company_name", ""),
                            location=item.get("location", ""),
                            url=item.get("url", ""),
                            created_at=item.get("created_at", 0),
                            remote=item.get("remote", False),
                            tags=item.get("tags", []),
                            description=item.get("description", "")
                        )
                    )
            except Exception as e:
                print(f"⚠️ [Arbeitnow] Failed to request page {page}: {e}")
                break

        print(f"📦 [Arbeitnow] Retrieved {len(raw_list)} raw job postings in total.")
        return raw_list


class BundesagenturJobFetcher(BaseJobFetcher):
    """
    Implementation of the German Federal Employment Agency (Bundesagentur für Arbeit) Jobsuche API integration
    - Provides one of the largest job listings in Germany (over 1 million postings)
    - Supports free requests using a publicly available X-API-Key header
    """
    BASE_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
    HEADERS = {
        "X-API-Key": "jobboerse-jobsuche",
        "Accept": "application/json"
    }

    def fetch_raw_jobs(self, max_pages: int = 3) -> List[Job]:
        raw_list = []
        page_size = 50  # Maximum number of results to fetch per request
        print(f"🔄 [Bundesagentur] Fetching recent job postings (up to {max_pages} pages)...")

        for page in range(1, max_pages + 1):
            params = {
                "page": page,
                "size": page_size,
                "angebotsart" : 1,
                "veroeffentlichtseit": 7  # Postings published within the last 7 days
            }

            try:
                res = requests.get(
                    self.BASE_URL,
                    headers=self.HEADERS,
                    params=params,
                    timeout=10
                )

                if res.status_code != 200:
                    print(f"⚠️ [Bundesagentur] HTTP error: {res.status_code}")
                    break

                data = res.json()
                items = data.get("ergebnisliste") or data.get("stellenangebote", [])
                if not items:
                    break

                for item in items:
                    # 1. Extract location (city) information
                    locations = item.get("stellenlokationen", [])
                    city = "Germany"
                    if locations:
                        city = locations[0].get("adresse", {}).get("ort", "Germany")

                    # 2. Convert date (YYYY-MM-DD) to a Unix timestamp
                    pub_date_str = item.get("aktuelleVeroeffentlichungsdatum") or item.get("eintrittsdatum") or ""
                    created_at_ts = 0
                    if pub_date_str:
                        try:
                            # Parse in YYYY-MM-DD format (e.g., 2026-03-28)
                            created_at_ts = int(datetime.strptime(pub_date_str, "%Y-%m-%d").timestamp())
                        except ValueError:
                            created_at_ts = int(datetime.now().timestamp())

                    # 3. Construct the unique detail-page URL (based on the reference number)
                    ref_nr = item.get("referenznummer", "") or item.get("refnr", "")
                    job_url = (
                        f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{ref_nr}"
                        if ref_nr else "https://www.arbeitsagentur.de/jobsuche/"
                    )

                    # 4. Check whether remote work is possible
                    is_remote = bool(item.get("homeofficemoeglich", False))

                    # 5. Combine job title/tags
                    tags = []
                    beruf = item.get("beruf")
                    if beruf:
                        tags.append(beruf)

                    title = item.get("stellenangebotsTitel") or item.get("titel", "")
                    company = item.get("firma") or item.get("arbeitgeber", "Unspecified")
                    desc = item.get("stellenangebotsBeschreibung") or item.get("beruf", "")


                    raw_list.append(
                        Job(
                            title=title,
                            company_name=company,
                            location=city,
                            url=job_url,
                            created_at=created_at_ts,
                            remote=is_remote,
                            tags=tags,
                            description=desc
                        )
                    )

            except Exception as e:
                print(f"⚠️ [Bundesagentur] Failed to request page {page}: {e}")
                break

        print(f"📦 [Bundesagentur] Retrieved {len(raw_list)} raw job postings in total.")
        return raw_list



class MultiJobFetcher:
    """
    Unified fetcher that groups multiple JobFetchers and runs them concurrently
    """
    def __init__(self, fetchers: List[BaseJobFetcher]):
        self.fetchers = fetchers

    def search(
        self,
        keyword: str = "",
        level: str = "",
        location: str = "",
        remote_only: bool = False,
        max_pages: int = 3,
        exclude_keywords: tuple = (
            "intern", "internship", "praktikum", "praktikant",
            "abschlussarbeit", "masterarbeit", "bachelorarbeit", "thesis", "werkstudent"
        )
    ) -> List[Job]:
        """
        Runs the search() method of all registered fetchers concurrently
        Combines the results, removes duplicates, and returns them.
        """
        all_jobs = []

        # 1. Run search() concurrently for all fetchers
        with ThreadPoolExecutor(max_workers=len(self.fetchers)) as executor:
            futures = [
                executor.submit(
                    f.search,
                    keyword=keyword,
                    level=level,
                    location=location,
                    remote_only=remote_only,
                    max_pages=max_pages,
                    exclude_keywords=exclude_keywords
                )
                for f in self.fetchers
            ]

            for future in futures:
                try:
                    jobs = future.result()
                    all_jobs.extend(jobs)
                except Exception as e:
                    print(f"⚠️ Error while fetching: {e}")

        # 2. Remove duplicates by URL and sort newest first
        unique_jobs = []
        seen_urls = set()
        for job in all_jobs:
            if job.url and job.url not in seen_urls:
                unique_jobs.append(job)
                seen_urls.add(job.url)

        unique_jobs.sort(key=lambda j: j.created_at, reverse=True)
        return unique_jobs