#!/bin/bash
# ─────────────────────────────────────────────────────────────
# BulkBasket — EC2 Bootstrap Script
# Installs Docker, Docker Compose, pulls images, starts app
# ─────────────────────────────────────────────────────────────
set -euxo pipefail

# ── System update ─────────────────────────────────────────────
apt-get update -y
apt-get upgrade -y

# ── Install Docker ────────────────────────────────────────────
curl -fsSL https://get.docker.com | sh
systemctl enable docker
systemctl start docker
usermod -aG docker ubuntu

# ── Install Docker Compose v2 ─────────────────────────────────
COMPOSE_VERSION=$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep tag_name | cut -d '"' -f 4)
curl -L "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-linux-x86_64" \
    -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# ── Install utilities ─────────────────────────────────────────
apt-get install -y git curl jq awscli nginx-common

# ── Clone / setup app ─────────────────────────────────────────
mkdir -p /opt/bulkbasket
cd /opt/bulkbasket

# Create production .env from Terraform template values
cat > .env <<EOF
FLASK_ENV=production
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET_KEY=$(openssl rand -hex 32)
DATABASE_URL=${db_url}
CORS_ORIGINS=https://$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)
GUNICORN_WORKERS=4
EOF

# Pull latest images from registry
# docker-compose pull

# Start all services
# docker-compose up -d

# ── Setup log rotation ────────────────────────────────────────
cat > /etc/logrotate.d/bulkbasket <<EOF
/var/log/bulkbasket/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
}
EOF

# ── Setup systemd service ─────────────────────────────────────
cat > /etc/systemd/system/bulkbasket.service <<EOF
[Unit]
Description=BulkBasket Application
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/bulkbasket
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=120

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable bulkbasket

echo "✅ BulkBasket server bootstrap complete — $(date)"
