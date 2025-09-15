from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Dict, Any
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class IssueType(str, Enum):
    STYLE = "style"
    BUG = "bug"
    PERFORMANCE = "performance"
    BEST_PRACTICE = "best_practice"
    SECURITY = "security"


class AnalyzePRRequest(BaseModel):
    repo_url: HttpUrl
    pr_number: int
    github_token: Optional[str] = None


class CodeIssue(BaseModel):
    type: IssueType
    line: int
    description: str
    suggestion: str
    severity: str = "medium"  # low, medium, high, critical


class FileAnalysis(BaseModel):
    name: str
    issues: List[CodeIssue]


class AnalysisSummary(BaseModel):
    total_files: int
    total_issues: int
    critical_issues: int
    issues_by_type: Dict[str, int]


class AnalysisResults(BaseModel):
    files: List[FileAnalysis]
    summary: AnalysisSummary


class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    message: Optional[str] = None


class TaskResultResponse(BaseModel):
    task_id: str
    status: TaskStatus
    results: Optional[AnalysisResults] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
