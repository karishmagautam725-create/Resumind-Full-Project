from rest_framework.test import APITestCase
from rest_framework import status
from apps.users.models import User
from apps.resumes.models import Resume
from apps.jobs.models import JobDescription
from django.urls import reverse
from apps.analysis.models import ResumeAnalysis
from unittest.mock import patch
class AnalysisAPIViewTestCase(APITestCase):
    def setUp(self):
        self.user=User.objects.create_user(
            email="john@example.com",
            password="Password123",
            full_name="John Doe"
        )
        self.other_user=User.objects.create_user(
            email="otheruser@example.com",
            password="StrongPassword123",
            full_name="Other User",
        )

        self.resume = Resume.objects.create(
            user=self.user,
            title="This is the backend title",
            file_size=100,
            extracted_text="Django Postgres Python",
            status="completed"

        )
        self.other_resume = Resume.objects.create(
            user=self.other_user,
            title="Other Resume",
            file_size=120,
            extracted_text="Java Spring Boot",
            status="completed"
        )
        self.job=JobDescription.objects.create(
            user=self.user,
            title="Backend Developer",
            job_description="Looking for Django REST Framework developer"
        )
        self.other_job = JobDescription.objects.create(
            user=self.other_user,
            title="Frontend Developer",
            company_name="Example Corp",
            job_description="Looking for a frontend developer",
        )
        self.analysis = ResumeAnalysis.objects.create(
            resume=self.resume,
            job_description=self.job,
            ats_score=80,
            match_score=85,
        )
        self.other_analysis=ResumeAnalysis.objects.create(
            resume=self.other_resume,
            job_description=self.other_job,
            ats_score=70,
            match_score=65,
        )
        self.url=reverse("analysis-list")

    def test_list_requires_authentication(self):
        response=self.client.get(self.url)
        self.assertEqual(response.status_code,status.HTTP_403_FORBIDDEN)

    def test_list_returns_only_current_user_analyses(self):
        self.client.force_authenticate(user=self.user)

        response=self.client.get(self.url)

        self.assertEqual(response.status_code,status.HTTP_200_OK)
        self.assertEqual(response.data["count"],1)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["resume_title"],self.resume.title)
        self.assertEqual(response.data["results"][0]["job_description_title"], self.job.title)

    def test_detail_returns_analysis_for_the_owner(self):
        self.client.force_authenticate(user=self.user)
        response=self.client.get(reverse("analysis-detail", args=[self.analysis.id]))
        self.assertEqual(response.status_code,status.HTTP_200_OK)
        self.assertEqual(response.data["id"],self.analysis.id)
        self.assertEqual(response.data["resume_title"],self.resume.title)
        self.assertEqual(response.data["job_description_title"],self.job.title)
        self.assertEqual(response.data["ats_score"],self.analysis.ats_score)
        self.assertEqual(response.data["match_score"],self.analysis.match_score)

    def test_detail_returns_not_found_for_another_users_analysis(self):
        self.client.force_authenticate(user=self.user)
        response=self.client.get(reverse("analysis-detail", args=[self.other_analysis.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_requires_authentication(self):
            response = self.client.post (
                self.url,
                {
                    "resume_id":self.resume.id,
                     "job_id": self.job.id
                },
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch("apps.analysis.views.process_analysis.delay")
    def test_analyze_success_when_authenticated(self,mock_delay):
        self.client.force_authenticate(user=self.user)
        initial_count = ResumeAnalysis.objects.count()
        url=reverse("analyze")
        response = self.client.post(
                        url,
                        {
                            "resume_id":self.resume.id,
                             "job_id": self.job.id
                        },
                        format="json",
                    )
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        self.assertEqual(
            response.data["message"],
            "Analysis started successfully."
        )
    
        self.assertEqual(response.data["status"], "processing")
    
        self.assertIn("analysis_id", response.data)
    
        self.assertEqual(ResumeAnalysis.objects.count(), initial_count+1)
    
        analysis = ResumeAnalysis.objects.get(
            id=response.data["analysis_id"]
        )
    
        self.assertEqual(analysis.resume, self.resume)
        self.assertEqual(analysis.job_description, self.job)
        self.assertEqual(analysis.status, "processing")
        mock_delay.assert_called_once_with(analysis.id)
    def test_analyze_resume_with_invalid_resume_id(self):
         self.client.force_authenticate(user=self.user)
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":4,
               "job_id": self.job.id,
         },
               format="json"
         )
         self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
         self.assertEqual(response.data["error"], "Resume not found.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)

    def test_analyze_resume_with_invalid_job_id(self):
         self.client.force_authenticate(user=self.user)
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":self.resume.id,
               "job_id":6,
         },
               format="json"
         )
         self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
         self.assertEqual(response.data["error"], "Job Description not found.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)
    def test_analyze_resume_with_another_users_resume(self):
         self.client.force_authenticate(user=self.user)
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":self.other_resume.id,
               "job_id":self.other_job.id,
         },
               format="json"
         )
         self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
         self.assertEqual(response.data["error"], "Resume not found.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)

    def test_analyze_resume_with_another_users_job(self):
         self.client.force_authenticate(user=self.user)
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":self.resume.id,
               "job_id":self.other_job.id,
         },
               format="json"
         )
         self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
         self.assertEqual(response.data["error"], "Job Description not found.")
        #  self.assertEqual(response.data["error"], "Resume not found.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)

    @patch("apps.analysis.views.process_analysis.delay")
    def test_analyze_resume_when_resume_is_processing(self,mock_delay):
         self.client.force_authenticate(user=self.user)
         self.resume.status = "processing"
         self.resume.save(update_fields=["status"])
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":self.resume.id,
               "job_id":self.job.id,
         },
               format="json"
         )
         self.assertEqual(response.status_code,status.HTTP_400_BAD_REQUEST)
         self.assertEqual(response.data["error"],"Resume is still processing.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)
         mock_delay.assert_not_called()
    @patch("apps.analysis.views.process_analysis.delay")
    def test_analyze_resume_when_resume_is_failed(self,mock_delay):
         self.client.force_authenticate(user=self.user)
         self.resume.status = "failed"
         self.resume.save(update_fields=["status"])
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":self.resume.id,
               "job_id":self.job.id,
         },
               format="json"
         )
         self.assertEqual(response.status_code,status.HTTP_400_BAD_REQUEST)
         self.assertEqual(response.data["error"],"Resume is still processing.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)
         mock_delay.assert_not_called()
    def test_analyze_resume_with_missing_resume_id(self):
         self.client.force_authenticate(user=self.user)
         url=reverse("analyze")
         response=self.client.post(url,{
               "job_id":self.job.id,
         },
               format="json"
         )
         self.assertEqual(response.status_code,status.HTTP_404_NOT_FOUND)
         self.assertEqual(response.data["error"],"Resume not found.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)

    def test_analyze_resume_with_missing_job_id(self):
         self.client.force_authenticate(user=self.user)
         url=reverse("analyze")
         response=self.client.post(url,{
              "resume_id":self.resume.id,
              
         },
               format="json"
         )
         self.assertEqual(response.status_code,status.HTTP_404_NOT_FOUND)
         self.assertEqual(response.data["error"],"Job Description not found.")
         self.assertEqual(ResumeAnalysis.objects.count(), 2)


    def test_analysis_list_returns_empty_when_user_has_no_analyses(self):
         user_without_analysis = User.objects.create_user(
        email="empty@example.com",
        password="Password123",
        full_name="Empty User"
    )
         self.client.force_authenticate(user=user_without_analysis)
         response=self.client.get(self.url)
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"], 0)
         self.assertEqual(response.data["results"], [])

    def test_search_resume_with_title(self):
         self.client.force_authenticate(user=self.user)
         response=self.client.get(self.url,{"search":"This is the backend title"})
         print(response.data)
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"],1)
         self.assertEqual(len(response.data["results"]),1)
         for resume in response.data["results"]:
              self.assertEqual(resume["resume_title"],"This is the backend title")

    def test_search_job_with_title(self):
         self.client.force_authenticate(user=self.user)
         response=self.client.get(self.url,{"search":"Backend Developer"})
        #  print(response.data)
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"],1)
         self.assertEqual(len(response.data["results"]),1)
         for job in response.data["results"]:
              self.assertEqual(job["job_description_title"],"Backend Developer")

    def test_search_with_no_matches(self):
         self.client.force_authenticate(user=self.user)
         response=self.client.get(self.url,{"search":"Frontend"})
        #  print(response.data)
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"],0)
         self.assertEqual(len(response.data["results"]),0)

    def test_filter_by_ats_score(self):
         self.client.force_authenticate(user=self.user)
         response=self.client.get(self.url,{"ats_score": "80"})
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"],1)
         self.assertEqual(len(response.data["results"]),1)
         for resume in response.data["results"]:
              self.assertEqual(resume["ats_score"],80)

    def test_filter_by_match_score(self):
         self.client.force_authenticate(user=self.user)
         response=self.client.get(self.url,{"match_score": "85"})
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"],1)
         self.assertEqual(len(response.data["results"]),1)
         for resume in response.data["results"]:
              self.assertEqual(resume["match_score"],85)

    def test_combined_filtering(self):
         self.client.force_authenticate(user=self.user)
         
         response=self.client.get(self.url,{"match_score": "85","ats_score": "80"})
         self.assertEqual(response.status_code,status.HTTP_200_OK)
         self.assertEqual(response.data["count"],1)
         results = response.data["results"]
         self.assertEqual(len(results), 1)
         self.assertEqual(results[0]["match_score"], 85)
         self.assertEqual(results[0]["ats_score"], 80)

    def test_order_by_ats_score(self):
         self.client.force_authenticate(user=self.user)
         ResumeAnalysis.objects.create(
        resume=self.resume,
        job_description=self.job,
        ats_score=60,
        match_score=65
    )

         ResumeAnalysis.objects.create(
        resume=self.resume,
        job_description=self.job,
        ats_score=95,
        match_score=90
    )
         response=self.client.get(self.url,{"ordering": "ats_score"})
         self.assertEqual(response.status_code, status.HTTP_200_OK)

         results = response.data["results"]

         self.assertEqual(len(results), 3)

         scores = [item["ats_score"] for item in results]

         self.assertEqual(scores, [60, 80, 95])


    def test_analysis_pagination(self):
          self.client.force_authenticate(user=self.user)
          for i in range(25):
            ResumeAnalysis.objects.create(
        resume=self.resume,
        job_description=self.job,
        ats_score=95,
        match_score=90
    )
        
        
          response=self.client.get(self.url)
          
          self.assertEqual(response.status_code,status.HTTP_200_OK)
          self.assertEqual(response.data["count"],26)
          self.assertEqual(len(response.data["results"]),10)
          self.assertIsNotNone(response.data["next"])
          
    def test_analysis_invalid_page(self):
         self.client.force_authenticate(user=self.user)
     
         response = self.client.get(
             self.url,
             {"page": 999}
         )
     
         self.assertEqual(
             response.status_code,
             status.HTTP_404_NOT_FOUND
         )

    def test_analysis_pagination_user_isolation(self):
             self.client.force_authenticate(user=self.user)
         
             # Create 15 additional analyses for the current user.
             for i in range(15):
                 ResumeAnalysis.objects.create(
                     resume=self.resume,
                     job_description=self.job,
                     ats_score=80,
                     match_score=85
                 )
         
             response = self.client.get(self.url)
         
             self.assertEqual(
                 response.status_code,
                 status.HTTP_200_OK
             )
         
             # self.user has 16 analyses in total:
             # 1 from setUp + 15 created above.
             self.assertEqual(response.data["count"], 16)
         
             # Default page size is 10.
             self.assertEqual(len(response.data["results"]), 10)
         
             # Verify every returned analysis belongs to self.user.
             for analysis in response.data["results"]:
                 self.assertEqual(
                     analysis["resume_title"],
                     self.resume.title
                 )
         
             # Other user's analysis must not be included.
             self.assertNotEqual(response.data["count"], 17)
         

