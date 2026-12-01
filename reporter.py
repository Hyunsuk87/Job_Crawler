import os
from datetime import datetime
from typing import List

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib import colors

from models import Job


class JobReportPDF:
    """Class that outputs collected Job objects as a clean PDF document"""

    def __init__(self, output_path: str):
        self.output_path = output_path
        self._ensure_dir_exists()

    def _ensure_dir_exists(self):
        dir_name = os.path.dirname(self.output_path)
        if dir_name and not os.path.exists(dir_name):
            os.makedirs(dir_name)

    def generate(self, jobs: List[Job]):
        if not jobs:
            print("⚠️ No job postings to save; skipping PDF generation.")
            return

        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=A4,
            rightMargin=30, leftMargin=30,
            topMargin=30, bottomMargin=30
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            name="TitleStyle", parent=styles["Heading1"],
            fontSize=16, leading=20, textColor=colors.HexColor("#1A365D")
        )
        job_title_style = ParagraphStyle(
            name="JobTitle", parent=styles["Heading2"],
            fontSize=11, leading=14, textColor=colors.HexColor("#2B6CB0")
        )
        meta_style = ParagraphStyle(
            name="Meta", parent=styles["Normal"],
            fontSize=8, leading=11, textColor=colors.HexColor("#4A5568")
        )
        link_style = ParagraphStyle(
            name="Link", parent=styles["Normal"],
            fontSize=8, leading=11, textColor=colors.HexColor("#3182CE")
        )

        elements = []
        today_str = datetime.now().strftime("%Y-%m-%d")
        elements.append(Paragraph(f"Weekly Tech Job Report ({today_str})", title_style))
        elements.append(Paragraph(f"Total Matches: {len(jobs)}", meta_style))
        elements.append(Spacer(1, 15))

        for idx, job in enumerate(jobs, start=1):
            remote_tag = "[Remote]" if job.remote else "[On-site/Hybrid]"
            title_text = f"{idx}. {job.title} {remote_tag}"
            meta_text = f"<b>Company:</b> {job.company_name} | <b>Location:</b> {job.location} | <b>Posted:</b> {job.post_date}"
            tags_text = f"<b>Tags:</b> {', '.join(job.tags[:5])}"
            link_text = f'<b>Apply Link:</b> <a href="{job.url}"><font color="blue">{job.url}</font></a>'

            elements.append(Paragraph(title_text, job_title_style))
            elements.append(Spacer(1, 2))
            elements.append(Paragraph(meta_text, meta_style))
            elements.append(Paragraph(tags_text, meta_style))
            elements.append(Paragraph(link_text, link_style))
            elements.append(Spacer(1, 6))
            elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey, spaceBefore=4, spaceAfter=8))

        doc.build(elements)
        print(f"✅ PDF saved successfully!")
        print(f"📁 File location: {os.path.abspath(self.output_path)}")