from django.test import TestCase
from unittest.mock import patch
from types import SimpleNamespace
from celery.exceptions import Retry
from apps.users.models import User
from apps.resumes.models import Resume
from apps.jobs.models import JobDescription
from apps.analysis.models import ResumeAnalysis
from apps.analysis.tasks import process_analysis

class ProcessAnalysisTaskTestCases(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com",
            password="Password123",
            full_name="Test User"
        )
        self.resume = Resume.objects.create(
            user=self.user,
            title="Backend Developer Resume",
            file_size=100,
            extracted_text="Python Django PostgreSQL REST API",
            status="completed"
        )

        self.job = JobDescription.objects.create(
            user=self.user,
            title="Backend Developer",
            job_description="Looking for Python Django developer"
        )
        self.analysis = ResumeAnalysis.objects.create(
            resume=self.resume,
            job_description=self.job,
            status="processing"
        )
    @patch("apps.analysis.tasks.clear_dashboard_cache")
    @patch("apps.analysis.tasks.AIService")
    def test_process_analysis_success(self,mock_ai_service,mock_clear_cache):
        mock_ai_result=SimpleNamespace(
            ats_score=90,
            grammer_score=85,
            keyword_score=88,
            match_score=92,
            missing_keyword=["Docker", "Redis"],
            strengths=["Good Python knowledge"],
            weakness=["Limited deployment experience"],
            suggestion=["Learn Docker and Redis"]
        )
        mock_ai_instances=mock_ai_service.return_value
        mock_ai_instances.analyze_resume.return_value=mock_ai_result

        result=process_analysis.run(self.analysis.id)
        self.analysis.refresh_from_db()
        mock_ai_instances.analyze_resume.assert_called_once_with(
            self.resume.extracted_text,
            self.job.job_description
        )
        self.assertEqual(self.analysis.ats_score, 90)
        self.assertEqual(self.analysis.grammer_score, 85)
        self.assertEqual(self.analysis.keyword_score, 88)
        self.assertEqual(self.analysis.match_score, 92)
        self.assertEqual(
            self.analysis.missing_keyword,
            ["Docker", "Redis"]
        )

        self.assertEqual(
            self.analysis.strength,
            ["Good Python knowledge"]
        )

        self.assertEqual(
            self.analysis.weaknesses,
            ["Limited deployment experience"]
        )

        self.assertEqual(
            self.analysis.ai_suggestion,
            ["Learn Docker and Redis"]
        )

        # Assert: Status updated
        self.assertEqual(self.analysis.status, "completed")

        # Assert: Error message cleared
        self.assertEqual(self.analysis.error_message, "")

        # Assert: Dashboard cache cleared
        mock_clear_cache.assert_called_once_with(self.user)

    @patch("apps.analysis.tasks.clear_dashboard_cache")
    @patch("apps.analysis.tasks.AIService")
    def test_process_analysis_with_invalid_analysis_id(self,mock_ai_service,mock_clear_cache):
        invalid_analysis_id = 99999
        result=process_analysis.run(invalid_analysis_id)
        self.assertIsNone(result)
        mock_ai_service.assert_not_called()
        mock_clear_cache.assert_not_called()
    @patch("apps.analysis.tasks.clear_dashboard_cache")
    @patch("apps.analysis.tasks.AIService")
    def test_process_analysis_failure(self,mock_ai_service,mock_clear_cache):
        mock_ai_instance=mock_ai_service.return_value
        mock_ai_instance.analyze_resume.side_effect = Exception(
            "AI provider unavailable"
        )
        with patch.object(process_analysis.request,"retries",process_analysis.max_retries):
            with self.assertRaises(Exception):
                process_analysis.run(self.analysis.id)

        self.analysis.refresh_from_db()
        self.assertEqual(self.analysis.status,"failed")
        self.assertEqual(self.analysis.error_message,"Analysis failed. Please try again.")
        mock_ai_instance.analyze_resume.assert_called_once_with(
            self.resume.extracted_text,
            self.job.job_description
        )
        mock_clear_cache.assert_not_called()

    
    @patch("apps.analysis.tasks.AIService")
    def test_process_analysis_retry(self, mock_ai_service):

         # Arrange: Simulate AI provider failure
         mock_ai_instance = mock_ai_service.return_value
     
         mock_ai_instance.analyze_resume.side_effect = Exception(
             "AI provider unavailable"
         )
     
         # Act: Execute task and expect Celery retry
         with self.assertRaises(Retry):
             process_analysis.apply(
            args=(self.analysis.id,),
            throw=True
        )

     
         # Assert: AI service was called
         mock_ai_instance.analyze_resume.assert_called_once_with(
             self.resume.extracted_text,
             self.job.job_description
         )
     
         # Assert: Analysis is still processing
         self.analysis.refresh_from_db()
     
         self.assertEqual(self.analysis.status, "processing")




