from typing import Dict, Any, List
import re
import ast
import structlog

logger = structlog.get_logger()


class CodeAnalysisTool:
    """Tool for analyzing code for style, bugs, performance, and best practices."""
    
    def _run(self, code: str, filename: str) -> Dict[str, Any]:
        """Analyze code and return issues."""
        issues = []
        
        # Basic analysis patterns
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Style issues
            if len(line) > 120:
                issues.append({
                    "type": "style",
                    "line": i,
                    "description": f"Line too long ({len(line)} characters)",
                    "suggestion": "Consider breaking long lines for better readability",
                    "severity": "low"
                })
            
            # Potential bugs
            if re.search(r'==\s*None', line):
                issues.append({
                    "type": "best_practice",
                    "line": i,
                    "description": "Use 'is None' instead of '== None'",
                    "suggestion": "Replace '== None' with 'is None'",
                    "severity": "medium"
                })
            
            if re.search(r'!=\s*None', line):
                issues.append({
                    "type": "best_practice",
                    "line": i,
                    "description": "Use 'is not None' instead of '!= None'",
                    "suggestion": "Replace '!= None' with 'is not None'",
                    "severity": "medium"
                })
            
            # Security issues
            if 'eval(' in line:
                issues.append({
                    "type": "security",
                    "line": i,
                    "description": "Use of eval() can be dangerous",
                    "suggestion": "Consider safer alternatives to eval()",
                    "severity": "critical"
                })
            
            if 'exec(' in line:
                issues.append({
                    "type": "security",
                    "line": i,
                    "description": "Use of exec() can be dangerous",
                    "suggestion": "Consider safer alternatives to exec()",
                    "severity": "critical"
                })
            
            # Performance issues
            if re.search(r'\.append\(.*\)\s*$', line) and 'for ' in code:
                issues.append({
                    "type": "performance",
                    "line": i,
                    "description": "Consider using list comprehension",
                    "suggestion": "List comprehensions are often faster than append in loops",
                    "severity": "low"
                })
        
        # Language-specific analysis
        if filename.endswith('.py'):
            issues.extend(self._analyze_python_specific(code, lines))
        elif filename.endswith(('.js', '.ts')):
            issues.extend(self._analyze_javascript_specific(code, lines))
        
        return {"issues": issues}
    
    def _analyze_python_specific(self, code: str, lines: List[str]) -> List[Dict]:
        """Python-specific code analysis."""
        issues = []
        
        try:
            # Parse AST for deeper analysis
            tree = ast.parse(code)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    # Check for functions without docstrings
                    if not ast.get_docstring(node):
                        issues.append({
                            "type": "best_practice",
                            "line": node.lineno,
                            "description": f"Function '{node.name}' missing docstring",
                            "suggestion": "Add docstring to document function purpose",
                            "severity": "low"
                        })
                
                # Check for bare except clauses
                if isinstance(node, ast.ExceptHandler) and node.type is None:
                    issues.append({
                        "type": "best_practice",
                        "line": node.lineno,
                        "description": "Bare except clause",
                        "suggestion": "Specify exception types to catch",
                        "severity": "medium"
                    })
        
        except SyntaxError:
            issues.append({
                "type": "bug",
                "line": 1,
                "description": "Syntax error in Python code",
                "suggestion": "Fix syntax errors",
                "severity": "critical"
            })
        
        return issues
    
    def _analyze_javascript_specific(self, code: str, lines: List[str]) -> List[Dict]:
        """JavaScript/TypeScript-specific code analysis."""
        issues = []
        
        for i, line in enumerate(lines, 1):
            # Check for var usage
            if re.search(r'\bvar\s+', line):
                issues.append({
                    "type": "best_practice",
                    "line": i,
                    "description": "Use 'let' or 'const' instead of 'var'",
                    "suggestion": "Replace 'var' with 'let' or 'const'",
                    "severity": "medium"
                })
            
            # Check for console.log
            if 'console.log(' in line:
                issues.append({
                    "type": "style",
                    "line": i,
                    "description": "Console.log statement found",
                    "suggestion": "Remove console.log statements before production",
                    "severity": "low"
                })
        
        return issues


class DiffAnalysisTool:
    """Tool for analyzing git diff to focus on changed lines."""
    
    def _run(self, diff: str) -> Dict[str, Any]:
        """Parse diff and extract changed lines."""
        changed_files = {}
        current_file = None
        
        for line in diff.split('\n'):
            if line.startswith('diff --git'):
                # Extract filename
                match = re.search(r'b/(.+)$', line)
                if match:
                    current_file = match.group(1)
                    changed_files[current_file] = {
                        "added_lines": [],
                        "removed_lines": [],
                        "context_lines": []
                    }
            
            elif line.startswith('@@'):
                # Parse hunk header
                match = re.search(r'@@\s*-(\d+)(?:,(\d+))?\s*\+(\d+)(?:,(\d+))?\s*@@', line)
                if match and current_file:
                    old_start, old_count, new_start, new_count = match.groups()
                    changed_files[current_file]["hunk"] = {
                        "old_start": int(old_start),
                        "new_start": int(new_start)
                    }
            
            elif current_file and line.startswith(('+', '-', ' ')):
                if line.startswith('+') and not line.startswith('+++'):
                    changed_files[current_file]["added_lines"].append(line[1:])
                elif line.startswith('-') and not line.startswith('---'):
                    changed_files[current_file]["removed_lines"].append(line[1:])
                elif line.startswith(' '):
                    changed_files[current_file]["context_lines"].append(line[1:])
        
        return {"changed_files": changed_files}
