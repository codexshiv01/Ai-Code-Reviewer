# Code Review Agent

An autonomous AI-powered code review system that analyzes GitHub pull requests asynchronously and provides structured feedback through a REST API.

## ⚡ Quick Start

```bash
# 1. Start the system
docker-compose up --build

# 2. Test the API (in another terminal)
curl http://localhost:8000/health

# 3. Analyze a PR
curl -X POST "http://localhost:8000/analyze-pr" \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/octocat/Hello-World", "pr_number": 1}'

# 4. Check results (replace with actual task_id)
curl "http://localhost:8000/results/your-task-id"

# 5. Access API docs
# Visit: http://localhost:8000/docs
```

## 🚀 Features

- **Autonomous AI Agent**: Sequential workflow with OpenAI/Ollama integration for goal-oriented code analysis
- **Asynchronous Processing**: Celery-based task queue for handling multiple reviews
- **GitHub Integration**: Fetches PR context, diffs, and file contents automatically
- **Multi-language Support**: Analyzes Python, JavaScript, TypeScript, and more
- **Comprehensive Analysis**: Detects style issues, bugs, performance problems, and security vulnerabilities
- **Result Caching**: Redis-based caching for improved performance
- **Docker Support**: Full containerization with docker-compose
- **REST API**: Clean FastAPI interface with automatic documentation

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │    │   Celery Worker │    │   Redis Store   │
│                 │    │                 │    │                 │
│ • REST Endpoints│────▶│ • PR Analysis   │────▶│ • Task Results  │
│ • Task Status   │    │ • AI Agent      │    │ • Caching       │
│ • Result Cache  │    │ • GitHub Client │    │ • Task Queue    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │
         └───────────────────────┘
           Sequential AI Agent
         ┌─────────────────────────┐
         │ Step 1: Context Analysis│
         │ Step 2: File Analysis   │
         │ Step 3: AI Insights     │
         │ Step 4: Result Compile  │
         └─────────────────────────┘
              │
         ┌─────────────────────────┐
         │   LLM Integration       │
         │ • OpenAI API Client     │
         │ • Ollama Client         │
         │ • Direct API Calls      │
         └─────────────────────────┘
```

## 📋 Prerequisites

- Python 3.8+
- Redis server
- Docker & Docker Compose (optional)
- GitHub token (optional, for private repos)
- OpenAI API key OR Ollama installation

## 🛠️ Installation & Setup

### Option 1: Docker Compose (Recommended)

1. Clone the repository:
```bash
git clone <repository-url>
cd code-review-agent
```

2. Create environment file:
```bash
cp env.example .env
# Edit .env with your configuration
```

3. Start with Docker Compose:
```bash
docker-compose up --build
```

### Option 2: Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Start Redis:
```bash
redis-server
```

3. Set environment variables:
```bash
export OPENAI_API_KEY=your_key_here
export REDIS_URL=redis://localhost:6379/0
```

4. Start the API server:
```bash
uvicorn app.main:app --reload
```

5. Start Celery worker:
```bash
celery -A app.celery_app worker --loglevel=info
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `API_HOST` | API server host | `0.0.0.0` |
| `API_PORT` | API server port | `8000` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `GITHUB_TOKEN` | GitHub API token (optional) | `None` |
| `OPENAI_API_KEY` | OpenAI API key | `None` |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Ollama model name | `llama2` |

### ### CHANGE THIS #### Configuration Points

The following areas in the code are marked for customization:

1. **Caching Duration** (`app/main.py`):
   ```python
   redis_client.setex(cache_key, 3600, json.dumps(result_data))  # Modify cache duration
   ```

2. **Analysis Rules** (`app/agent/tools.py`):
   - Add custom code analysis patterns
   - Modify severity levels
   - Add language-specific rules

## 📚 API Documentation

### Endpoints

#### POST `/analyze-pr`
Start asynchronous PR analysis.

**Request:**
```json
{
  "repo_url": "https://github.com/user/repo",
  "pr_number": 123,
  "github_token": "optional_token"
}
```

**Response:**
```json
{
  "task_id": "abc123",
  "status": "pending",
  "message": "Analysis task started"
}
```

#### GET `/status/{task_id}`
Get task status.

**Response:**
```json
{
  "task_id": "abc123",
  "status": "processing",
  "results": null
}
```

