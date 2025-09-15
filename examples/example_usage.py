"""
Example usage of the Code Review Agent API.
"""

import requests
import time
import json
from typing import Optional


class CodeReviewClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
    
    def analyze_pr(self, repo_url: str, pr_number: int, github_token: Optional[str] = None) -> str:
        """Start PR analysis and return task ID."""
        url = f"{self.base_url}/analyze-pr"
        data = {
            "repo_url": repo_url,
            "pr_number": pr_number
        }
        if github_token:
            data["github_token"] = github_token
        
        response = requests.post(url, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result["task_id"]
    
    def get_status(self, task_id: str) -> dict:
        """Get task status."""
        url = f"{self.base_url}/status/{task_id}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    
    def get_results(self, task_id: str) -> dict:
        """Get task results."""
        url = f"{self.base_url}/results/{task_id}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    
    def wait_for_completion(self, task_id: str, timeout: int = 300) -> dict:
        """Wait for task completion and return results."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.get_status(task_id)
            
            if status["status"] == "completed":
                return self.get_results(task_id)
            elif status["status"] == "failed":
                raise Exception(f"Task failed: {status.get('error', 'Unknown error')}")
            
            print(f"Task {task_id} status: {status['status']}")
            time.sleep(5)
        
        raise TimeoutError(f"Task {task_id} did not complete within {timeout} seconds")


def main():
    """Example usage of the Code Review Agent."""
    
    # Initialize client
    client = CodeReviewClient()
    
    # Check API health
    try:
        response = requests.get("http://localhost:8000/health")
        health = response.json()
        print("🔍 API Health Check:")
        print(json.dumps(health, indent=2))
        print()
    except requests.exceptions.RequestException:
        print("❌ API is not available. Please start the server first.")
        return
    
    # Example PR analysis
    repo_url = "https://github.com/octocat/Hello-World"  # Public test repo
    pr_number = 1
    
    print(f"🚀 Starting analysis for {repo_url} PR #{pr_number}")
    
    try:
        # Start analysis
        task_id = client.analyze_pr(repo_url, pr_number)
        print(f"📋 Task started with ID: {task_id}")
        
        # Wait for completion
        print("⏳ Waiting for analysis to complete...")
        results = client.wait_for_completion(task_id)
        
        # Display results
        print("\n✅ Analysis completed!")
        print("📊 Results Summary:")
        
        if results.get("results"):
            summary = results["results"]["summary"]
            print(f"  • Total files analyzed: {summary['total_files']}")
            print(f"  • Total issues found: {summary['total_issues']}")
            print(f"  • Critical issues: {summary['critical_issues']}")
            print(f"  • Issues by type: {summary['issues_by_type']}")
            
            # Show some example issues
            files = results["results"]["files"]
            if files:
                print(f"\n🔍 Sample issues from {files[0]['name']}:")
                for issue in files[0]["issues"][:3]:  # Show first 3 issues
                    print(f"  • Line {issue['line']}: {issue['description']}")
                    print(f"    Suggestion: {issue['suggestion']}")
                    print(f"    Type: {issue['type']}, Severity: {issue['severity']}")
                    print()
        
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
