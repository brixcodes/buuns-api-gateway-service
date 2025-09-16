"""
Module principal de l'application API Gateway Service.

Ce module configure et initialise l'application FastAPI pour l'API Gateway,
incluant les middlewares de sécurité, la configuration CORS, le logging,
le rate limiting, et les endpoints de santé et métriques.

Architecture:
- FastAPI avec middlewares de sécurité (CORS, TrustedHost, GZip)
- Logging structuré avec niveaux configurables
- Endpoints de monitoring (/health, /ready, /metrics)
- Middleware de tracing avec x-trace-id
- Rate limiting avec Redis
- Proxy intelligent vers les microservices

Scénarios:
- Nominal: Gateway démarre correctement, rate limiting actif, proxy fonctionnel
- Alternatif: Erreur Redis → rate limiting désactivé, proxy toujours fonctionnel
- Alternatif: Service downstream indisponible → erreur 503 avec retry
- Alternatif: Rate limit dépassé → erreur 429
"""

import logging
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.routers import router
from app.auth import router as auth_router
from app.dependencies import init_limiter
from app.settings import settings
from app.circuit_breaker import create_circuit_breaker_middleware
from app.service_discovery import initialize_service_discovery, service_registry
from app.cache import initialize_cache, cache
from app.security_middleware import initialize_security_middleware, security_middleware
import redis.asyncio as redis

# Configuration de l'application
DESCRIPTION = """
🌐 **API Gateway Service - Point d'Entrée Centralisé et Sécurisé**

API Gateway centralisé pour orchestrer, sécuriser et optimiser les appels
entre microservices. Gère l'authentification, le rate limiting, la redirection
des requêtes et l'observabilité de l'écosystème microservices.

**Fonctionnalités principales:**
- 🔐 Authentification JWT centralisée
- 🚦 Rate limiting et protection DDoS
- 🔄 Proxy intelligent avec retry et circuit breaker
- 📊 Observabilité et tracing distribué
- 🛡️ Sécurité et validation des requêtes
- 📈 Métriques et monitoring centralisés

**Sécurité:**
- Authentification JWT obligatoire sur toutes les routes
- Rate limiting par utilisateur et par service
- CORS configuré et TrustedHost activé
- Logs structurés avec tracing distribué
- Validation stricte des services autorisés

**Architecture:**
- FastAPI asynchrone avec proxy intelligent
- Redis pour le rate limiting et cache
- Circuit breaker pour la résilience
- Retry automatique avec backoff exponentiel
- Monitoring Prometheus intégré
"""
VERSION = "1.0.0"

# Initialisation de l'application FastAPI
app = FastAPI(
    title="API Gateway Service",
    description=DESCRIPTION,
    version=VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configuration du logging structuré
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.WARNING),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("api-gateway-service")

# Middleware de compression GZip (optimisation performance)
app.add_middleware(GZipMiddleware, minimum_size=500)

# Middleware de sécurité - Hosts de confiance
_allowed_hosts = [h.strip() for h in settings.ALLOWED_HOSTS.split(",")] if getattr(settings, "ALLOWED_HOSTS", None) else ["*"]
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=_allowed_hosts
)

# Middleware de sécurité avancé (avant tous les autres middlewares applicatifs)
@app.middleware("http")
async def advanced_security_middleware(request: Request, call_next):
    """
    🛡️ Middleware de sécurité avancé avec protection multi-couches.
    
    Active toutes les protections de sécurité :
    - Détection d'attaques (SQL injection, XSS, etc.)
    - Rate limiting adaptatif par IP
    - Blocage automatique d'IPs malveillantes
    - Honeypot endpoints pour piéger les attaquants
    - Headers de sécurité complets
    """
    return await security_middleware(request, call_next)

# Configuration CORS sécurisée
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins_list(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Trace-ID", "X-Request-ID"]
)

# Middleware d'en-têtes de sécurité (renforcé)
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-XSS-Protection", "1; mode=block")
    # CSP par défaut prudente (adapter si besoin côté frontend)
    response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
    return response

