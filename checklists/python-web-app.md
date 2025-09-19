# Python Web Application Production Readiness Checklist

Specialized checklist for Python web applications using Django, FastAPI, Flask, or similar frameworks.

## IDE & Development Environment
- [ ] pyproject.toml or setup.py properly configured
- [ ] Virtual environment (venv, pipenv, poetry) setup documented
- [ ] Pre-commit hooks configured (black, isort, flake8, mypy)
- [ ] VS Code/PyCharm configuration shared (.vscode/settings.json)
- [ ] Python version pinned and documented
- [ ] Development dependencies separated from production
- [ ] Environment setup automated with Makefile or scripts

## Python Code Quality
- [ ] Code formatting with Black or similar
- [ ] Import sorting with isort
- [ ] Linting with flake8, ruff, or pylint
- [ ] Type hints used throughout codebase
- [ ] Type checking with mypy passes without errors
- [ ] Docstrings follow PEP 257 or Google/NumPy style
- [ ] Code complexity monitored (cyclomatic complexity)
- [ ] Security linting with bandit
- [ ] Dependency vulnerability scanning
- [ ] Code coverage reports generated

## Django-Specific (if applicable)
- [ ] SECRET_KEY is externalized and secure
- [ ] DEBUG = False in production
- [ ] ALLOWED_HOSTS properly configured
- [ ] Database settings use environment variables
- [ ] Static files served efficiently (WhiteNoise or CDN)
- [ ] Media files handled securely
- [ ] Django security middleware enabled
- [ ] CSRF protection configured
- [ ] Session security settings optimized
- [ ] Admin interface secured or disabled in production
- [ ] Custom user model implemented if needed
- [ ] Database migrations are reversible
- [ ] Management commands for operational tasks

## FastAPI-Specific (if applicable)
- [ ] Pydantic models used for request/response validation
- [ ] OpenAPI documentation auto-generated
- [ ] Dependency injection used for shared resources
- [ ] Background tasks configured with Celery or similar
- [ ] CORS middleware properly configured
- [ ] Rate limiting implemented
- [ ] Security dependencies for authentication
- [ ] Request validation middleware
- [ ] Response models defined for all endpoints
- [ ] Exception handlers for proper error responses

## Flask-Specific (if applicable)
- [ ] Application factory pattern used
- [ ] Blueprints organize routes logically
- [ ] Configuration management with Flask-Config
- [ ] Database integration with SQLAlchemy
- [ ] Authentication with Flask-Login or JWT
- [ ] Form validation with WTForms
- [ ] Session management configured securely
- [ ] Error handlers for different HTTP codes
- [ ] Request hooks for logging and metrics
- [ ] Extensions properly initialized

## Database & ORM
- [ ] Database connection pooling configured
- [ ] ORM queries optimized (select_related, prefetch_related)
- [ ] Database indexes created for query patterns
- [ ] N+1 query problems identified and fixed
- [ ] Database migrations versioned and tested
- [ ] Raw SQL queries use parameterized statements
- [ ] Database backup and restore procedures
- [ ] Connection timeout and retry logic
- [ ] Database monitoring and slow query logging
- [ ] Test database setup automated

## Security
- [ ] Environment variables for all secrets
- [ ] SQL injection protection (parameterized queries)
- [ ] XSS protection with proper templating
- [ ] CSRF tokens implemented
- [ ] Secure session configuration
- [ ] Password hashing with bcrypt or Argon2
- [ ] Rate limiting on authentication endpoints
- [ ] Input validation on all endpoints
- [ ] File upload restrictions and validation
- [ ] Security headers configured (HSTS, CSP, etc.)
- [ ] Dependency vulnerability scanning automated
- [ ] Authentication and authorization tested

## Performance
- [ ] Database query optimization and indexing
- [ ] Caching layer implemented (Redis, Memcached)
- [ ] Template caching enabled
- [ ] Static file compression and minification
- [ ] CDN configured for static assets
- [ ] Background task processing (Celery, RQ)
- [ ] Connection pooling for external services
- [ ] Memory profiling performed
- [ ] Response time monitoring
- [ ] Load testing performed

## Infrastructure & Deployment
- [ ] WSGI/ASGI server configured (Gunicorn, uWSGI, Uvicorn)
- [ ] Web server reverse proxy (Nginx, Apache)
- [ ] Process management (systemd, supervisor)
- [ ] Docker containerization
- [ ] Environment variable management
- [ ] Log rotation and management
- [ ] Health check endpoints
- [ ] Graceful shutdown handling
- [ ] Zero-downtime deployment strategy
- [ ] Resource monitoring and alerting

## Testing
- [ ] Unit tests with pytest or unittest
- [ ] Test coverage >80% for critical paths
- [ ] Integration tests for database operations
- [ ] API endpoint testing
- [ ] Authentication and authorization tests
- [ ] Mock external dependencies in tests
- [ ] Test database fixtures and factories
- [ ] Continuous integration pipeline
- [ ] Test environment parity with production
- [ ] Performance regression tests

## Monitoring & Logging
- [ ] Structured logging with proper levels
- [ ] Application performance monitoring (APM)
- [ ] Error tracking (Sentry, Rollbar)
- [ ] Custom metrics for business logic
- [ ] Database query monitoring
- [ ] Request/response logging
- [ ] User activity tracking
- [ ] System resource monitoring
- [ ] Log aggregation and search
- [ ] Alert configuration for critical issues

## Dependencies & Package Management
- [ ] requirements.txt or pyproject.toml pinned versions
- [ ] Separate dev/test/prod dependencies
- [ ] Dependency vulnerability scanning
- [ ] Regular dependency updates scheduled
- [ ] License compatibility checked
- [ ] Minimal dependency principle followed
- [ ] Private package repository if needed
- [ ] Dependency conflict resolution
- [ ] Build reproducibility ensured
- [ ] Lock files committed to version control

## Configuration Management
- [ ] Environment-based configuration
- [ ] Default values for all settings
- [ ] Configuration validation on startup
- [ ] Sensitive configuration encrypted
- [ ] Configuration versioning
- [ ] Feature flags implementation
- [ ] Runtime configuration reloading
- [ ] Configuration documentation
- [ ] Environment parity maintained
- [ ] Configuration backup procedures

## Documentation
- [ ] README with setup instructions
- [ ] API documentation (Sphinx, MkDocs)
- [ ] Code documentation and docstrings
- [ ] Database schema documentation
- [ ] Deployment guide
- [ ] Architecture decision records
- [ ] Troubleshooting guide
- [ ] Contributing guidelines
- [ ] Change log maintained
- [ ] User manual for admin features

## Compliance & Data Protection
- [ ] Data privacy compliance (GDPR, CCPA)
- [ ] Audit logging for sensitive operations
- [ ] Data retention policies implemented
- [ ] Personal data anonymization
- [ ] Data export functionality
- [ ] Data deletion procedures
- [ ] Cookie consent management
- [ ] Terms of service and privacy policy
- [ ] Data breach response procedures
- [ ] Regular compliance audits
