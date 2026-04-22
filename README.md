# 🧺 BulkBasket — Cloud-Native B2B Grocery Supply Platform

[![CI/CD](https://github.com/YOUR_ORG/bulkbasket/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/YOUR_ORG/bulkbasket/actions)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)](https://flask.palletsprojects.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> A production-grade B2B grocery supply platform where retailers, restaurants, and hotels order groceries in bulk from suppliers — with real-time tiered pricing, recurring orders, GST invoicing, and a full DevOps stack.

---

## 📐 Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                         CLIENT BROWSER                           │
│              HTML5 / CSS3 / Vanilla JS SPA                       │
└─────────────────────────┬────────────────────────────────────────┘
                          │ HTTP/HTTPS
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│                    NGINX REVERSE PROXY                           │
│         Rate limiting · SSL termination · Static caching         │
│    /         → frontend:80    │    /api/*  → backend:5000        │
└─────────┬────────────────────────────────────┬───────────────────┘
          │                                    │
          ▼                                    ▼
┌─────────────────────┐            ┌───────────────────────────────┐
│   NGINX (Frontend)  │            │  Flask + Gunicorn (Backend)   │
│   Static HTML/CSS/  │            │  REST API · JWT Auth          │
│   JS served from    │            │  Prometheus Metrics           │
│   Nginx container   │            │  /api/auth  /api/products     │
└─────────────────────┘            │  /api/orders /api/admin       │
                                   └──────────────┬────────────────┘
                                                  │
                          ┌───────────────────────┴──────────────────┐
                          │                                           │
                          ▼                                           ▼
             ┌────────────────────────┐              ┌───────────────────────────┐
             │  SQLite (Development)  │              │ PostgreSQL (Production)    │
             │  auto-configured       │              │ AWS RDS / Managed DB       │
             └────────────────────────┘              └───────────────────────────┘

Monitoring Stack (optional profile):
┌─────────────┐     scrapes     ┌─────────────────────────────────┐
│  Prometheus │ ◄─────────────── │  Flask /metrics endpoint        │
│  :9090      │                  │  (prometheus_flask_exporter)    │
└──────┬──────┘                  └─────────────────────────────────┘
       │ datasource
       ▼
┌─────────────┐
│   Grafana   │  Dashboards · Alerts · Panels
│   :3000     │
└─────────────┘
```

---

## 🗂️ Project Structure

```
bulkbasket/
├── .github/
│   └── workflows/
│       └── ci-cd.yml              # GitHub Actions pipeline
├── backend/
│   ├── app/
│   │   ├── __init__.py            # App factory
│   │   ├── config.py              # Dev/Test/Prod config
│   │   ├── models.py              # SQLAlchemy ORM models
│   │   ├── seed.py                # Database seed script
│   │   └── routes/
│   │       ├── auth.py            # JWT auth endpoints
│   │       ├── products.py        # Catalog + search
│   │       ├── orders.py          # Order lifecycle
│   │       ├── cart.py            # Shopping cart
│   │       ├── admin.py           # Admin dashboard API
│   │       ├── analytics.py       # Sales analytics
│   │       ├── invoices.py        # Invoice management
│   │       ├── delivery.py        # Delivery slots
│   │       └── health.py          # Liveness/readiness probes
│   ├── tests/
│   │   └── test_api.py            # Full test suite (40+ tests)
│   ├── Dockerfile                 # Multi-stage build
│   ├── requirements.txt
│   ├── pytest.ini
│   └── run.py                     # Entry point
├── frontend/
│   ├── css/
│   │   ├── main.css               # Design system
│   │   ├── auth.css               # Landing / auth styles
│   │   └── dashboard.css          # App shell styles
│   ├── js/
│   │   └── main.js                # API client + utilities
│   ├── pages/
│   │   ├── login.html             # Sign in
│   │   ├── register.html          # Business registration
│   │   ├── catalog.html           # Product catalog + search
│   │   ├── cart.html              # Cart + checkout
│   │   ├── orders.html            # Order history
│   │   ├── invoices.html          # Invoice listing
│   │   └── admin.html             # Admin dashboard
│   ├── index.html                 # Landing page
│   ├── nginx.conf                 # Frontend nginx config
│   └── Dockerfile
├── nginx/
│   ├── nginx.conf                 # Main reverse proxy config
│   └── conf.d/
│       └── bulkbasket.conf        # Virtual host config
├── docker/
│   ├── prometheus/
│   │   └── prometheus.yml         # Scrape config
│   └── grafana/
│       └── provisioning/
│           └── datasources/
│               └── prometheus.yml # Auto-provisioned datasource
├── terraform/
│   ├── main.tf                    # AWS infra (VPC, EC2, RDS, ECR, S3)
│   ├── terraform.tfvars.example
│   └── scripts/
│       └── user_data.sh           # EC2 bootstrap
├── kubernetes/
│   └── deployment.yml             # Full k8s manifests
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 🚀 Quick Start (Local Development)

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (for running backend directly)
- Git

### Option A — Docker Compose (Recommended)

```bash
# 1. Clone and setup
git clone https://github.com/YOUR_ORG/bulkbasket.git
cd bulkbasket

# 2. Copy and configure environment
cp .env.example .env
# Edit .env if needed (defaults work for local dev)

# 3. Start all services
docker compose up -d

# 4. Seed the database with demo data
docker compose exec backend flask seed

# 5. Open in browser
open http://localhost
```

**Demo accounts (after seeding):**
| Role  | Email | Password |
|-------|-------|----------|
| Admin | admin@bulkbasket.com | Admin@123 |
| Buyer | buyer@freshmart.com  | Buyer@123 |

### Option B — Run Backend Locally

```bash
cd backend

# Create virtualenv
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env

# Create tables + seed
flask create-db
flask seed

# Run development server
flask run --debug
# API available at http://localhost:5000
```

Open `frontend/index.html` in your browser (or serve with `python -m http.server 8080` from frontend/).

---

## 🧪 Running Tests

```bash
cd backend

# Run full test suite with coverage
pytest tests/ -v --cov=app --cov-report=term-missing

# Run specific test class
pytest tests/test_api.py::TestAuth -v

# Run with HTML coverage report
pytest tests/ --cov=app --cov-report=html
open htmlcov/index.html
```

**Test coverage includes:**
- Auth: register, login, token refresh, profile
- Products: list, search, filter, price-check, categories
- Cart: add, update, remove, clear
- Orders: place order, list, cancel, status update
- Admin: dashboard, user management, inventory
- Health: liveness and readiness probes

---

## 🐳 Docker

```bash
# Build backend image manually
docker build -t bulkbasket-backend ./backend

# Build frontend image
docker build -t bulkbasket-frontend ./frontend

# Start with monitoring stack (Prometheus + Grafana)
docker compose --profile monitoring up -d

# View logs
docker compose logs -f backend

# Access container shell
docker compose exec backend bash

# Reset everything
docker compose down -v && docker compose up -d
```

---

## 📊 Monitoring

With monitoring profile active:

| Service    | URL                    | Credentials |
|------------|------------------------|-------------|
| Grafana    | http://localhost:3000  | admin/admin |
| Prometheus | http://localhost:9090  | none        |
| API Metrics| http://localhost:5000/metrics | none  |

**Key Prometheus metrics exposed:**
- `flask_http_request_duration_seconds` — request latency histogram
- `flask_http_request_total` — request count by method/endpoint/status
- `flask_http_request_exceptions_total` — unhandled exception count

---

## ☁️ Production Deployment

### AWS with Terraform

```bash
cd terraform

# Initialize providers
terraform init

# Copy and fill in variables
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your AWS settings

# Preview changes
terraform plan -var-file="terraform.tfvars"

# Apply (provisions VPC, EC2, RDS, ECR, S3)
terraform apply -var-file="terraform.tfvars"

# Get outputs
terraform output app_public_ip
terraform output rds_endpoint
```

**Provisioned AWS resources:**
- VPC with public/private subnets across 2 AZs
- EC2 t3.small with Elastic IP
- RDS PostgreSQL 16 (encrypted, multi-AZ ready)
- ECR repositories for backend + frontend images
- S3 bucket (invoices, backups) with versioning + encryption
- Security Groups with least-privilege rules

### Kubernetes (any cloud)

```bash
# Apply all manifests
kubectl apply -f kubernetes/

# Watch rollout
kubectl rollout status deployment/bulkbasket-backend -n bulkbasket

# Scale manually
kubectl scale deployment bulkbasket-backend --replicas=4 -n bulkbasket

# View pods
kubectl get pods -n bulkbasket
```

---

## 🔌 API Reference

Base URL: `http://localhost:5000/api`

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register business account |
| POST | `/auth/login` | Sign in, get JWT tokens |
| POST | `/auth/refresh` | Refresh access token |
| GET  | `/auth/profile` | Get current user profile |

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET  | `/products/` | List/search/filter products |
| GET  | `/products/{id}` | Product details + pricing tiers |
| GET  | `/products/price-check?product_id=1&qty=100` | Get tiered price |
| GET  | `/products/categories` | List all categories |
| POST | `/products/` | Create product (admin/supplier) |

### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/orders/` | Place order from cart |
| GET  | `/orders/` | List my orders (paginated) |
| GET  | `/orders/{id}` | Order details + items |
| POST | `/orders/{id}/cancel` | Cancel pending order |
| PUT  | `/orders/{id}/status` | Update status (admin) |

### Cart
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET    | `/cart/` | Get cart with computed prices |
| POST   | `/cart/` | Add/update item |
| DELETE | `/cart/{id}` | Remove item |
| DELETE | `/cart/clear` | Clear all items |

### Admin
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/dashboard` | KPI stats |
| GET | `/admin/orders` | All orders |
| GET | `/admin/users` | All users |
| GET | `/admin/inventory` | Stock levels |
| PUT | `/admin/inventory/{product_id}` | Update stock |

---

## 🗄️ Database Schema

```
users              → Authentication and role management
businesses         → Business profile linked to buyer
categories         → Hierarchical product categories
products           → Grocery catalog with SKU/unit/tax
inventory          → Stock levels + reorder tracking
pricing_tiers      → Volume discount tiers per product
cart_items         → Persistent cart (user × product)
delivery_slots     → Available delivery windows
orders             → Bulk purchase orders
order_items        → Line items within an order
invoices           → GST invoices per order
```

---

## 🔒 Security Features

- JWT access tokens (2hr expiry) + refresh tokens (30 days)
- bcrypt password hashing via Werkzeug
- Rate limiting on auth endpoints (5 req/min)
- Role-based access control (buyer / admin / supplier)
- CORS whitelist per environment
- Non-root Docker containers
- Security headers via Nginx (CSP, X-Frame-Options, etc.)
- RDS encryption at rest (AWS)
- EC2 → RDS access via Security Groups only

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Write tests for new functionality
4. Run: `pytest tests/ -v`
5. Push and open a PR against `main`

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built with Flask, SQLAlchemy, Nginx, Docker, Prometheus, Grafana, Terraform, and GitHub Actions.*
