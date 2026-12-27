from apps.analysis.models import ResumeAnalysis
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume
from apps.users.models import User
from django.test import TestCase

class TestModels(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(
            email="john@example.com",
            password="Password123",
            full_name="John Doe"
        )
        self.resume = Resume.objects.create(
            user=self.user,
            title="This is the backend title",
            file_size=100,
            extracted_text="Django Postgres Python"

        )
        self.job=JobDescription.objects.create(
            user=self.user,
            title="Backend Developer",
            job_description="Looking for Django REST Framework developer"
        )
    def test_create_analysis(self):
       
        
        analysis=ResumeAnalysis.objects.create(resume=self.resume,
            job_description=self.job,
            ats_score=80,
            match_score=85,
            )
        self.assertIsNotNone(analysis.id)
        self.assertEqual(ResumeAnalysis.objects.count(), 1)
        self.assertEqual(analysis.resume, self.resume)
        self.assertEqual(analysis.job_description, self.job)
        self.assertEqual(analysis.status, "completed")
    def test_analysis_default_values(self):
        analysis=ResumeAnalysis.objects.create(resume=self.resume,
            job_description=self.job,
            
            )

        self.assertEqual(analysis.ats_score,0)
        self.assertEqual(analysis.grammer_score,0)
        self.assertEqual(analysis.keyword_score,0)
        self.assertEqual(analysis.match_score,0)
        self.assertEqual(analysis.missing_keyword,[])
        self.assertEqual(analysis.strength,[])
        self.assertEqual(analysis.weaknesses,[])
        self.assertEqual(analysis.ai_suggestion,[])
        self.assertEqual(analysis.error_message,"")
        self.assertEqual(analysis.processing_time,None)