# Production Readiness Checklists

This directory contains curated, real-world production readiness checklists for different types of projects and industries. These checklists are based on industry best practices and can be used directly with ProdCheck.

## Available Checklists

### 🌐 **Web Applications**
- **`web-application.md`** - Comprehensive checklist for modern web applications
- **`microservices.md`** - Microservices architecture best practices
- **`api-service.md`** - REST/GraphQL API services checklist

### 🐍 **Python Projects**
- **`python-web-app.md`** - Python web applications (Django/FastAPI/Flask)
- **`python-package.md`** - Python libraries and packages
- **`data-science.md`** - ML/Data Science projects

### 🌍 **JavaScript/Node.js**
- **`nodejs-backend.md`** - Node.js backend services
- **`react-frontend.md`** - React frontend applications
- **`fullstack-js.md`** - Full-stack JavaScript applications

### ☁️ **Cloud & DevOps**
- **`cloud-native.md`** - Cloud-native applications (AWS/GCP/Azure)
- **`kubernetes.md`** - Kubernetes deployment checklist
- **`serverless.md`** - Serverless applications checklist

### 🏢 **Enterprise & Scale**
- **`enterprise.md`** - Enterprise-grade applications
- **`high-availability.md`** - High-availability systems
- **`fintech.md`** - Financial services compliance

### 🚀 **Startup & MVP**
- **`startup-mvp.md`** - Minimum viable product checklist
- **`scale-up.md`** - Scaling from MVP to production

### 🔒 **Security & Compliance**
- **`security-focused.md`** - Security-first checklist
- **`gdpr-compliance.md`** - GDPR compliance checklist
- **`sox-compliance.md`** - SOX compliance for financial apps

## Usage

```bash
# Use a pre-built checklist
prodcheck assess /path/to/project checklists/web-application.md

# List available checklists
prodcheck list-checklists

# Validate a checklist
prodcheck validate-checklist checklists/microservices.md
```

## Checklist Format

All checklists follow the standard ProdCheck format:

```markdown
# Checklist Title

## Category Name
- [ ] Requirement description (priority: high/medium/low)
- [ ] Another requirement with detailed explanation
    - Sub-requirements are supported
- [ ] Feature flags implemented (tags: scalability, reliability)

## Another Category
- [ ] More requirements...
```

### Categories
- **IDE**: Development environment setup
- **Software Design**: Architecture and code patterns  
- **Infrastructure**: Deployment and operations
- **Documentation**: Project documentation
- **Security**: Security measures and compliance
- **Monitoring**: Observability and alerting
- **Testing**: Test coverage and quality assurance
- **Performance**: Scalability and optimization

### Priority Levels
- **High (1)**: Critical for production deployment
- **Medium (2)**: Important for production quality
- **Low (3)**: Nice-to-have improvements

### Tags
Common tags include: `scalability`, `reliability`, `security`, `performance`, `compliance`, `monitoring`, `automation`

## Contributing

To add a new checklist:

1. Create a new `.md` file in this directory
2. Follow the naming convention: `category-type.md`
3. Use the standard format with proper categories and priorities
4. Include real-world, actionable requirements
5. Test with `prodcheck validate-checklist your-checklist.md`

## Industry Sources

These checklists are compiled from:
- **Google SRE Handbook** - Site Reliability Engineering best practices
- **The Twelve-Factor App** - Modern app development principles
- **AWS Well-Architected Framework** - Cloud architecture best practices
- **OWASP** - Web application security standards
- **DevOps Handbook** - DevOps transformation practices
- **Kubernetes Production Best Practices** - Container orchestration
- **Industry experience** from Fortune 500 companies and startups
