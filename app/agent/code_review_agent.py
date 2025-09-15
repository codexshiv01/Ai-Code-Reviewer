from typing import Dict, Any, List
import json
import structlog
from app.config import settings
from app.agent.tools import CodeAnalysisTool, DiffAnalysisTool
from app.models import CodeIssue, FileAnalysis, AnalysisSummary, AnalysisResults

# Simple OpenAI/Ollama client imports
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

logger = structlog.get_logger()


class CodeReviewState:
    def __init__(self):
        self.pr_context: Dict[str, Any] = {}
        self.analysis_results: Dict[str, Any] = {}
        self.files_analyzed: List[str] = []
        self.all_issues: List[Dict] = []
        self.current_step: str = "start"


class CodeReviewAgent:
    def __init__(self):
        self.code_analysis_tool = CodeAnalysisTool()
        self.diff_analysis_tool = DiffAnalysisTool()
        
        # Initialize LLM client
        if settings.openai_api_key and OPENAI_AVAILABLE:
            self.llm_client = OpenAI(api_key=settings.openai_api_key)
            self.llm_type = "openai"
        elif OLLAMA_AVAILABLE:
            self.llm_client = None  # Will use ollama directly
            self.llm_type = "ollama"
        else:
            logger.warning("No LLM client available, using static analysis only")
            self.llm_client = None
            self.llm_type = "none"
    
    def _get_ai_insights(self, context: str) -> Dict[str, Any]:
        """Get AI insights using available LLM."""
        if self.llm_type == "openai":
            try:
                response = self.llm_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": """You are a senior code reviewer. Analyze the pull request and provide additional insights.
                        Focus on:
                        1. Overall code quality
                        2. Architecture concerns
                        3. Missing tests or documentation
                        4. Security implications
                        5. Performance considerations
                        
                        Provide your response as a JSON object with 'insights' and 'recommendations' keys."""},
                        {"role": "user", "content": context}
                    ],
                    temperature=0.1,
                    max_tokens=1000
                )
                
                content = response.choices[0].message.content
                
                # Try to extract JSON
                if '{' in content:
                    json_start = content.find('{')
                    json_end = content.rfind('}') + 1
                    return json.loads(content[json_start:json_end])
                else:
                    return {"insights": content, "recommendations": []}
                    
            except Exception as e:
                logger.error(f"OpenAI API error: {e}")
                return {"insights": "AI review unavailable", "recommendations": []}
        
        elif self.llm_type == "ollama":
            try:
                import ollama
                response = ollama.chat(
                    model=settings.ollama_model,
                    messages=[
                        {"role": "system", "content": "You are a senior code reviewer. Provide insights about code quality, architecture, and best practices."},
                        {"role": "user", "content": context}
                    ]
                )
                
                content = response['message']['content']
                return {"insights": content, "recommendations": []}
                
            except Exception as e:
                logger.error(f"Ollama error: {e}")
                return {"insights": "AI review unavailable", "recommendations": []}
        
        else:
            return {"insights": "No AI model configured", "recommendations": []}
    
    def analyze_pr(self, pr_context: Dict[str, Any]) -> AnalysisResults:
        """Main entry point for PR analysis."""
        logger.info("Starting PR analysis")
        
        # Initialize state
        state = CodeReviewState()
        state.pr_context = pr_context
        
        # Step 1: Analyze context and diff
        logger.info("Step 1: Analyzing PR context")
        if "diff" in state.pr_context:
            diff_analysis = self.diff_analysis_tool._run(state.pr_context["diff"])
            state.analysis_results["diff_analysis"] = diff_analysis
        
        # Step 2: Analyze individual files
        logger.info("Step 2: Analyzing individual files")
        file_analyses = {}
        
        for filename, file_info in state.pr_context.get("files", {}).items():
            logger.info(f"Analyzing file: {filename}")
            
            # Run static analysis
            analysis = self.code_analysis_tool._run(
                file_info["content"], 
                filename
            )
            
            file_analyses[filename] = {
                "static_analysis": analysis,
                "file_info": file_info
            }
            
            state.files_analyzed.append(filename)
            state.all_issues.extend([
                {**issue, "filename": filename} 
                for issue in analysis["issues"]
            ])
        
        state.analysis_results["file_analyses"] = file_analyses
        
        # Step 3: Get AI insights
        logger.info("Step 3: Getting AI insights")
        pr_info = state.pr_context.get("pr_info", {})
        files_summary = []
        
        for filename, analysis in file_analyses.items():
            issues_count = len(analysis["static_analysis"]["issues"])
            files_summary.append(f"- {filename}: {issues_count} issues found")
        
        context = f"""
        Pull Request Analysis:
        Title: {pr_info.get('title', 'N/A')}
        Description: {pr_info.get('description', 'N/A')}
        Author: {pr_info.get('author', 'N/A')}
        
        Files analyzed:
        {chr(10).join(files_summary)}
        
        Total issues found: {len(state.all_issues)}
        """
        
        ai_insights = self._get_ai_insights(context)
        state.analysis_results["ai_insights"] = ai_insights
        
        # Step 4: Compile final results
        logger.info("Step 4: Compiling results")
        files_analysis = []
        issues_by_type = {}
        critical_count = 0
        
        for filename in state.files_analyzed:
            file_issues = [
                issue for issue in state.all_issues 
                if issue.get("filename") == filename
            ]
            
            # Convert to CodeIssue objects
            code_issues = []
            for issue in file_issues:
                code_issue = CodeIssue(
                    type=issue["type"],
                    line=issue["line"],
                    description=issue["description"],
                    suggestion=issue["suggestion"],
                    severity=issue.get("severity", "medium")
                )
                code_issues.append(code_issue)
                
                # Count by type
                issue_type = issue["type"]
                issues_by_type[issue_type] = issues_by_type.get(issue_type, 0) + 1
                
                # Count critical issues
                if issue.get("severity") == "critical":
                    critical_count += 1
            
            files_analysis.append(FileAnalysis(
                name=filename,
                issues=code_issues
            ))
        
        # Create summary
        summary = AnalysisSummary(
            total_files=len(state.files_analyzed),
            total_issues=len(state.all_issues),
            critical_issues=critical_count,
            issues_by_type=issues_by_type
        )
        
        # Final results
        results = AnalysisResults(
            files=files_analysis,
            summary=summary
        )
        
        logger.info("PR analysis completed")
        return results