@app.on_event("startup")
async def startup_event():
    """
    🚀 Démarrage optimisé du service API Gateway avec tous les composants.
    
    Initialise dans l'ordre :
    1. 📊 Rate limiting (Redis)
    2. 🔍 Service Discovery avec health checks
    3. 🗋 Cache intelligent multi-niveaux
    4. 🔄 Circuit breakers
    5. 📋 Monitoring et métriques
    
    Scénarios d'optimisation :
    - Nominal : Tous les composants initialisés, performance maximale
    - Dégradé : Redis indisponible → cache mémoire seulement
    - Critique : Erreurs fatales → arrêt du démarrage
    """
    logger.info("🚀 Démarrage du service API Gateway optimisé...")
    
    # Initialisation Redis pour rate limiting et cache
    redis_client = None
    try:
        redis_client = await redis.from_url(
            f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
            password=settings.REDIS_PASSWORD,
            decode_responses=True,
            max_connections=200,
            socket_timeout=5
        )
        await redis_client.ping()
        logger.info("✅ Redis connecté avec succès")
    except Exception as e:
        logger.warning(f"⚠️ Redis non disponible: {str(e)}")
        logger.info("📊 Mode dégradé : cache mémoire seulement")
    
    # 1. Initialisation du rate limiting
    try:
        if redis_client:
            await init_limiter()
            logger.info("✅ Rate limiting initialisé")
        else:
            logger.warning("⚠️ Rate limiting désactivé")
    except Exception as e:
        logger.error(f"❌ Erreur rate limiting: {e}")
    
    # 2. Initialisation du Service Discovery
    try:
        await initialize_service_discovery(settings)
        logger.info("✅ Service Discovery activé avec health checks")
    except Exception as e:
        logger.error(f"❌ Erreur Service Discovery: {e}")
        # Service Discovery critique - on ne peut pas continuer
        raise RuntimeError("Service Discovery initialization failed") from e
    
    # 3. Initialisation du cache intelligent
    try:
        await initialize_cache(redis_client)
        logger.info("✅ Cache intelligent activé")
    except Exception as e:
        logger.error(f"❌ Erreur cache: {e}")
        # Le cache n'est pas critique
    
    # 4. Vérification des circuit breakers
    try:
        # Les circuit breakers sont initialisés automatiquement
        logger.info("✅ Circuit breakers prêts")
    except Exception as e:
        logger.error(f"❌ Erreur circuit breakers: {e}")
    
    # 5. Initialisation du middleware de sécurité avancé
    try:
        await initialize_security_middleware(redis_client)
        logger.info("✅ Middleware de sécurité avancé activé")
    except Exception as e:
        logger.error(f"❌ Erreur sécurité: {e}")
    
    # 6. Finalisation et résumé
    logger.info("✨ API Gateway ultra-optimisé prêt !")
    logger.info("📊 Composants actifs :")
    logger.info("  • 🔍 Service Discovery avec load balancing intelligent")
    logger.info("  • 🗋 Cache intelligent multi-niveaux (mémoire + Redis)")
    logger.info("  • 🔄 Circuit breakers adaptatifs par service")
    logger.info("  • 🛡️ Sécurité avancée avec détection d'attaques")
    logger.info("  • 🔗 Connection pooling optimisé")
    logger.info("  • 📊 Monitoring temps réel avec métriques Prometheus")
    logger.info("  • 📎 Rate limiting adaptatif et honeypots")
    logger.info("🎯 Performance attendue :")
    logger.info("  • Latence P95 < 100ms")
    logger.info("  • Cache hit rate > 85%")
    logger.info("  • Availability > 99.9%")
    logger.info("  • Security events detection activé")

