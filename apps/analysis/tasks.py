from celery import shared_task
from apps.analysis.models import ResumeAnalysis
import logging
# from rest_framework.response import Response
# from services.ats_service import analyze_resume
from core.cache import clear_dashboard_cache
from apps.ai.services import AIService
# from apps.ai.rag.retriever import retrieve_resume_context
logger = logging.getLogger("apps")
@shared_task(bind=True,autoretry_for=(Exception,),retry_backoff=True,retry_kwargs={"max_retries": 3})
def process_analysis(self,analysis_id):
    logger.info(f"Resume analysis started for analysis {analysis_id}")
    try:
        report = ResumeAnalysis.objects.select_related(
            "resume", "job_description"
        ).get(id=analysis_id)
    except ResumeAnalysis.DoesNotExist:
        logger.warning(f"Analysis {analysis_id} not found.")
        return
    # analysis_result=analyze_resume(resume.extracted_text,job.job_description)
    try:
        # ai=AIService()
    #     documents=retrieve_resume_context(
    #            resume_id=resume.id,
    #            user_id=resume.user_id,
    #            query=job.job_description,
    #     )
    #     if not documents:
    #             raise ValueError(f"No RAG context found for resume {resume.id}. " "Check whether the resume was indexed."
    # )
        # context="\n \n".join(document.page_content for document in documents)
        # logger.info(f"Retrieved %s chunks for resume %s"," {len(documents)} chunks" f"for resume {resume.id}")
        ai=AIService()
        analysis_result = ai.analyze_resume(
            report.resume.extracted_text,
            report.job_description.job_description,

            # resume_context=context,
            # job_description=job.job_description,
        )

        report.ats_score = analysis_result.ats_score
        report.grammer_score = analysis_result.grammer_score
        report.keyword_score = analysis_result.keyword_score
        report.match_score = analysis_result.match_score
        report.missing_keyword = analysis_result.missing_keyword
        report.strength = analysis_result.strengths
        report.weaknesses = analysis_result.weakness
        report.ai_suggestion = analysis_result.suggestion
        report.status = "completed"
        report.error_message = ""
        report.save()

        clear_dashboard_cache(report.resume.user)

        logger.info(
            f"Dashboard cache cleared for user {report.resume.user.id}."
        )

        logger.info(
            f"Analysis completed successfully. Report ID: {report.id}"
        )

        return report.id

    except Exception as e:

        logger.exception(f"Analysis failed for analysis {analysis_id}: {e}")
        if self.request.retries >= self.max_retries:
            report.status = "failed"
            report.error_message = "Analysis failed. Please try again."
            report.save(update_fields=["status", "error_message", "updated_at"])

        raise
