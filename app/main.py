from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.models import (
    AnalyzePRRequest, 
    TaskResponse, 
    TaskResultResponse, 
    TaskStatus
)
from app.tasks import analyze_pr_task
from app.celery_app import celery_app
from app.config import settings
import structlog
import redis
from typing import Optional

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Initialize FastAPI app
app = FastAPI(
    title="Code Review Agent API",
    description="AI-powered autonomous code review system for GitHub pull requests",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis client for caching
redis_client = redis.from_url(settings.redis_url)


def get_redis_client():
    """Dependency to get Redis client."""
    return redis_client


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Starting Code Review Agent API")
    
    # Test Redis connection (don't fail if Redis is unavailable)
    try:
        redis_client.ping()
        logger.info("Redis connection established")
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}")
        logger.warning("Application will start without Redis - some features may be limited")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown."""
    logger.info("Shutting down Code Review Agent API")


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "message": "Code Review Agent API",
        "status": "healthy",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check."""
    health_status = {"api": "healthy"}
    
    # Check Redis (don't fail the health check if Redis is down)
    try:
        redis_client.ping()
        health_status["redis"] = "healthy"
    except Exception as e:
        health_status["redis"] = f"unhealthy: {str(e)[:100]}"
    
    # Check Celery (don't fail the health check if Celery is down)
    try:
        # Get active tasks count
        inspect = celery_app.control.inspect()
        active_tasks = inspect.active()
        health_status["celery"] = "healthy"
        health_status["active_tasks"] = len(active_tasks) if active_tasks else 0
    except Exception as e:
        health_status["celery"] = f"unhealthy: {str(e)[:100]}"
    
    return health_status


@app.get("/ping")
async def ping():
    """Simple ping endpoint for basic health checks."""
    return {"status": "ok", "message": "Service is running"}


@app.post("/analyze-pr", response_model=TaskResponse)
async def analyze_pr(
    request: AnalyzePRRequest,
    redis_client: redis.Redis = Depends(get_redis_client)
):
    """
    Start asynchronous analysis of a GitHub pull request.
    
    Args:
        request: PR analysis request with repo URL and PR number
        
    Returns:
        Task response with task ID for status tracking
    """
    try:
        logger.info(
            "Received PR analysis request",
            repo_url=str(request.repo_url),
            pr_number=request.pr_number
        )
        
        # Check cache first ### CHANGE THIS #### - Add your caching logic
        cache_key = f"pr_analysis:{str(request.repo_url)}:{request.pr_number}"
        cached_result = redis_client.get(cache_key)
        
        if cached_result:
            logger.info("Returning cached result")
            import json
            cached_data = json.loads(cached_result)
            return TaskResponse(
                task_id=cached_data.get("task_id", "cached"),
                status=TaskStatus.COMPLETED,
                message="Results retrieved from cache"
            )
        
        # Start async task
        task = analyze_pr_task.delay(
            repo_url=str(request.repo_url),
            pr_number=request.pr_number,
            github_token=request.github_token
        )
        
        logger.info(f"Started analysis task {task.id}")
        
        return TaskResponse(
            task_id=task.id,
            status=TaskStatus.PENDING,
            message="Analysis task started"
        )
        
    except Exception as e:
        logger.error(f"Failed to start PR analysis: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start analysis: {str(e)}"
        )


@app.get("/status/{task_id}", response_model=TaskResultResponse)
async def get_task_status(task_id: str):
    """
    Get the status of an analysis task.
    
    Args:
        task_id: The task ID returned from analyze-pr endpoint
        
    Returns:
        Task status and basic information
    """
    try:
        # Get task result
        task_result = celery_app.AsyncResult(task_id)
        
        if task_result.state == "PENDING":
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.PENDING,
                results=None
            )
        elif task_result.state == "PROCESSING":
            meta = task_result.info or {}
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.PROCESSING,
                results=None
            )
        elif task_result.state == "SUCCESS":
            result_data = task_result.result
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                results=result_data.get("results") if result_data else None,
                created_at=result_data.get("created_at") if result_data else None,
                completed_at=result_data.get("completed_at") if result_data else None
            )
        elif task_result.state == "FAILURE":
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(task_result.info),
                results=None
            )
        else:
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.PENDING,
                results=None
            )
        
        return response
        
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get task status: {str(e)}"
        )


@app.get("/results/{task_id}", response_model=TaskResultResponse)
async def get_task_results(
    task_id: str,
    redis_client: redis.Redis = Depends(get_redis_client)
):
    """
    Get the detailed results of a completed analysis task.
    
    Args:
        task_id: The task ID returned from analyze-pr endpoint
        
    Returns:
        Complete task results including analysis data
    """
    try:
        # Get task result
        task_result = celery_app.AsyncResult(task_id)
        
        if task_result.state == "SUCCESS":
            result_data = task_result.result
            
            # Cache successful results ### CHANGE THIS #### - Modify cache duration
            if result_data:
                cache_key = f"task_result:{task_id}"
                import json
                redis_client.setex(
                    cache_key,
                    3600,  # Cache for 1 hour
                    json.dumps(result_data)
                )
            
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                results=result_data.get("results") if result_data else None,
                created_at=result_data.get("created_at") if result_data else None,
                completed_at=result_data.get("completed_at") if result_data else None
            )
        elif task_result.state == "FAILURE":
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(task_result.info),
                results=None
            )
        elif task_result.state == "PROCESSING":
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.PROCESSING,
                results=None
            )
        else:
            response = TaskResultResponse(
                task_id=task_id,
                status=TaskStatus.PENDING,
                results=None
            )
        
        return response
        
    except Exception as e:
        logger.error(f"Failed to get task results: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get task results: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    import os
    
    # Use PORT environment variable for Render
    port = int(os.getenv("PORT", settings.api_port))
    host = os.getenv("HOST", settings.api_host)
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=False  # Disable reload in production
    )
