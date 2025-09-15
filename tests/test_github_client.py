import pytest
from unittest.mock import patch, MagicMock
from app.github_client import GitHubClient


class TestGitHubClient:
    
    def test_parse_repo_url_valid(self):
        """Test parsing valid GitHub repo URLs."""
        client = GitHubClient()
        
        # Test various valid formats
        test_cases = [
            ("https://github.com/user/repo", ("user", "repo")),
            ("https://github.com/user/repo.git", ("user", "repo")),
            ("https://github.com/user/repo/", ("user", "repo")),
        ]
        
        for url, expected in test_cases:
            result = client.parse_repo_url(url)
            assert result == expected
    
    def test_parse_repo_url_invalid(self):
        """Test parsing invalid GitHub repo URLs."""
        client = GitHubClient()
        
        invalid_urls = [
            "https://gitlab.com/user/repo",
            "not-a-url",
            "https://github.com/user",
            "https://github.com/",
        ]
        
        for url in invalid_urls:
            with pytest.raises(ValueError):
                client.parse_repo_url(url)
    
    @patch('app.github_client.requests.get')
    def test_get_pr_info(self, mock_get):
        """Test getting PR information."""
        # Mock response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "title": "Test PR",
            "body": "Test description",
            "user": {"login": "testuser"}
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        result = client.get_pr_info("user", "repo", 123)
        
        assert result["title"] == "Test PR"
        assert result["user"]["login"] == "testuser"
        mock_get.assert_called_once()
    
    @patch('app.github_client.requests.get')
    def test_get_pr_files(self, mock_get):
        """Test getting PR files."""
        # Mock response
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {
                "filename": "test.py",
                "status": "modified",
                "additions": 10,
                "deletions": 5
            }
        ]
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        client = GitHubClient()
        result = client.get_pr_files("user", "repo", 123)
        
        assert len(result) == 1
        assert result[0]["filename"] == "test.py"
        mock_get.assert_called_once()
