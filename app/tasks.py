from celery import current_task
from app.celery_app import celery_app
from app.github_client import GitHubClient
from app.agent.code_review_agent import CodeReviewAgent
from app.models import TaskStatus, AnalysisResults
import structlog
from datetime import datetime
import traceback

logger = structlog.get_logger()


@celery_app.task(bind=True)
def analyze_pr_task(self, repo_url: str, pr_number: int, github_token: str = None):
    """
    Celery task to analyze a pull request.
    
    Args:
        repo_url: GitHub repository URL
        pr_number: Pull request number
        github_token: Optional GitHub token for API access
    
    Returns:
        Dict with analysis results
    """
    task_id = self.request.id
    logger.info(f"Starting PR analysis task {task_id}", repo_url=repo_url, pr_number=pr_number)
    
    try:
        # Update task status
        self.update_state(
            state=TaskStatus.PROCESSING,
            meta={
                "message": "Initializing analysis...",
                "created_at": datetime.utcnow().isoformat()
            }
        )
        
        # Initialize GitHub client
        github_client = GitHubClient(token=github_token)
        
        # Update status
        self.update_state(
            state=TaskStatus.PROCESSING,
            meta={
                "message": "Fetching PR context from GitHub...",
                "progress": 20
            }
        )
        
        # Get PR context
        pr_context = github_client.analyze_pr_context(repo_url, pr_number)
        
        # Update status
        self.update_state(
            state=TaskStatus.PROCESSING,
            meta={
                "message": "Running AI code analysis...",
                "progress": 50
            }
        )
        
        # Initialize and run code review agent
        agent = CodeReviewAgent()
        results = agent.analyze_pr(pr_context)
        
        # Update status
        self.update_state(
            state=TaskStatus.PROCESSING,
            meta={
                "message": "Finalizing results...",
                "progress": 90
            }
        )
        
        # Prepare final response
        response_data = {
            "task_id": task_id,
            "status": TaskStatus.COMPLETED,
            "results": results.dict(),
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": datetime.utcnow().isoformat()
        }
        
        logger.info(f"PR analysis completed for task {task_id}")
        return response_data
        
    except Exception as exc:
        logger.error(f"PR analysis failed for task {task_id}: {exc}")
        logger.error(traceback.format_exc())
        
        # Update task with failure
        self.update_state(
            state=TaskStatus.FAILED,
            meta={
                "error": str(exc),
                "traceback": traceback.format_exc(),
                "created_at": datetime.utcnow().isoformat(),
                "failed_at": datetime.utcnow().isoformat()
            }
        )
        
        raise exc


@celery_app.task
def cleanup_old_results():
    """Periodic task to clean up old task results."""
    # This would typically clean up old results from Redis/database
    # For now, we rely on Celery's result_expires setting
    logger.info("Cleanup task executed")
    return "Cleanup completed"