#### GET `/results/{task_id}`
Get complete analysis results.

**Response:**
```json
{
  "task_id": "abc123",
  "status": "completed",
  "results": {
    "files": [
      {
        "name": "main.py",
        "issues": [
          {
            "type": "style",
            "line": 15,
            "description": "Line too long",
            "suggestion": "Break line into multiple lines",
            "severity": "low"
          }
        ]
      }
    ],
    "summary": {
      "total_files": 1,
      "total_issues": 1,
      "critical_issues": 0,
      "issues_by_type": {"style": 1}
    }
  }
}
```


## 🔍 Code Analysis Features

The agent analyzes code for:

### Style Issues
- Line length violations
- Inconsistent formatting
- Naming conventions

### Potential Bugs
- Null pointer references
- Type mismatches
- Logic errors

### Security Vulnerabilities
- Use of dangerous functions (`eval`, `exec`)
- SQL injection patterns
- XSS vulnerabilities

### Performance Issues
- Inefficient algorithms
- Memory leaks
- Unnecessary computations

### Best Practices
- Missing documentation
- Proper exception handling
- Code organization


## 🏛️ Design Decisions

### 1. **Sequential AI Agent Architecture**
- Simple 4-step workflow for reliability
- Direct API integration with OpenAI/Ollama
- Easier to debug and maintain than complex frameworks

### 2. **Celery for Async Processing**
- Handles long-running tasks efficiently
- Provides task status tracking
- Enables horizontal scaling

### 3. **Redis for Caching & Queue**
- Fast in-memory storage
- Reliable task queue backend
- Built-in expiration for cache management

### 4. **FastAPI for REST API**
- Automatic API documentation
- Type validation with Pydantic
- High performance async framework

### 5. **Modular Architecture**
- Separation of concerns
- Easy to test and maintain
- Extensible for new features

## 🔮 Future Improvements

### Planned Features
- [ ] **Webhook Support**: Direct GitHub webhook integration
- [ ] **Multi-repository Support**: Analyze multiple repos simultaneously
- [ ] **Custom Rules Engine**: User-defined analysis rules
- [ ] **Integration Testing**: Automated PR testing
- [ ] **Performance Metrics**: Analysis speed and accuracy tracking
- [ ] **Team Collaboration**: Multi-user support with permissions

### Technical Enhancements
- [ ] **Database Integration**: PostgreSQL for persistent storage
- [ ] **Rate Limiting**: API rate limiting and quotas
- [ ] **Monitoring**: Prometheus metrics and alerting
- [ ] **CI/CD Integration**: GitHub Actions, GitLab CI support
- [ ] **Advanced AI Models**: Support for Claude, Gemini, local models

### Scalability
- [ ] **Kubernetes Deployment**: Container orchestration
- [ ] **Horizontal Scaling**: Multi-worker deployment
- [ ] **Load Balancing**: Request distribution
- [ ] **Message Queuing**: RabbitMQ integration

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support, please:
1. Check the [Issues](../../issues) page
2. Review the API documentation at `/docs`
3. Check logs in the Docker containers
4. Verify environment configuration

## 📊 Monitoring

The application includes several monitoring endpoints:

- `/health` - Detailed health check
- `/` - Basic status check
- Structured logging with JSON format
- Redis and Celery status monitoring

## 📁 Project Files

### **Configuration Files**
- `docker-compose.yml` - Container orchestration
- `Dockerfile` - Application container definition
- `requirements.txt` - Python dependencies
- `env.example` - Environment variables template

### **Application Structure**
```
app/
├── main.py              # FastAPI application
├── config.py            # Configuration settings
├── models.py            # Pydantic data models
├── tasks.py             # Celery tasks
├── celery_app.py        # Celery configuration
├── github_client.py     # GitHub API integration
└── agent/
    ├── code_review_agent.py  # Main AI agent
    └── tools.py              # Analysis tools
```

### **Testing Files**
```
tests/
├── test_api.py          # API endpoint tests
├── test_agent.py        # Agent functionality tests
└── test_github_client.py # GitHub integration tests
```


### **Examples & Scripts**
- `examples/example_usage.py` - Python client example
- `scripts/start.sh` - Linux/Mac startup script  
- `scripts/start.bat` - Windows startup script
