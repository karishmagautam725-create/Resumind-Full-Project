from django.test import TestCase
from apps.users.models import User
from apps.resumes.models import Resume
from apps.jobs.models import JobDescription
from django.urls import reverse
from apps.analysis.models import ResumeAnalysis
from services.dashboard_services import get_dashboard_data

class DashboardServicesTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com",
            password="Password123",
            full_name="Test User"
        )
        self.other_user=User.objects.create_user(
            email="otheruser@example.com",
            password="StrongPassword123",
            full_name="Other User",
        )
        self.resume = Resume.objects.create(
            user=self.user,
            title="Backend Developer Resume",
            file_size=100,
            extracted_text="Python Django PostgreSQL REST API",
            status="completed"
        )
        self.job=JobDescription.objects.create(
            user=self.user,
            title="Backend Developer",
            job_description="Looking for Django REST Framework developer"
        )
        self.analysis = ResumeAnalysis.objects.create(
            resume=self.resume,
            job_description=self.job,
            ats_score=80,
            match_score=85,
        )

    def test_dashboard_correct_data(self):
        resume=Resume.objects.create(
            user=self.user,
            title="Frontend Developer Resume",
            file_size=100,
            extracted_text="Node PSQL",
            status="completed"
        )
        job=JobDescription.objects.create(
            user=self.user,
            title="Front Developer",
            job_description="Looking for FrontEnd developer"
        )
        analysis = ResumeAnalysis.objects.create(
            resume=resume,
            job_description=job,
            ats_score=90,
            match_score=55,
        )
        data=get_dashboard_data(user=self.user)
        self.assertEqual(data["total_resumes"],2)
        self.assertEqual(data["total_job_description"],2)
        self.assertEqual(data["average_ats_score"],85)
        self.assertEqual(data["highest_ats_score"],90)
        self.assertEqual(data["total_analysis_report"],2)

    def test_dashboard_return_zero_if_no_data(self):
        
        data=get_dashboard_data(user=self.other_user)
        self.assertEqual(data["total_resumes"],0)
        self.assertEqual(data["total_job_description"],0)
        self.assertEqual(data["average_ats_score"],0)
        self.assertEqual(data["highest_ats_score"],0)
        self.assertEqual(data["total_analysis_report"],0)

    