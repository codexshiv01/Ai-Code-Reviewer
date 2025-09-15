import pytest
from app.agent.tools import CodeAnalysisTool, DiffAnalysisTool
from app.agent.code_review_agent import CodeReviewAgent, CodeReviewState


class TestCodeAnalysisTool:
    
    def test_python_analysis(self):
        """Test Python code analysis."""
        tool = CodeAnalysisTool()
        
        code = '''
def test_function():
    x = eval("1+1")  # Security issue
    if x == None:    # Style issue
        print("Line is too long and exceeds the recommended 120 character limit which is a common style guideline")  # Long line
'''
        
        result = tool._run(code, "test.py")
        issues = result["issues"]
        
        # Should find security, style, and best practice issues
        issue_types = [issue["type"] for issue in issues]
        assert "security" in issue_types
        assert "style" in issue_types
        assert "best_practice" in issue_types
    
    def test_javascript_analysis(self):
        """Test JavaScript code analysis."""
        tool = CodeAnalysisTool()
        
        code = '''
var oldVar = "should use let or const";
console.log("debug statement");
'''
        
        result = tool._run(code, "test.js")
        issues = result["issues"]
        
        # Should find best practice and style issues
        issue_types = [issue["type"] for issue in issues]
        assert "best_practice" in issue_types
        assert "style" in issue_types


class TestDiffAnalysisTool:
    
    def test_diff_parsing(self):
        """Test parsing git diff."""
        tool = DiffAnalysisTool()
        
        diff = '''diff --git a/test.py b/test.py
index 1234567..abcdefg 100644
--- a/test.py
+++ b/test.py
@@ -1,3 +1,4 @@
 def hello():
+    print("new line")
     return "world"
-    # old comment'''
        
        result = tool._run(diff)
        changed_files = result["changed_files"]
        
        assert "test.py" in changed_files
        assert len(changed_files["test.py"]["added_lines"]) > 0
        assert len(changed_files["test.py"]["removed_lines"]) > 0


class TestCodeReviewAgent:
    
    def test_agent_initialization(self):
        """Test agent initialization."""
        agent = CodeReviewAgent()
        assert agent.code_analysis_tool is not None
        assert agent.diff_analysis_tool is not None
        assert agent.llm_type is not None
    
    def test_state_initialization(self):
        """Test state initialization."""
        state = CodeReviewState()
        assert state.pr_context == {}
        assert state.analysis_results == {}
        assert state.files_analyzed == []
        assert state.all_issues == []
        assert state.current_step == "start"
