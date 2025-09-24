# Docker Production Deployment Guide

This guide explains how to run the Natural Language Query App using Docker in production.

## Prerequisites

- Docker (version 20.10+)
- Docker Compose (version 2.0+)
- OpenAI API Key

## Quick Start

1. **Clone and navigate to the project**:
   ```bash
   cd nlq-app-for-sql
   ```

2. **Set up environment**:
   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

3. **Create data directory**:
   ```bash
   mkdir -p data/storage
   cp db.sqlite data/ 2>/dev/null || echo "Database will be created on first run"
   ```

4. **Build and start services**:
   ```bash
   docker-compose up --build -d
   ```

5. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000 (internal)
   - Health check: http://localhost:3000/health (proxied)

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐
│   Frontend      │────▶│   Backend       │
│   (nginx:80)    │     │   (python:8000) │
│   Port 3000     │     │   Internal Only │
└─────────────────┘     └─────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │   Data Volume   │
                        │   ./data/       │
                        │   - db.sqlite   │
                        │   - storage/    │
                        └─────────────────┘
```

## Services

### Frontend Container
- **Base Image**: nginx:stable-alpine
- **Port**: 3000 (mapped to host)
- **Purpose**: Serves React build files and proxies API calls
- **Health Check**: HTTP GET to /

### Backend Container  
- **Base Image**: python:3.11-slim
- **Port**: 8000 (internal only)
- **Purpose**: FastAPI server with OpenAI integration
- **Health Check**: HTTP GET to /health

### Networking
- Internal Docker network for service communication
- Only frontend exposed to host network
- Backend accessible via service name `backend:8000`

## Data Persistence

### Volumes
- `app_data`: Bind mount to `./data/` directory
- Contains SQLite database and conversation storage
- Persists across container restarts

### Directory Structure
```
data/
├── db.sqlite          # SQLite database
└── storage/
    ├── queries.json   # Query results
    └── conversations.json # Chat history
```

## Configuration

### Environment Variables
Create `.env` file with:
```bash
OPENAI_API_KEY=your_key_here
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:3000
```

### Docker Compose Override
For custom configuration, create `docker-compose.override.yml`:
```yaml
version: '3.8'
services:
  backend:
    environment:
      - LOG_LEVEL=DEBUG
  frontend:
    ports:
      - "8080:80"  # Use different port
```

## Commands

### Basic Operations
```bash
# Start services
docker-compose up -d

# Stop services  
docker-compose down

# View logs
docker-compose logs -f

# Restart a service
docker-compose restart backend
```

### Build Operations
```bash
# Build images
docker-compose build

# Rebuild without cache
docker-compose build --no-cache

# Pull latest base images
docker-compose pull
```

### Maintenance
```bash
# Check service health
docker-compose ps

# Execute command in container
docker-compose exec backend python -c "print('Hello')"

# Access container shell
docker-compose exec backend sh
```

## Monitoring

### Health Checks
- **Frontend**: HTTP GET to http://localhost:3000/
- **Backend**: HTTP GET to http://localhost:3000/health (proxied)
- **Status**: `docker-compose ps` shows health status

### Logs
```bash
# All services
docker-compose logs

# Specific service
docker-compose logs backend

# Follow logs
docker-compose logs -f --tail=100
```

## Troubleshooting

### Common Issues

**Frontend not accessible**:
```bash
# Check if containers are running
docker-compose ps

# Check frontend logs
docker-compose logs frontend
```

**Backend API errors**:
```bash
# Check backend logs
docker-compose logs backend

# Verify environment variables
docker-compose exec backend printenv | grep OPENAI
```

**Database issues**:
```bash
# Check database file exists
ls -la data/

# Verify database permissions
docker-compose exec backend ls -la /data/
```

**Build failures**:
```bash
# Clean build
docker-compose down
docker system prune -f
docker-compose build --no-cache
```

### Performance Tuning

**For production workloads**:
1. Increase backend workers in `Dockerfile.backend`:
   ```dockerfile
   CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
   ```

2. Add resource limits in `docker-compose.yml`:
   ```yaml
   services:
     backend:
       deploy:
         resources:
           limits:
             memory: 1G
             cpus: '0.5'
   ```

## Security Considerations

### Production Checklist
- [ ] Use Docker secrets for OPENAI_API_KEY
- [ ] Set up reverse proxy with SSL (nginx/Traefik)
- [ ] Configure firewall rules
- [ ] Enable Docker content trust
- [ ] Regularly update base images
- [ ] Monitor for vulnerabilities

### SSL/TLS Setup
For production, place this setup behind a reverse proxy:
```yaml
# nginx.conf (external)
server {
    listen 443 ssl;
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://localhost:3000;
    }
}
```

## Backup and Recovery

### Database Backup
```bash
# Backup database
docker-compose exec backend cp /data/db.sqlite /data/db.sqlite.backup.$(date +%Y%m%d)

# Or from host
cp data/db.sqlite data/db.sqlite.backup.$(date +%Y%m%d)
```

### Full Backup
```bash
# Backup entire data directory
tar -czf nlq-backup-$(date +%Y%m%d).tar.gz data/
```

### Recovery
```bash
# Stop services
docker-compose down

# Restore data
tar -xzf nlq-backup-YYYYMMDD.tar.gz

# Start services
docker-compose up -d
```

## Updating

### Application Updates
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up --build -d
```

### Base Image Updates
```bash
# Pull latest base images
docker-compose pull

# Rebuild with new base images
docker-compose build --pull

# Restart with new images
docker-compose up -d
```

This Docker setup provides a production-ready deployment with proper health checks, logging, and data persistence.