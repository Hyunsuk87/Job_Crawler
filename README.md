# 🔍 Python JobCrawler

A small Python command-line script that searches job postings from the Arbeitnow job-board API and the German Federal Employment Agency's Jobsuche API, applies shared filters, and writes matching results to a PDF report.

## ✨ Features

- 📥 Fetches up to a configured number of pages from both supported sources.
- ⚡ Runs the source fetchers concurrently.
- 🎯 Filters postings by age, remote status, location, excluded internship/thesis terms, seniority text, and a search keyword.
- 🧹 Removes duplicate postings by non-empty URL and sorts the combined results by creation timestamp, newest first.
- 📄 Creates a PDF report with each job's title, remote/on-site label, company, location, post date, up to five tags, and application URL.

## 📁 Project structure

- 🚀 `main.py` — Configures the two fetchers and search criteria, runs the search, reports the match count, and saves a PDF under the current user's `Downloads` directory when results exist.
- 🌐 `fetchers.py` — Implements the shared filtering and retrieval behavior, the Arbeitnow and Bundesagentur API fetchers, and concurrent aggregation/deduplication.
- 🧩 `models.py` — Defines the `Job` data class and its formatted `post_date` property.
- 🖨️ `reporter.py` — Builds and writes the PDF report using ReportLab.

## 🛠️ Requirements and installation

Requires Python 3, `requests`, and `reportlab`. The remaining imports used by the project (`abc`, `concurrent.futures`, `datetime`, `os`, `pathlib`, and `typing`) are from Python's standard library. No dependency versions are pinned.

Install the external packages in your environment:

```bash
python -m pip install requests reportlab
```

Place the four Python files in the same directory. The script imports `fetchers`, `reporter`, and `models` as sibling modules.

## ▶️ Usage

Run from the project directory:

```bash
python main.py
```

The current settings in `main.py` search for `simulation`, use a seven-day age limit for each fetcher, request up to three pages per source, and leave level and location filters empty with remote-only disabled. Edit these values in `main.py` to change the search. The fetcher methods also accept these settings programmatically.

## 📊 Output

If matches are found, the program writes a PDF named like `Simulation_Jobs_YYYYMMDD.pdf` to `~/Downloads` (the date is the local run date). The report title is `Weekly Tech Job Report` and includes the total match count and one entry per result. If there are no matches, no PDF is generated. Progress, error, and result messages are printed to the console.

## ⚠️ Notes and limitations

- 🌍 The program depends on the two remote APIs being reachable and returning data in the expected formats. Requests use a 10-second timeout; API status or request/processing failures stop that source's current fetch loop.
- 📅 The Bundesagentur request sets its published-since parameter to seven days independently of the `days_limit` used by the shared timestamp filter.
- 🚫 The default exclusion terms target internships, student roles, and theses; they are checked against the title and tags. The level filter is also checked against title and tags, while the keyword filter checks title, tags, and description. Location matching is a case-insensitive substring check, with Munich/München treated as aliases.
- 🔗 Deduplication uses exact, non-empty URLs. Jobs without a URL are omitted from the aggregated results.
- 🧪 This project contains no command-line argument parser, persistent storage, or automated tests. API schemas, credentials/access policies, and rate limits can change; confirm the providers' current terms and API behavior before relying on unattended runs.
