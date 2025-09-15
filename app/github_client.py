import requests
from typing import Dict, List, Optional, Tuple
import re
from app.config import settings
import structlog

logger = structlog.get_logger()


class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.github_token
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "CodeReviewAgent/1.0"
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
    
    def parse_repo_url(self, repo_url: str) -> Tuple[str, str]:
        """Parse GitHub repo URL to extract owner and repo name."""
        pattern = r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$"
        match = re.match(pattern, repo_url)
        if not match:
            raise ValueError(f"Invalid GitHub repo URL: {repo_url}")
        return match.groups()
    
    def get_pr_info(self, owner: str, repo: str, pr_number: int) -> Dict:
        """Get pull request information."""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()
    
    def get_pr_files(self, owner: str, repo: str, pr_number: int) -> List[Dict]:
        """Get list of files changed in the pull request."""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/files"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()
    
    def get_file_content(self, owner: str, repo: str, path: str, ref: str) -> str:
        """Get file content at specific commit."""
        url = f"{self.base_url}/repos/{owner}/{repo}/contents/{path}"
        params = {"ref": ref}
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        
        content_data = response.json()
        if content_data.get("encoding") == "base64":
            import base64
            return base64.b64decode(content_data["content"]).decode("utf-8")
        return content_data.get("content", "")
    
    def get_pr_diff(self, owner: str, repo: str, pr_number: int) -> str:
        """Get the diff for the pull request."""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}"
        headers = {**self.headers, "Accept": "application/vnd.github.v3.diff"}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.text
    
    def analyze_pr_context(self, repo_url: str, pr_number: int) -> Dict:
        """Analyze PR context and return structured data."""
        try:
            owner, repo = self.parse_repo_url(repo_url)
            
            # Get PR info
            pr_info = self.get_pr_info(owner, repo, pr_number)
            
            # Get changed files
            files = self.get_pr_files(owner, repo, pr_number)
            
            # Get diff
            diff = self.get_pr_diff(owner, repo, pr_number)
            
            # Process files
            file_contents = {}
            for file_info in files:
                if file_info["status"] in ["added", "modified"]:
                    try:
                        content = self.get_file_content(
                            owner, repo, file_info["filename"], pr_info["head"]["sha"]
                        )
                        file_contents[file_info["filename"]] = {
                            "content": content,
                            "status": file_info["status"],
                            "additions": file_info.get("additions", 0),
                            "deletions": file_info.get("deletions", 0),
                            "changes": file_info.get("changes", 0)
                        }
                    except Exception as e:
                        logger.warning(f"Failed to get content for {file_info['filename']}: {e}")
                        continue
            
            return {
                "pr_info": {
                    "title": pr_info["title"],
                    "description": pr_info.get("body", ""),
                    "author": pr_info["user"]["login"],
                    "base_branch": pr_info["base"]["ref"],
                    "head_branch": pr_info["head"]["ref"]
                },
                "files": file_contents,
                "diff": diff,
                "stats": {
                    "total_files": len(files),
                    "additions": sum(f.get("additions", 0) for f in files),
                    "deletions": sum(f.get("deletions", 0) for f in files)
                }
            }
        except Exception as e:
            logger.error(f"Failed to analyze PR context: {e}")
            raise