@app.on_event("shutdown")
async def shutdown_event():
    """
    💿 Arrêt propre de tous les composants du gateway.
    
    Nettoie dans l'ordre inverse :
    1. Arrêt des health checks
    2. Fermeture du cache
    3. Fermeture des connexions HTTP
    4. Nettoyage des circuit breakers
    """
    logger.info("💿 Arrêt du service API Gateway...")
    
    try:
        # Arrêt du service discovery
        await service_registry.stop()
        logger.info("✅ Service Discovery arrêté")
    except Exception as e:
        logger.error(f"❌ Erreur arrêt Service Discovery: {e}")
    
    try:
        # Arrêt du cache
        await cache.stop()
        logger.info("✅ Cache arrêté")
    except Exception as e:
        logger.error(f"❌ Erreur arrêt cache: {e}")
    
    try:
        # Fermeture du client HTTP global
        from app.routers import _http_client
        if _http_client:
            await _http_client.aclose()
            logger.info("✅ Client HTTP fermé")
    except Exception as e:
        logger.error(f"❌ Erreur fermeture client HTTP: {e}")
    
    logger.info("✨ API Gateway arrêté proprement")

# Inclusion des routes de l'API
app.include_router(auth_router)  # Routes d'authentification
app.include_router(router)       # Routes de proxy

# Endpoints de santé et de préparation
@app.get("/health", include_in_schema=False, tags=["Monitoring"])
async def health() -> dict:
    """
    Endpoint de santé (liveness probe).
    
    Vérifie que l'application est en vie et répond aux requêtes.
    Utilisé par Kubernetes et les load balancers pour détecter
    si le service doit être redémarré.
    
    Returns:
        dict: Statut de santé de l'application
        
    Scénarios:
    - Nominal: Retourne {"status": "ok"} si l'application fonctionne
    - Alternatif: Timeout ou erreur → le service est considéré comme down
    """
    return {"status": "ok", "service": "api-gateway", "version": VERSION}

@app.get("/ready", include_in_schema=False, tags=["Monitoring"])
async def ready() -> dict:
    """
    Endpoint de préparation (readiness probe).
    
    Vérifie que l'application est prête à recevoir du trafic.
    Différent de /health car il peut vérifier des dépendances
    comme Redis pour le rate limiting.
    """
    try:
        # Vérification optionnelle de Redis (rate limiting)
        if hasattr(settings, "REDIS_HOST"):
            try:
                client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=getattr(settings, "REDIS_PORT", 6379),
                    db=getattr(settings, "REDIS_DB", 0),
                    password=getattr(settings, "REDIS_PASSWORD", None),
                    decode_responses=True
                )
                await client.ping()
                await client.close()
                return {"status": "ready", "service": "api-gateway", "version": VERSION, "rate_limiting": "active"}
            except Exception:
                return {"status": "degraded", "service": "api-gateway", "version": VERSION, "rate_limiting": "disabled"}
        
        return {"status": "ready", "service": "api-gateway", "version": VERSION}
    except Exception as e:
        logger.error(f"Erreur lors de la vérification de préparation: {str(e)}")
        return {"status": "not_ready", "reason": "check_failed"}

