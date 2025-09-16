"""
Module de middlewares réutilisables pour l'architecture microservices.

Ce module fournit des middlewares standardisés pour tous les services :
- gateway_required: Vérifie que les requêtes passent par l'API Gateway
- circuit_breaker: Implémente un pattern circuit breaker pour les appels entre services
"""

from fastapi import Request
from fastapi.responses import PlainTextResponse
import logging
import time
from enum import Enum
from typing import Dict, List, Optional, Callable, Any
import asyncio

logger = logging.getLogger(__name__)

# Middleware gateway-required réutilisable
async def gateway_required(request: Request, call_next, exempt_paths: List[str] = None):
    """
    Middleware qui vérifie que les requêtes passent par l'API Gateway.
    
    Args:
        request: La requête HTTP entrante
        call_next: La fonction à appeler pour continuer le traitement
        exempt_paths: Liste des chemins exemptés de cette vérification (par défaut: /health, /ready, /metrics)
        
    Returns:
        La réponse HTTP
    """
    if exempt_paths is None:
        exempt_paths = ["/health", "/ready", "/metrics"]
        
    path = request.url.path
    if path in exempt_paths:
        return await call_next(request)
        
    if not request.headers.get("x-gateway-user"):
        logger.warning(f"Tentative d'accès direct bloquée: {path}")
        return PlainTextResponse("Gateway authentication required", status_code=401)
        
    return await call_next(request)


# Circuit Breaker réutilisable
class CircuitState(Enum):
    CLOSED = "CLOSED"  # Circuit fermé, les requêtes passent normalement
    OPEN = "OPEN"      # Circuit ouvert, les requêtes sont bloquées
    HALF_OPEN = "HALF_OPEN"  # Circuit semi-ouvert, quelques requêtes sont autorisées pour tester


class CircuitBreaker:
    """
    Implémentation d'un circuit breaker avec politique de fenêtre glissante.
    
    Attributes:
        name: Nom du circuit breaker (généralement le nom du service)
        failure_threshold: Nombre d'échecs avant ouverture du circuit
        success_threshold: Nombre de succès requis en état HALF_OPEN pour fermer le circuit
        window_size_seconds: Taille de la fenêtre glissante en secondes
        open_duration_seconds: Durée pendant laquelle le circuit reste ouvert
        state: État actuel du circuit (CLOSED, OPEN, HALF_OPEN)
        failures: Liste des timestamps des échecs dans la fenêtre courante
        successes: Compteur de succès consécutifs en état HALF_OPEN
        last_state_change: Timestamp du dernier changement d'état
    """
    
    def __init__(self, 
                 name: str,
                 failure_threshold: int = 5, 
                 success_threshold: int = 3,
                 window_size_seconds: int = 30, 
                 open_duration_seconds: int = 60):
        self.name = name
        self.failure_threshold = failure_threshold
        self.success_threshold = success_threshold
        self.window_size_seconds = window_size_seconds
        self.open_duration_seconds = open_duration_seconds
        self.state = CircuitState.CLOSED
        self.failures: List[float] = []
        self.successes = 0
        self.last_state_change = time.time()
        self.lock = asyncio.Lock()
    
    async def allow_request(self) -> bool:
        """
        Détermine si une requête est autorisée à passer.
        
        Returns:
            bool: True si la requête est autorisée, False sinon
        """
        async with self.lock:
            current_time = time.time()
            
            # Nettoyage des échecs hors de la fenêtre
            self.failures = [t for t in self.failures if current_time - t <= self.window_size_seconds]
            
            if self.state == CircuitState.OPEN:
                # Vérifier si on peut passer en HALF_OPEN
                if current_time - self.last_state_change >= self.open_duration_seconds:
                    logger.info(f"Circuit {self.name} passe de OPEN à HALF_OPEN")
                    self.state = CircuitState.HALF_OPEN
                    self.successes = 0
                    self.last_state_change = current_time
                    return True
                return False
                
            elif self.state == CircuitState.HALF_OPEN:
                # En HALF_OPEN, on limite le nombre de requêtes
                return True
                
            # En CLOSED, on vérifie si on dépasse le seuil d'échecs
            return True
    
    async def report_success(self):
        """
        Signale un succès au circuit breaker.
        """
        async with self.lock:
            if self.state == CircuitState.HALF_OPEN:
                self.successes += 1
                if self.successes >= self.success_threshold:
                    logger.info(f"Circuit {self.name} passe de HALF_OPEN à CLOSED")
                    self.state = CircuitState.CLOSED
                    self.failures = []
                    self.last_state_change = time.time()
    
    async def report_failure(self):
        """
        Signale un échec au circuit breaker.
        """
        async with self.lock:
            current_time = time.time()
            
            if self.state == CircuitState.HALF_OPEN:
                logger.info(f"Circuit {self.name} passe de HALF_OPEN à OPEN")
                self.state = CircuitState.OPEN
                self.last_state_change = current_time
                return
                
            # Ajouter l'échec à la liste
            self.failures.append(current_time)
            
            # Nettoyage des échecs hors de la fenêtre
            self.failures = [t for t in self.failures if current_time - t <= self.window_size_seconds]
            
            # Vérifier si on dépasse le seuil
            if len(self.failures) >= self.failure_threshold and self.state == CircuitState.CLOSED:
                logger.warning(f"Circuit {self.name} passe de CLOSED à OPEN après {len(self.failures)} échecs")
                self.state = CircuitState.OPEN
                self.last_state_change = current_time


# Gestionnaire global de circuit breakers
class CircuitBreakerRegistry:
    """
    Registre central pour gérer tous les circuit breakers de l'application.
    """
    
    def __init__(self):
        self.breakers: Dict[str, CircuitBreaker] = {}
    
    def get_breaker(self, name: str, **kwargs) -> CircuitBreaker:
        """
        Récupère ou crée un circuit breaker pour le service spécifié.
        
        Args:
            name: Nom du service
            **kwargs: Arguments optionnels pour la création du circuit breaker
            
        Returns:
            CircuitBreaker: L'instance du circuit breaker
        """
        if name not in self.breakers:
            self.breakers[name] = CircuitBreaker(name=name, **kwargs)
        return self.breakers[name]


# Instance globale du registre
breaker_registry = CircuitBreakerRegistry()


# Fonction pour créer un middleware de circuit breaker
def create_circuit_breaker_middleware(service_name: str, **breaker_kwargs):
    """
    Crée un middleware de circuit breaker pour un service spécifique.
    
    Args:
        service_name: Nom du service
        **breaker_kwargs: Arguments optionnels pour la configuration du circuit breaker
        
    Returns:
        Callable: Le middleware configuré
    """
    breaker = breaker_registry.get_breaker(service_name, **breaker_kwargs)
    
    async def circuit_breaker_middleware(request: Request, call_next):
        allowed = await breaker.allow_request()
        if not allowed:
            logger.warning(f"Circuit breaker {service_name} ouvert, requête bloquée: {request.url.path}")
            return PlainTextResponse(
                f"Service temporairement indisponible (circuit breaker ouvert)", 
                status_code=503
            )
        
        try:
            response = await call_next(request)
            if response.status_code < 500:
                await breaker.report_success()
            else:
                await breaker.report_failure()
            return response
        except Exception as e:
            await breaker.report_failure()
            raise e
    
    return circuit_breaker_middleware