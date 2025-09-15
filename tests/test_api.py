import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.models import TaskStatus

client = TestClient(app)


def test_root_endpoint():
    """Test the root health check endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Code Review Agent API"
    assert data["status"] == "healthy"


def test_health_endpoint():
    """Test the detailed health check endpoint."""
    with patch('app.main.redis_client') as mock_redis:
        mock_redis.ping.return_value = True
        
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["api"] == "healthy"


@patch('app.main.analyze_pr_task')
@patch('app.main.redis_client')
def test_analyze_pr_endpoint(mock_redis, mock_task):
    """Test the analyze PR endpoint."""
    # Setup mocks
    mock_redis.get.return_value = None
    mock_task.delay.return_value = MagicMock(id="test-task-id")
    
    # Test data
    test_data = {
        "repo_url": "https://github.com/test/repo",
        "pr_number": 123
    }
    
    response = client.post("/analyze-pr", json=test_data)
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "test-task-id"
    assert data["status"] == "pending"


@patch('app.main.celery_app')
def test_status_endpoint(mock_celery):
    """Test the task status endpoint."""
    # Mock task result
    mock_result = MagicMock()
    mock_result.state = "SUCCESS"
    mock_result.result = {
        "task_id": "test-task-id",
        "status": "completed",
        "results": {
            "files": [],
            "summary": {
                "total_files": 1,
                "total_issues": 0,
                "critical_issues": 0,
                "issues_by_type": {}
            }
        }
    }
    mock_celery.AsyncResult.return_value = mock_result
    
    response = client.get("/status/test-task-id")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "test-task-id"
    assert data["status"] == "completed"


def test_invalid_repo_url():
    """Test analyze PR with invalid repo URL."""
    test_data = {
        "repo_url": "invalid-url",
        "pr_number": 123
    }
    
    response = client.post("/analyze-pr", json=test_data)
    assert response.status_code == 422  # Validation error