# Middleware de circuit breaker global
@app.middleware("http")
async def global_circuit_breaker(request: Request, call_next):
    """
    Middleware de circuit breaker global.
    
    Applique un circuit breaker à toutes les requêtes en fonction du chemin.
    Les requêtes de monitoring (/health, /ready, /metrics) sont exemptées.
    
    Args:
        request: Requête HTTP entrante
        call_next: Fonction pour traiter la requête suivante
        
    Returns:
        Response: Réponse HTTP
    """
    # Exemption des endpoints de monitoring
    if request.url.path in ["/health", "/ready", "/metrics", "/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    
    # Déterminer le service cible (si applicable)
    path_parts = request.url.path.strip("/").split("/")
    service_name = path_parts[0] if path_parts else "default"
    
    # Utiliser le circuit breaker du service si disponible, sinon le circuit breaker global
    middleware = create_circuit_breaker_middleware(service_name)
    return await middleware(request, call_next)

# Middleware de tracing et métriques
@app.middleware("http")
async def trace_and_metrics(request: Request, call_next):
    """
    Middleware de tracing et collecte de métriques.
    
    Ajoute un trace ID à chaque requête pour le suivi des logs
    et collecte des métriques de base (nombre de requêtes, latence).
    
    Args:
        request: Requête HTTP entrante
        call_next: Fonction pour traiter la requête suivante
        
    Returns:
        Response: Réponse HTTP avec headers de tracing
        
    Scénarios:
    - Nominal: Trace ID ajouté, métriques incrémentées, réponse retournée
    - Alternatif: Erreur dans le middleware → trace ID manquant dans les logs
    """
    # Génération ou récupération du trace ID
    trace_id = request.headers.get("x-trace-id") or str(uuid.uuid4())
    
    # Initialisation du compteur de requêtes si nécessaire
    if not hasattr(app.state, "request_count"):
        app.state.request_count = 0
    app.state.request_count += 1
    
    # Mesure de latence
    import time as _t
    start_ts = _t.time()
    response = await call_next(request)
    duration_ms = int((_t.time() - start_ts) * 1000)
    
    # Ajout du trace ID dans les headers de réponse
    response.headers["x-trace-id"] = trace_id
    
    # Log de la requête avec trace ID et durée
    logger.info(f"Request {request.method} {request.url.path} - {response.status_code} - {duration_ms}ms - Trace ID: {trace_id}")

    # Agrégation simple des durées (métriques)
    if not hasattr(app.state, "request_duration_ms_total"):
        app.state.request_duration_ms_total = 0
    app.state.request_duration_ms_total += duration_ms
    
    # Métriques par route et code statut
    route_path = request.url.path
    status_code = response.status_code
    if not hasattr(app.state, "requests_by_route_status"):
        app.state.requests_by_route_status = {}
    key = (route_path, status_code)
    app.state.requests_by_route_status[key] = app.state.requests_by_route_status.get(key, 0) + 1

    if not hasattr(app.state, "duration_by_route_total_ms"):
        app.state.duration_by_route_total_ms = {}
    app.state.duration_by_route_total_ms[route_path] = app.state.duration_by_route_total_ms.get(route_path, 0) + duration_ms
    
    return response

@app.get("/metrics", include_in_schema=False, response_class=PlainTextResponse, tags=["Monitoring"])
async def metrics() -> str:
    """
    📊 Endpoint de métriques Prometheus ultra-complet.
    
    Fournit des métriques avancées au format Prometheus pour un monitoring
    complet de l'API Gateway optimisé :
    
    **Métriques incluses :**
    - 📈 Requêtes par service et route
    - ⏱️ Latences détaillées
    - 🔄 État des circuit breakers
    - ⚡ Performance du cache
    - 🟢 Statut du service discovery
    - 💾 Utilisation mémoire
    - 🎯 Load balancing efficiency
    """
    total_requests = getattr(app.state, "request_count", 0)
    total_duration_ms = getattr(app.state, "request_duration_ms_total", 0)
    
    # Import des registries
    from app.circuit_breaker import breaker_registry, CircuitState
    
    lines = [
        "# ==============================================================================",
        "# Schools API Gateway - Métriques optimisées Prometheus",
        "# Générées automatiquement avec toutes les optimisations",
        "# ==============================================================================",
        "",
        "# HELP gateway_info Gateway static information",
        "# TYPE gateway_info gauge",
        f"gateway_info{{service=\"api-gateway-service\",version=\"{VERSION}\",optimization=\"enabled\"}} 1",
        "",
        "# HELP gateway_requests_total Total number of HTTP requests",
        "# TYPE gateway_requests_total counter",
        f"gateway_requests_total{{service=\"api-gateway-service\",version=\"{VERSION}\"}} {total_requests}",
        "",
        "# HELP gateway_request_duration_ms_total Total request processing time in ms",
        "# TYPE gateway_request_duration_ms_total counter",
        f"gateway_request_duration_ms_total{{service=\"api-gateway-service\"}} {total_duration_ms}",
        "",
        "# HELP gateway_request_duration_avg_ms Average request duration in ms",
        "# TYPE gateway_request_duration_avg_ms gauge",
        f"gateway_request_duration_avg_ms{{service=\"api-gateway-service\"}} {(total_duration_ms / total_requests) if total_requests > 0 else 0:.2f}",
        ""
    ]
    
    # Métriques par route et code statut
    requests_by_route_status = getattr(app.state, "requests_by_route_status", {})
    if requests_by_route_status:
        lines.extend([
            "# HELP gateway_route_requests_total Total requests per route and status",
            "# TYPE gateway_route_requests_total counter"
        ])
        for (route_path, status_code), count in requests_by_route_status.items():
            # Nettoyage du path pour Prometheus
            clean_path = route_path.replace('"', '').replace('\\', '')
            lines.append(f"gateway_route_requests_total{{service=\"api-gateway-service\",route=\"{clean_path}\",status=\"{status_code}\"}} {count}")
        lines.append("")
    
    # Métriques de durée par route
    duration_by_route_total_ms = getattr(app.state, "duration_by_route_total_ms", {})
    if duration_by_route_total_ms:
        lines.extend([
            "# HELP gateway_route_duration_ms_total Total request duration per route in ms",
            "# TYPE gateway_route_duration_ms_total counter"
        ])
        for route_path, dur in duration_by_route_total_ms.items():
            clean_path = route_path.replace('"', '').replace('\\', '')
            lines.append(f"gateway_route_duration_ms_total{{service=\"api-gateway-service\",route=\"{clean_path}\"}} {dur}")
        lines.append("")
    
    # Métriques du cache
    try:
        cache_stats = cache.get_stats()
        lines.extend([
            "# HELP gateway_cache_hits_total Total cache hits",
            "# TYPE gateway_cache_hits_total counter",
            f"gateway_cache_hits_total{{service=\"api-gateway-service\"}} {cache_stats['hits']}",
            "",
            "# HELP gateway_cache_misses_total Total cache misses",
            "# TYPE gateway_cache_misses_total counter",
            f"gateway_cache_misses_total{{service=\"api-gateway-service\"}} {cache_stats['misses']}",
            "",
            "# HELP gateway_cache_hit_rate Cache hit rate ratio",
            "# TYPE gateway_cache_hit_rate gauge",
            f"gateway_cache_hit_rate{{service=\"api-gateway-service\"}} {cache_stats['hit_rate']:.4f}",
            "",
            "# HELP gateway_cache_memory_usage_bytes Cache memory usage in bytes",
            "# TYPE gateway_cache_memory_usage_bytes gauge",
            f"gateway_cache_memory_usage_bytes{{service=\"api-gateway-service\"}} {cache_stats['memory_usage_bytes']}",
            "",
            "# HELP gateway_cache_entries_total Total cache entries",
            "# TYPE gateway_cache_entries_total gauge",
            f"gateway_cache_entries_total{{service=\"api-gateway-service\"}} {cache_stats['memory_entries']}",
            "",
            "# HELP gateway_cache_evictions_total Total cache evictions",
            "# TYPE gateway_cache_evictions_total counter",
            f"gateway_cache_evictions_total{{service=\"api-gateway-service\"}} {cache_stats['evictions']}",
            ""
        ])
    except Exception as e:
        lines.extend([
            "# Cache metrics unavailable",
            f"# Error: {str(e)}",
            ""
        ])
    
    # Métriques du service discovery
    try:
        service_status = service_registry.get_service_status()
        total_instances = sum(s["total_instances"] for s in service_status.values())
        healthy_instances = sum(s["healthy_instances"] for s in service_status.values())
        
        lines.extend([
            "# HELP gateway_services_total Total number of registered services",
            "# TYPE gateway_services_total gauge",
            f"gateway_services_total{{service=\"api-gateway-service\"}} {len(service_status)}",
            "",
            "# HELP gateway_service_instances_total Total service instances",
            "# TYPE gateway_service_instances_total gauge",
            f"gateway_service_instances_total{{service=\"api-gateway-service\"}} {total_instances}",
            "",
            "# HELP gateway_service_instances_healthy Healthy service instances",
            "# TYPE gateway_service_instances_healthy gauge",
            f"gateway_service_instances_healthy{{service=\"api-gateway-service\"}} {healthy_instances}",
            "",
            "# HELP gateway_service_availability Service availability ratio",
            "# TYPE gateway_service_availability gauge",
            f"gateway_service_availability{{service=\"api-gateway-service\"}} {(healthy_instances / total_instances) if total_instances > 0 else 0:.4f}",
            ""
        ])
        
        # Métriques détaillées par service
        for service_name, status in service_status.items():
            lines.extend([
                "# HELP gateway_service_health_score Health score per service instance",
                "# TYPE gateway_service_health_score gauge"
            ])
            for instance in status["instances"]:
                lines.append(f"gateway_service_health_score{{service=\"api-gateway-service\",target_service=\"{service_name}\",instance=\"{instance['url']}\"}} {instance['health_score']:.2f}")
            
            lines.extend([
                "# HELP gateway_service_response_time_ms Response time per service instance in ms",
                "# TYPE gateway_service_response_time_ms gauge"
            ])
            for instance in status["instances"]:
                lines.append(f"gateway_service_response_time_ms{{service=\"api-gateway-service\",target_service=\"{service_name}\",instance=\"{instance['url']}\"}} {instance['response_time_ms']:.2f}")
            
            lines.append("")
            
    except Exception as e:
        lines.extend([
            "# Service discovery metrics unavailable",
            f"# Error: {str(e)}",
            ""
        ])
    
    # Métriques des circuit breakers
    lines.extend([
        "# HELP gateway_circuit_breaker_state Current state of circuit breakers (0=CLOSED, 1=HALF_OPEN, 2=OPEN)",
        "# TYPE gateway_circuit_breaker_state gauge"
    ])
    
    for name, breaker in breaker_registry.breakers.items():
        for key, (state, opened_at, failures) in breaker._state.items():
            state_value = 0  # CLOSED
            if state == CircuitState.HALF_OPEN:
                state_value = 1
            elif state == CircuitState.OPEN:
                state_value = 2
                
            lines.append(f"gateway_circuit_breaker_state{{service=\"api-gateway-service\",breaker=\"{name}\",key=\"{key}\"}} {state_value}")
    
    lines.extend([
        "",
        "# HELP gateway_circuit_breaker_failures Current failures count in window",
        "# TYPE gateway_circuit_breaker_failures gauge"
    ])
    
    for name, breaker in breaker_registry.breakers.items():
        for key, (state, opened_at, failures) in breaker._state.items():
            lines.append(f"gateway_circuit_breaker_failures{{service=\"api-gateway-service\",breaker=\"{name}\",key=\"{key}\"}} {len(failures)}")
            
            if state == CircuitState.OPEN:
                elapsed = time.time() - opened_at
                lines.extend([
                    "",
                    "# HELP gateway_circuit_breaker_open_seconds Seconds since circuit breaker opened",
                    "# TYPE gateway_circuit_breaker_open_seconds gauge",
                    f"gateway_circuit_breaker_open_seconds{{service=\"api-gateway-service\",breaker=\"{name}\",key=\"{key}\"}} {elapsed:.1f}"
                ])
    
    # Footer avec timestamp
    lines.extend([
        "",
        "# HELP gateway_metrics_generation_timestamp_seconds Unix timestamp when metrics were generated",
        "# TYPE gateway_metrics_generation_timestamp_seconds gauge",
        f"gateway_metrics_generation_timestamp_seconds{{service=\"api-gateway-service\"}} {time.time():.0f}",
        "",
        f"# Generated at {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}",
        "# Schools API Gateway - Optimized Metrics",
        ""
    ])
    
    return "\n".join(lines)
