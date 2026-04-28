# Moharek GEO Platform — Hostinger Deployment Guide

## 1. Upload Files to Hostinger VPS

```bash
# From your local machine
rsync -avz --exclude='.env' --exclude='venv_new/' --exclude='output/job-*' \
  /home/ali/Desktop/moharek.ai/geo-platform/ \
  root@YOUR_SERVER_IP:/var/www/moharek/
```

## 2. On the Server — First Time Setup

```bash
ssh root@YOUR_SERVER_IP
cd /var/www/moharek

# Install Python 3.12
apt update && apt install -y python3.12 python3.12-venv python3-pip

# Create virtual environment
python3.12 -m venv venv_new
source venv_new/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy and fill in your API keys
cp .env.example .env
nano .env
```

## 3. Configure `.env` on Server

Fill in at minimum:
```
PORT=8000
GROQ_API_KEY=your_key
OPENAI_API_KEY=your_key
SERPAPI_KEY=your_key
ADMIN_EMAIL=admin@moharek.com
ADMIN_PASSWORD=your_strong_password
```

## 4. Start the Server

```bash
chmod +x start_production.sh
./start_production.sh
```

Or run directly:
```bash
source venv_new/bin/activate
gunicorn server.api:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --daemon \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log
```

## 5. Nginx Reverse Proxy (Recommended)

```nginx
server {
    listen 80;
    server_name moharek.com www.moharek.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }

    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

Then enable SSL:
```bash
apt install certbot python3-certbot-nginx
certbot --nginx -d moharek.com -d www.moharek.com
```

## 6. Run as a System Service (Auto-restart)

```bash
cat > /etc/systemd/system/moharek.service << 'EOF'
[Unit]
Description=Moharek GEO Platform
After=network.target

[Service]
User=root
WorkingDirectory=/var/www/moharek
ExecStart=/var/www/moharek/venv_new/bin/gunicorn server.api:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120
Restart=always
RestartSec=5
EnvironmentFile=/var/www/moharek/.env

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable moharek
systemctl start moharek
systemctl status moharek
```

## 7. Verify Everything Works

```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/plans
curl http://localhost:8000/api/jobs
```

## URLs After Deployment

| Page | URL |
|------|-----|
| Home | `https://moharek.com/` |
| Portal | `https://moharek.com/portal.html` |
| Login | `https://moharek.com/login.html` |
| API Docs | `https://moharek.com/docs` |
| Health | `https://moharek.com/health` |
