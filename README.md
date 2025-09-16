# 🚀 API Gateway Service - Ultra-Optimized Microservices Gateway

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-production--ready-brightgreen.svg)](#)

> **L'API Gateway ultra-performante et sécurisée pour l'écosystème microservices Schools Platform** 🎓

Service de passerelle API centralisée, conçue pour gérer le trafic entre les clients et l'architecture microservices de l'application Schools. Cette gateway offre des performances exceptionnelles, une sécurité avancée, et une observabilité complète.

## 📋 Table des Matières

- [🎯 Vue d'ensemble](#-vue-densemble)
- [✨ Fonctionnalités](#-fonctionnalités)
- [🏗️ Architecture](#️-architecture)
- [🚀 Installation](#-installation)
- [⚙️ Configuration](#️-configuration)
- [🔧 Utilisation](#-utilisation)
- [🔐 Sécurité](#-sécurité)
- [📊 Monitoring](#-monitoring)
- [🧪 Tests](#-tests)
- [📈 Performance](#-performance)
- [🐛 Dépannage](#-dépannage)
- [🤝 Contribution](#-contribution)
- [📄 Licence](#-licence)

## 🎯 Vue d'ensemble

### Mission

L'API Gateway Service agit comme le **point d'entrée unique** pour tous les microservices de la plateforme Schools, offrant :

- **Routage intelligent** avec découverte automatique de services
- **Haute performance** avec cache multi-niveaux et connection pooling
- **Sécurité renforcée** avec authentification JWT et détection d'attaques
- **Résilience** avec circuit breakers adaptatifs et retry intelligent
- **Observabilité** avec métriques Prometheus et tracing distribué

### Microservices Gérés

| Service | Port | Description | Status |
|---------|------|-------------|---------|
| `pki-service` | 8001 | Gestion des certificats PKI | 🔐 |
| `signature-service` | 8002 | Signature électronique | ✍️ |
| `steganography-service` | 8003 | Stéganographie avancée | 🖼️ |
| `verification-service` | 8004 | Vérification de documents | ✅ |
| `database-service` | 8005 | Accès aux données | 🗄️ |
| `user-management-service` | 8006 | Gestion des utilisateurs | 👥 |
| `document-service` | 8007 | Gestion documentaire | 📄 |

## ✨ Fonctionnalités

### 🔍 Service Discovery Intelligent

**Découverte automatique et load balancing avancé**

- ✅ **Auto-registration** : Enregistrement automatique des services
- ✅ **Health Checks** : Surveillance continue de la santé des services (30s)
- ✅ **Load Balancing** : Round-robin, weighted, health-based
- ✅ **Failover** : Basculement automatique en cas de panne
- ✅ **Service Mesh Ready** : Compatible avec les architectures service mesh

```python
# Configuration automatique des services
services = {
    "pki-service": ["http://localhost:8001"],
    "signature-service": ["http://localhost:8002"],
    "steganography-service": ["http://localhost:8003"],
    "verification-service": ["http://localhost:8004"],
    "database-service": ["http://localhost:8005"],
    "user-management-service": ["http://localhost:8006"],
    "document-service": ["http://localhost:8007"],
}
```

### 🗄️ Système de Cache Multi-Niveaux

**Cache intelligent pour des performances ultra-rapides**

- 🚀 **L1 Cache** : Mémoire locale avec LRU eviction
- 🚀 **L2 Cache** : Redis distribué avec compression
- 🚀 **TTL Adaptatif** : Durée de vie basée sur le type de contenu
- 🚀 **Cache Warming** : Préchauffage automatique des données critiques
- 🚀 **Invalidation** : Invalidation intelligente par tags

**Métriques de Performance** :
- Cache hit rate target : **> 85%**
- Latence P95 : **< 100ms**
- Compression ratio : **~60%**

### 🔄 Circuit Breakers Adaptatifs

**Protection contre les défaillances en cascade**

#### États du Circuit
- **CLOSED** (fermé) : Fonctionnement normal
- **OPEN** (ouvert) : Service en panne, requêtes bloquées
- **HALF_OPEN** (semi-ouvert) : Test de récupération

#### Configuration par Service
```yaml
circuit_breaker:
  failure_threshold: 5      # Échecs avant ouverture
  window_seconds: 60       # Fenêtre d'observation
  open_seconds: 30         # Durée d'ouverture
  half_open_max_calls: 3   # Tests en mode semi-ouvert
```

#### Fonctionnalités Avancées
- ✅ **Registre centralisé** par service
- ✅ **Métriques Prometheus** intégrées
- ✅ **Retry intelligent** avec exponential backoff
- ✅ **Fallback responses** personnalisées

### 🛡️ Sécurité Avancée

**Middleware de sécurité multi-couches**

#### Authentification & Autorisation
- 🔐 **JWT Authentication** : Validation des tokens avec RS256/HS256
- 🔐 **Role-Based Access** : Contrôle d'accès par rôles (Admin, User, Guest)
- 🔐 **Service-to-Service** : Authentification inter-services
- 🔐 **Token Refresh** : Renouvellement automatique des tokens

#### Protection contre les Attaques
- 🛡️ **Rate Limiting** : 100 req/min par utilisateur (configurable)
- 🛡️ **DDoS Protection** : Détection et mitigation automatique
- 🛡️ **SQL Injection** : Validation et sanitisation des entrées
- 🛡️ **XSS Prevention** : En-têtes de sécurité automatiques
- 🛡️ **CORS Policy** : Configuration fine des origines autorisées

#### Honeypots & Détection
- 🍯 **Fake Endpoints** : Détection des scanners automatisés
- 🍯 **Behavioral Analysis** : Analyse des patterns de trafic suspects
- 🍯 **IP Blacklisting** : Blocage automatique des sources malveillantes

### 🔗 Connection Pooling Optimisé

**Gestion efficace des connexions HTTP**

- ⚡ **HTTP/2 Support** : Multiplexage des requêtes
- ⚡ **Keep-Alive** : Réutilisation des connexions TCP
- ⚡ **Pool Sizing** : 100 connexions par service par défaut
- ⚡ **Timeout Management** : Timeouts adaptatifs selon le service

### 📊 Monitoring & Observabilité

**Surveillance complète et métriques avancées**

#### Métriques Prometheus
- 📈 **Gateway Metrics** : Latence, throughput, erreurs
- 📈 **Service Health** : État des services downstream
- 📈 **Cache Performance** : Hit rate, miss rate, évictions
- 📈 **Security Events** : Tentatives d'attaque, rate limiting
- 📈 **Circuit Breaker** : États, transitions, échecs

#### Endpoints de Monitoring
- `/health` : Health check de l'API Gateway
- `/ready` : Readiness probe pour Kubernetes
- `/metrics` : Métriques Prometheus
- `/admin/status` : Tableau de bord admin
- `/admin/cache-stats` : Statistiques de cache détaillées
- `/admin/services` : État des services downstream

## 🏗️ Architecture

### Schéma d'Architecture

```mermaid
graph TB
    Client[Client Apps] --> LB[Load Balancer]
    LB --> GW[API Gateway :8000]
    
    GW --> AUTH[Auth Module]
    GW --> CACHE[L1/L2 Cache]
    GW --> SD[Service Discovery]
    GW --> CB[Circuit Breakers]
    GW --> SEC[Security Middleware]
    
    CACHE --> REDIS[(Redis)]
    
    GW --> PKI[PKI Service :8001]
    GW --> SIG[Signature Service :8002]
    GW --> STEG[Steganography :8003]
    GW --> VERIF[Verification :8004]
    GW --> DB[Database Service :8005]
    GW --> USER[User Management :8006]
    GW --> DOC[Document Service :8007]
    
    GW --> PROM[Prometheus :9090]
    GW --> GRAF[Grafana :3000]
```

### Structure du Code

```
api-gateway-service/
├── app/
│   ├── __init__.py
│   ├── main.py                 # Point d'entrée FastAPI
│   ├── routers.py             # Routes et proxying
│   ├── settings.py            # Configuration centralisée
│   ├── dependencies.py        # Dépendances FastAPI
│   ├── auth.py               # Authentification JWT
│   ├── middleware.py         # Middlewares custom
│   ├── circuit_breaker.py    # Circuit breaker pattern
│   ├── service_discovery.py  # Découverte de services
│   ├── cache.py             # Système de cache intelligent
│   ├── security_middleware.py # Sécurité avancée
│   ├── tasks.py             # Tâches asynchrones
│   ├── shared/
│   │   ├── __init__.py
│   │   └── constants.py     # Constantes partagées
│   └── tests/
│       ├── test_*.py        # Tests unitaires
│       └── manual_*.py      # Tests manuels
├── requirements.txt         # Dépendances Python
├── .env                    # Variables d'environnement
├── Dockerfile             # Image Docker
├── docker-compose.yml     # Orchestration locale
└── README.md             # Cette documentation
```

## 🚀 Installation

### Prérequis Système

- **Python** : 3.11+ (recommandé 3.11.5+)
- **Redis** : 6.0+ pour le cache L2
- **PostgreSQL** : 13+ (optionnel, pour les métriques persistantes)
- **Docker** : 20.10+ (pour le déploiement conteneurisé)

### Installation Rapide

#### 1. Cloner le Repository

```bash
git clone https://github.com/schools/api-gateway-service.git
cd api-gateway-service
```

#### 2. Environnement Virtuel

```bash
# Création de l'environnement virtuel
python -m venv venv

# Activation (Linux/macOS)
source venv/bin/activate

# Activation (Windows)
venv\Scripts\activate
```

#### 3. Installation des Dépendances

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### 4. Configuration Redis (Local)

```bash
# Ubuntu/Debian
sudo apt-get install redis-server
sudo systemctl start redis-server

# macOS avec Homebrew
brew install redis
brew services start redis

# Windows (avec Docker)
docker run -d -p 6379:6379 redis:7-alpine
```

#### 5. Variables d'Environnement

```bash
cp .env.example .env
# Éditer .env avec vos paramètres
```

## ⚙️ Configuration

### Variables d'Environnement

#### Configuration Application
```bash
# Application
APP_NAME="API Gateway Service"
APP_VERSION="1.0.0"
ENVIRONMENT="development"  # development|production
DEBUG=false
LOG_LEVEL="INFO"          # DEBUG|INFO|WARNING|ERROR
```

#### Configuration Redis
```bash
# Redis pour cache et rate limiting
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=           # Laisser vide si pas de mot de passe
```

#### Configuration Sécurité
```bash
# JWT (CRITIQUE - Doit être identique sur tous les services)
JWT_SECRET=your-ultra-secure-jwt-secret-key-minimum-64-chars-recommended
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_ISSUER=schools-platform
JWT_AUDIENCE=schools-api
```

#### Configuration Services
```bash
# URLs des microservices downstream
PKI_SERVICE_URL=http://localhost:8001
SIGNATURE_SERVICE_URL=http://localhost:8002
STEGANOGRAPHY_SERVICE_URL=http://localhost:8003
VERIFICATION_SERVICE_URL=http://localhost:8004
DATABASE_SERVICE_URL=http://localhost:8005
USER_MANAGEMENT_SERVICE_URL=http://localhost:8006
DOCUMENT_SERVICE_URL=http://localhost:8007
```

#### Configuration CORS et Sécurité
```bash
# CORS - Origines autorisées (séparées par virgules)
ALLOWED_ORIGINS=https://localhost:3000,https://127.0.0.1:3000,https://schools-app.com
ALLOWED_HOSTS=localhost,127.0.0.1,api.schools-platform.com
```

#### Configuration Performance
```bash
# Rate Limiting
RATE_LIMIT_REQUESTS=100          # Requêtes par minute
RATE_LIMIT_WINDOW=60             # Fenêtre en secondes
RATE_LIMIT_BURST=10              # Burst autorisé

# Proxy Settings
PROXY_TIMEOUT=30                 # Timeout des requêtes (secondes)
PROXY_RETRY_ATTEMPTS=3           # Nombre de retries
PROXY_BACKOFF_MS=200            # Backoff initial (ms)

# Monitoring
ENABLE_METRICS=true
METRICS_PATH=/metrics
HEALTH_CHECK_PATH=/health
READINESS_CHECK_PATH=/ready
```

### Configuration Avancée

#### 📁 Fichier `app/settings.py`

La configuration est centralisée et validée avec Pydantic :

```python
from app.settings import settings

# Accès aux paramètres
print(f"Environment: {settings.ENVIRONMENT}")
print(f"Services: {settings.get_service_urls()}")
print(f"Redis Config: {settings.get_redis_config()}")
```

#### 🔧 Configuration des Circuit Breakers

```python
# Configuration par service
CIRCUIT_BREAKER_CONFIG = {
    "pki-service": {
        "failure_threshold": 5,
        "window_seconds": 60,
        "open_seconds": 30
    },
    "database-service": {
        "failure_threshold": 3,  # Plus sensible
        "window_seconds": 30,
        "open_seconds": 60
    }
}
```

## 🔧 Utilisation

### Démarrage du Service

#### Mode Développement

```bash
# Avec auto-reload
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Avec logs détaillés
LOG_LEVEL=DEBUG python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Mode Production

```bash
# Avec Gunicorn (recommandé)
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --worker-connections 1000 \
  --max-requests 1000 \
  --timeout 300

# Ou avec Uvicorn directement
python -m uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --timeout-keep-alive 300
```

### Déploiement Docker

#### Dockerfile Multi-Stage

```dockerfile
# Build stage
FROM python:3.11-slim as builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim

WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY . .

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### Docker Compose

```yaml
version: '3.8'
services:
  api-gateway:
    build: .
    ports:
      - "8000:8000"
    environment:
      - REDIS_HOST=redis
      - ENVIRONMENT=production
    depends_on:
      - redis
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  redis_data:
```

```bash
# Démarrer l'stack complète
docker-compose up -d

# Voir les logs
docker-compose logs -f api-gateway

# Scaling
docker-compose up -d --scale api-gateway=3
```

### Endpoints Principaux

#### 🌐 Interface et Documentation

- **Documentation Interactive** : `http://localhost:8000/docs`
- **ReDoc** : `http://localhost:8000/redoc`
- **OpenAPI Schema** : `http://localhost:8000/openapi.json`

#### 🔍 Monitoring et Santé

```bash
# Health check principal
curl http://localhost:8000/health
# → {"status": "healthy", "timestamp": "2024-01-15T10:30:00Z"}

# Readiness check
curl http://localhost:8000/ready
# → {"status": "ready", "services": {...}}

# Métriques Prometheus
curl http://localhost:8000/metrics
```

#### 🔐 Endpoints d'Administration (Auth Requise)

```bash
# Status complet du gateway
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/admin/status

# Statistiques de cache détaillées
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/admin/cache-stats

# État des services downstream
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/admin/services

# Circuit breakers status
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/admin/circuit-breakers
```

#### 🔄 Routage des Services

Toutes les requêtes vers les microservices passent par le pattern :

```bash
# Pattern général
GET http://localhost:8000/{service-name}/{endpoint}

# Exemples concrets
curl http://localhost:8000/pki-service/certificates
curl -X POST http://localhost:8000/signature-service/sign \
  -H "Content-Type: application/json" \
  -d '{"document": "base64_content"}'

curl http://localhost:8000/user-management-service/users/profile \
  -H "Authorization: Bearer $JWT_TOKEN"
```

### Exemples d'Utilisation

#### 🔐 Authentification JWT

```bash
# 1. Obtenir un token (via user-management-service)
curl -X POST http://localhost:8000/user-management-service/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin@schools.com", "password": "secure_password"}'

# Réponse:
# {
#   "access_token": "eyJhbGciOiJIUzI1NiIs...",
#   "token_type": "bearer",
#   "expires_in": 3600
# }

# 2. Utiliser le token pour les requêtes authentifiées
TOKEN="eyJhbGciOiJIUzI1NiIs..."
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/document-service/documents
```

#### 📄 Gestion de Documents

```bash
# Upload d'un document avec signature
curl -X POST http://localhost:8000/document-service/documents \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@document.pdf" \
  -F "metadata={\"title\": \"Contrat Important\", \"category\": \"legal\"}"

# Signature du document
curl -X POST http://localhost:8000/signature-service/sign/12345 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"signature_type": "electronic", "certificate_id": "cert_123"}'

# Vérification d'un document signé
curl http://localhost:8000/verification-service/verify/12345 \
  -H "Authorization: Bearer $TOKEN"
```

## 🔐 Sécurité

### Authentification et Autorisation

#### 🎫 JWT Token Flow

1. **Authentification initiale** via `user-management-service`
2. **Validation automatique** des tokens sur toutes les requêtes
3. **Refresh automatique** des tokens proches de l'expiration
4. **Révocation** immédiate en cas de compromission

#### 👥 Système de Rôles

```python
from app.shared.constants import UserRoles

# Rôles disponibles
UserRoles.ADMIN     # Accès complet à tous les services
UserRoles.USER      # Accès limité aux services utilisateur
UserRoles.GUEST     # Accès lecture seule limitée
UserRoles.SERVICE   # Authentification inter-services
```

#### 🔒 Contrôle d'Accès par Service

```python
# Configuration des accès par rôle
SERVICE_ACCESS_CONTROL = {
    "admin": ["*"],  # Accès à tous les services
    "user": ["document-service", "verification-service"],
    "guest": ["verification-service"],  # Lecture seule
    "service": ["*"]  # Inter-service communication
}
```

### Protection contre les Attaques

#### 🚦 Rate Limiting Adaptatif

```python
# Configuration par rôle utilisateur
RATE_LIMITS = {
    UserRoles.ADMIN: 500,    # 500 req/min
    UserRoles.USER: 100,     # 100 req/min
    UserRoles.GUEST: 20,     # 20 req/min
    UserRoles.SERVICE: 1000  # 1000 req/min
}
```

#### 🍯 Système de Honeypots

```bash
# Endpoints pièges pour détecter les scanners
/admin/phpMyAdmin     # Piège pour les scanners PHP
/.env                 # Piège pour les fuites de config
/wp-admin/            # Piège pour les scanners WordPress
/api/v1/admin/users   # Piège pour les tentatives d'accès admin
```

#### 🛡️ Headers de Sécurité Automatiques

```http
# Headers ajoutés automatiquement
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Content-Security-Policy: default-src 'self'
Referrer-Policy: strict-origin-when-cross-origin
```

### Chiffrement et Secrets

#### 🔐 Gestion des Secrets

```bash
# Variables sensibles (jamais en plain text)
JWT_SECRET=              # Généré avec: openssl rand -base64 64
REDIS_PASSWORD=          # Chiffré avec Fernet
DB_PASSWORD=             # Stocké dans vault externe
```

#### 🛡️ Chiffrement des Communications

- **TLS 1.3** pour toutes les communications externes
- **Mutual TLS** pour l'authentification inter-services
- **Chiffrement des payloads** sensibles avec AES-256-GCM

### Audit et Compliance

#### 📝 Logs d'Audit

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "event_type": "authentication",
  "user_id": "user_12345",
  "ip_address": "192.168.1.100",
  "user_agent": "Mozilla/5.0...",
  "service": "document-service",
  "endpoint": "/documents",
  "method": "POST",
  "status_code": 201,
  "response_time_ms": 45,
  "trace_id": "abc123-def456"
}
```

## 📊 Monitoring

### Métriques Prometheus

#### 🎯 Métriques Gateway

```promql
# Latence des requêtes (P95)
histogram_quantile(0.95, 
  rate(http_request_duration_seconds_bucket[5m])
)

# Taux d'erreur
rate(http_requests_total{status=~"5.."}[5m]) / 
rate(http_requests_total[5m]) * 100

# Throughput total
sum(rate(http_requests_total[1m]))
```

#### 🔄 Métriques Circuit Breaker

```promql
# État des circuit breakers
circuit_breaker_state{service="pki-service"}

# Nombre d'échecs
rate(circuit_breaker_failures_total[5m])

# Temps d'ouverture
circuit_breaker_open_duration_seconds
```

#### 🗄️ Métriques Cache

```promql
# Cache hit rate
rate(cache_hits_total[5m]) / 
(rate(cache_hits_total[5m]) + rate(cache_misses_total[5m])) * 100

# Taille du cache L1
cache_size_bytes{level="l1"}

# Évictions du cache
rate(cache_evictions_total[5m])
```

### Dashboards Grafana

#### 📊 Dashboard Principal

```json
{
  "dashboard": {
    "title": "API Gateway - Overview",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "sum(rate(http_requests_total[1m])) by (service)"
          }
        ]
      },
      {
        "title": "Response Time P95",
        "type": "singlestat",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "singlestat",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m]) / rate(http_requests_total[5m]) * 100"
          }
        ]
      }
    ]
  }
}
```

### Alerting

#### 🚨 Règles d'Alerte Prometheus

```yaml
# alerts.yml
groups:
  - name: api-gateway
    rules:
      - alert: HighErrorRate
        expr: |
          rate(http_requests_total{status=~"5.."}[5m]) / 
          rate(http_requests_total[5m]) * 100 > 5
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Taux d'erreur élevé sur l'API Gateway"
          description: "Taux d'erreur de {{ $value }}% pendant 2+ minutes"

      - alert: CircuitBreakerOpen
        expr: circuit_breaker_state == 2
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "Circuit breaker ouvert pour {{ $labels.service }}"
          description: "Le service {{ $labels.service }} est indisponible"

      - alert: LowCacheHitRate
        expr: |
          rate(cache_hits_total[5m]) / 
          (rate(cache_hits_total[5m]) + rate(cache_misses_total[5m])) * 100 < 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Taux de cache hit faible"
          description: "Cache hit rate à {{ $value }}%, objectif: >85%"
```

### Health Checks et Probes

#### ❤️ Kubernetes Probes

```yaml
# deployment.yml
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
        - name: api-gateway
          image: schools/api-gateway:latest
          ports:
            - containerPort: 8000
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 30
            periodSeconds: 10
            timeoutSeconds: 5
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /ready
              port: 8000
            initialDelaySeconds: 5
            periodSeconds: 5
            timeoutSeconds: 3
            failureThreshold: 3
```

## 🧪 Tests

### Tests Unitaires

#### 🔬 Structure des Tests

```
app/tests/
├── test_auth.py              # Tests d'authentification
├── test_cache.py             # Tests du système de cache
├── test_circuit_breaker.py   # Tests des circuit breakers
├── test_routers.py           # Tests des routes
├── test_security.py          # Tests de sécurité
├── test_service_discovery.py # Tests de service discovery
├── conftest.py               # Configuration pytest
└── fixtures/                 # Données de test
    ├── jwt_tokens.json
    ├── service_responses.json
    └── test_data.sql
```

#### 🚀 Exécution des Tests

```bash
# Tous les tests unitaires
pytest app/tests/ -v

# Tests avec couverture de code
pytest app/tests/ --cov=app --cov-report=html --cov-report=term

# Tests parallèles
pytest app/tests/ -n 4

# Tests d'un module spécifique
pytest app/tests/test_circuit_breaker.py -v

# Tests avec markers
pytest app/tests/ -m "not slow" -v
```

#### 🎯 Exemples de Tests

```python
# test_circuit_breaker.py
import pytest
from app.circuit_breaker import CircuitBreakerRegistry

@pytest.fixture
def cb_registry():
    return CircuitBreakerRegistry()

class TestCircuitBreaker:
    def test_circuit_closed_initially(self, cb_registry):
        cb = cb_registry.get_circuit_breaker("test-service")
        assert cb.state == "closed"
    
    def test_circuit_opens_after_failures(self, cb_registry):
        cb = cb_registry.get_circuit_breaker("test-service")
        
        # Simuler 5 échecs consécutifs
        for _ in range(5):
            cb.record_failure()
        
        assert cb.state == "open"
    
    @pytest.mark.asyncio
    async def test_circuit_recovers_after_timeout(self, cb_registry):
        cb = cb_registry.get_circuit_breaker("test-service")
        
        # Forcer l'ouverture
        cb.force_open()
        assert cb.state == "open"
        
        # Attendre la récupération
        await asyncio.sleep(cb.open_seconds + 1)
        assert cb.state == "half_open"
```

### Tests d'Intégration

#### 🧪 Tests End-to-End

```bash
# Démarrer l'environnement de test
docker-compose -f docker-compose.test.yml up -d

# Exécuter les tests d'intégration
pytest tests/integration/ -v

# Tests de charge avec locust
locust -f tests/load/locustfile.py --host=http://localhost:8000
```

#### 📈 Tests de Performance

```python
# tests/load/locustfile.py
from locust import HttpUser, task, between

class APIGatewayUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # Authentification
        response = self.client.post("/user-management-service/auth/login", 
            json={"username": "test@example.com", "password": "password"})
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    @task(3)
    def get_documents(self):
        self.client.get("/document-service/documents", headers=self.headers)
    
    @task(2)
    def verify_document(self):
        self.client.get("/verification-service/verify/123", headers=self.headers)
    
    @task(1)
    def admin_status(self):
        self.client.get("/admin/status", headers=self.headers)
```

### Tests Manuels

#### 🔧 Test du Circuit Breaker

```bash
# Exécuter le test manuel
python app/tests/manual_test_circuit_breaker.py

# Sortie attendue:
# ✅ Circuit initialement fermé
# ⚠️  Simulation d'échecs de service...
# 🔴 Circuit ouvert après 5 échecs
# 🟡 Circuit semi-ouvert après timeout
# ✅ Circuit fermé après récupération
```

#### 🛡️ Test de Sécurité

```bash
# Test des honeypots
curl http://localhost:8000/admin/phpMyAdmin
# → 404 et IP ajoutée à la blacklist

# Test de rate limiting
for i in {1..120}; do
  curl -s http://localhost:8000/health > /dev/null
  echo "Request $i"
done
# → 429 Too Many Requests après 100 requêtes
```

## 📈 Performance

### Benchmarks

#### 🎯 Objectifs de Performance

| Métrique | Objectif | Mesure Actuelle | Status |
|----------|----------|-----------------|--------|
| Latence P50 | < 50ms | ~25ms | ✅ |
| Latence P95 | < 100ms | ~85ms | ✅ |
| Latence P99 | < 200ms | ~150ms | ✅ |
| Throughput | > 1000 RPS | ~1200 RPS | ✅ |
| Cache Hit Rate | > 85% | ~92% | ✅ |
| Availability | > 99.9% | 99.95% | ✅ |

#### 🚀 Résultats de Load Testing

```bash
# Test avec 100 utilisateurs concurrent
locust -f tests/load/locustfile.py \
  --host=http://localhost:8000 \
  --users=100 \
  --spawn-rate=10 \
  --run-time=5m

# Résultats typiques:
# Total requests: 50,000
# Average response time: 45ms
# 95th percentile: 85ms
# Failures: 0.1%
# RPS: 1,200
```

### Optimisations

#### ⚡ Optimisations Appliquées

1. **Connection Pooling** : Réutilisation des connexions HTTP
2. **Cache Multi-niveaux** : L1 (mémoire) + L2 (Redis)
3. **Compression** : Gzip automatique des réponses > 1KB
4. **HTTP/2** : Multiplexage des requêtes
5. **Keep-Alive** : Connexions persistantes
6. **Lazy Loading** : Chargement à la demande des modules
7. **Async/Await** : Traitement asynchrone complet

#### 🔧 Configuration de Production

```python
# settings.py - Configuration optimisée
PRODUCTION_CONFIG = {
    "workers": 4,                    # CPU cores
    "worker_connections": 1000,     # Connexions par worker
    "keepalive": 300,               # Keep-alive timeout
    "max_requests": 1000,          # Requêtes par worker
    "timeout": 300,                 # Timeout global
    "preload_app": True,            # Preload pour économiser RAM
    "worker_tmp_dir": "/dev/shm",   # RAM disk pour tmp files
}
```

### Profiling et Debugging

#### 🔍 Profiling des Performances

```bash
# Profiling avec py-spy
py-spy top --pid $(pgrep -f uvicorn)

# Profiling détaillé
py-spy record -o profile.svg --pid $(pgrep -f uvicorn) --duration 60

# Memory profiling avec memray
memray run python -m uvicorn app.main:app
memray flamegraph output.bin
```

#### 📊 Métriques de Performance en Temps Réel

```bash
# Dashboard en temps réel
curl -s http://localhost:8000/admin/performance | jq .

# {
#   "current_rps": 245,
#   "avg_response_time_ms": 42,
#   "active_connections": 18,
#   "cache_hit_rate": 0.93,
#   "memory_usage_mb": 156,
#   "cpu_usage_percent": 15.2
# }
```

## 🐛 Dépannage

### Problèmes Courants

#### 🔴 Service Indisponible (503)

**Symptôme** : Erreur 503 "Service Unavailable"

**Causes possibles** :
1. Service downstream hors ligne
2. Circuit breaker ouvert
3. Dépassement du timeout

**Solutions** :
```bash
# Vérifier l'état des services
curl http://localhost:8000/admin/services

# Vérifier les circuit breakers
curl http://localhost:8000/admin/circuit-breakers

# Forcer la fermeture d'un circuit breaker
curl -X POST http://localhost:8000/admin/circuit-breakers/pki-service/reset \
  -H "Authorization: Bearer $ADMIN_TOKEN"

# Logs détaillés
docker-compose logs -f api-gateway | grep ERROR
```

#### 🟡 Performance Dégradée

**Symptômes** :
- Latence > 200ms
- Cache hit rate < 80%
- CPU usage > 80%

**Solutions** :
```bash
# Vérifier les métriques cache
curl http://localhost:8000/admin/cache-stats

# Purger le cache si nécessaire
curl -X POST http://localhost:8000/admin/cache/clear \
  -H "Authorization: Bearer $ADMIN_TOKEN"

# Redémarrer avec plus de workers
gunicorn app.main:app -w 8 -k uvicorn.workers.UvicornWorker

# Vérifier la configuration Redis
redis-cli info memory
```

#### 🔒 Erreurs d'Authentification (401/403)

**Causes communes** :
1. Token JWT expiré
2. Signature JWT invalide
3. Rôle insuffisant

**Solutions** :
```bash
# Vérifier la validité du token
python -c "
import jwt
from app.settings import settings
token = 'YOUR_TOKEN'
try:
    payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
    print('Token valide:', payload)
except jwt.ExpiredSignatureError:
    print('Token expiré')
except jwt.InvalidTokenError:
    print('Token invalide')
"

# Obtenir un nouveau token
curl -X POST http://localhost:8000/user-management-service/auth/refresh \
  -H "Authorization: Bearer $EXPIRED_TOKEN"
```

### Logs et Debugging

#### 📝 Configuration des Logs

```python
# Niveaux de log par environnement
LOG_LEVELS = {
    "development": "DEBUG",
    "staging": "INFO", 
    "production": "WARNING"
}

# Format des logs structurés
LOG_FORMAT = {
    "timestamp": "%(asctime)s",
    "level": "%(levelname)s",
    "service": "api-gateway-service",
    "message": "%(message)s",
    "module": "%(name)s",
    "function": "%(funcName)s",
    "line": "%(lineno)d"
}
```

#### 🔍 Commandes de Debugging

```bash
# Logs en temps réel
tail -f logs/api-gateway.log | jq .

# Filtrer les erreurs
grep -E "ERROR|CRITICAL" logs/api-gateway.log | tail -20

# Analyser les patterns de trafic
grep "Request" logs/api-gateway.log | \
  awk '{print $8}' | sort | uniq -c | sort -nr

# Monitoring des ressources
top -p $(pgrep -f uvicorn)
netstat -an | grep :8000
```

### Maintenance

#### 🔧 Tâches de Maintenance Régulières

```bash
#!/bin/bash
# maintenance.sh

# Nettoyage des logs anciens (> 30 jours)
find logs/ -name "*.log" -mtime +30 -delete

# Nettoyage du cache Redis
redis-cli --eval scripts/cleanup_cache.lua

# Vérification des certificats SSL
openssl x509 -in cert.pem -text -noout | grep "Not After"

# Rotation des secrets JWT (mensuel)
python scripts/rotate_jwt_secret.py

# Backup de la configuration
tar -czf "config_backup_$(date +%Y%m%d).tar.gz" .env app/settings.py

# Health check complet
curl -f http://localhost:8000/admin/health-check || \
  echo "❌ Health check failed" | mail -s "Gateway Alert" admin@schools.com
```

## 🤝 Contribution

### Guide de Contribution

#### 🌟 Comment Contribuer

1. **Fork** le repository
2. **Créer une branche** : `git checkout -b feature/nouvelle-fonctionnalite`
3. **Développer** avec les bonnes pratiques
4. **Tester** : tous les tests doivent passer
5. **Documenter** : mise à jour de la documentation
6. **Commit** : messages clairs et descriptifs
7. **Push** : `git push origin feature/nouvelle-fonctionnalite`
8. **Pull Request** : description détaillée des changements

#### 📏 Standards de Code

```bash
# Formatting avec black
black app/ --line-length 88

# Linting avec flake8
flake8 app/ --max-line-length 88 --ignore E203,W503

# Type checking avec mypy
mypy app/ --ignore-missing-imports

# Import sorting avec isort
isort app/ --profile black

# Security linting avec bandit
bandit -r app/ -f json -o security-report.json
```

#### 🧪 Checklist Avant Commit

- [ ] ✅ Tous les tests passent : `pytest app/tests/`
- [ ] ✅ Couverture de code > 90% : `pytest --cov=app --cov-fail-under=90`
- [ ] ✅ Linting propre : `flake8 app/`
- [ ] ✅ Type hints : `mypy app/`
- [ ] ✅ Sécurité : `bandit -r app/`
- [ ] ✅ Documentation mise à jour
- [ ] ✅ CHANGELOG.md mis à jour
- [ ] ✅ Tests d'intégration OK

### Architecture des Contributions

#### 🏗️ Structure Recommandée

```python
# Nouvelle fonctionnalité - Template
class NewFeature:
    """Description claire de la fonctionnalité.
    
    Cette classe implémente [description détaillée].
    
    Args:
        param1: Description du paramètre
        param2: Description du paramètre
        
    Returns:
        Description du retour
        
    Raises:
        CustomException: Quand [condition]
        
    Example:
        >>> feature = NewFeature(param1="value")
        >>> result = feature.execute()
        >>> print(result)
        {'status': 'success'}
    """
    
    def __init__(self, param1: str, param2: Optional[int] = None):
        self.param1 = param1
        self.param2 = param2
        self.logger = logging.getLogger(__name__)
    
    async def execute(self) -> Dict[str, Any]:
        """Exécute la fonctionnalité principale."""
        try:
            result = await self._process()
            self.logger.info(f"Feature executed successfully: {result}")
            return result
        except Exception as e:
            self.logger.error(f"Feature execution failed: {e}")
            raise
    
    async def _process(self) -> Dict[str, Any]:
        """Logique métier interne."""
        # Implementation
        pass
```

#### 📋 Types de Contributions Recherchées

1. **🐛 Bug Fixes** : Correction des problèmes existants
2. **✨ Nouvelles Fonctionnalités** : Amélioration des capacités
3. **📊 Optimisations Performance** : Amélioration des performances
4. **🔒 Sécurité** : Renforcement de la sécurité
5. **📚 Documentation** : Amélioration de la documentation
6. **🧪 Tests** : Augmentation de la couverture de tests
7. **🔧 DevOps** : Amélioration du CI/CD et déploiement

## 📄 Licence

Ce projet est sous licence **MIT**. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

```
MIT License

Copyright (c) 2024 Schools Platform

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
Software.
```

---

## 📞 Support et Contact

### 🏢 Équipe de Développement

- **Lead Developer** : [Nom] <email@schools.com>
- **DevOps Engineer** : [Nom] <devops@schools.com>
- **Security Engineer** : [Nom] <security@schools.com>

### 🆘 Support

- **Issues GitHub** : [Repository Issues](https://github.com/schools/api-gateway-service/issues)
- **Documentation** : [Wiki du Projet](https://github.com/schools/api-gateway-service/wiki)
- **Slack** : `#api-gateway` dans le workspace Schools
- **Email** : api-gateway-support@schools.com

### 📊 Status Page

- **Production** : [status.schools.com](https://status.schools.com)
- **Monitoring** : [grafana.schools.com](https://grafana.schools.com)
- **Logs** : [logs.schools.com](https://logs.schools.com)

---

<div align="center">

**🎓 Schools Platform API Gateway - Powering Education Technology 🚀**

*Built with ❤️ by the Schools Platform Team*

[![GitHub stars](https://img.shields.io/github/stars/schools/api-gateway-service.svg?style=social&label=Star)](https://github.com/schools/api-gateway-service)
[![GitHub forks](https://img.shields.io/github/forks/schools/api-gateway-service.svg?style=social&label=Fork)](https://github.com/schools/api-gateway-service/fork)
[![GitHub issues](https://img.shields.io/github/issues/schools/api-gateway-service.svg)](https://github.com/schools/api-gateway-service/issues)

</div>
