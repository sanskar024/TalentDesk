from django.core.management.base import BaseCommand
from recruitment.models import Candidate, Job, PolicyDocument

class Command(BaseCommand):
    help = "Create sample TalentDesk jobs, candidates, and a policy document."
    def handle(self, *args, **options):
        job_data = [
            {"title": "Agentic AI Engineer", "department": "Engineering", "location": "Remote · India"},
            {"title": "Product Designer", "department": "Design", "location": "Gurugram, India"},
            {"title": "Full Stack Developer", "department": "Engineering", "location": "Bengaluru, India"},
        ]
        jobs = {d["title"]: Job.objects.get_or_create(title=d["title"], defaults=d)[0] for d in job_data}
        candidate_data = [
            ("Aanya Sharma", "aanya.sharma@example.com", "Agentic AI Engineer", "New Delhi", "Interview", "Referral", 15, "Agentic AI Engineer"),
            ("Rohan Mehta", "rohan.mehta@example.com", "Full Stack Developer", "Bengaluru", "Screening", "LinkedIn", 30, "Full Stack Developer"),
            ("Ishita Rao", "ishita.rao@example.com", "Product Designer", "Gurugram", "Applied", "Careers page", 60, "Product Designer"),
            ("Kabir Singh", "kabir.singh@example.com", "Agentic AI Engineer", "Noida", "Offer", "Referral", 7, "Agentic AI Engineer"),
            ("Meera Nair", "meera.nair@example.com", "Full Stack Developer", "Pune", "Interview", "Job board", 45, "Full Stack Developer"),
            ("Arjun Kapoor", "arjun.kapoor@example.com", "Agentic AI Engineer", "Jaipur", "Applied", "LinkedIn", 0, "Agentic AI Engineer"),
        ]
        for name, email, role, location, stage, source, notice, job in candidate_data:
            Candidate.objects.get_or_create(email=email, defaults={"name":name,"role":role,"location":location,"stage":stage,"source":source,"notice_period_days":notice,"job":jobs[job]})
        PolicyDocument.objects.get_or_create(name="People policy · sample", defaults={"extracted_text": "Annual leave: Employees receive 20 days of paid annual leave per year. Leave requests should be submitted to a manager at least five working days in advance. Hiring process: Interview feedback should be documented within two working days. Candidate personal data must only be accessed by authorized recruiting staff. Candidates may request deletion of their personal data by contacting the recruiting team."})
        self.stdout.write(self.style.SUCCESS("Demo workspace data is ready."))
