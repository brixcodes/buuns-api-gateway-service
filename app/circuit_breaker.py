import time
import asyncio
import logging
from typing import Dict, Tuple, Optional, Any
from enum import Enum

logger = logging.getLogger(__name__)

class CircuitState(Enum):
    CLOSED = "CLOSED"      # Circuit fermé, les requêtes passent normalement
    OPEN = "OPEN"          # Circuit ouvert, les requêtes sont bloquées
    HALF_OPEN = "HALF_OPEN"  # Circuit semi-ouvert, quelques requêtes sont autorisées pour tester

class CircuitBreaker:
    """
    Simple in-memory circuit breaker per key (e.g., per service) with a sliding window.

    Policy:
      - If failures >= failure_threshold within window_sec → OPEN for open_sec.
      - While OPEN, requests are rejected fast.
      - After open_sec, goes to HALF-OPEN (single trial allowed). Success → CLOSE; Failure → OPEN again.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        window_sec: int = 30,
        open_sec: int = 60,
        name: Optional[str] = None
    ) -> None:
        self.failure_threshold = failure_threshold
        self.window_sec = window_sec
        self.open_sec = open_sec
        self.name = name or "default"
        # key -> (state, opened_at, last_failures[]) where state is CircuitState enum
        self._state: Dict[str, Tuple[CircuitState, float, list]] = {}
        self._lock = asyncio.Lock()

    async def _get_entry(self, key: str) -> Tuple[CircuitState, float, list]:
        if key not in self._state:
            self._state[key] = (CircuitState.CLOSED, 0.0, [])
        return self._state[key]

    async def allow_request(self, key: str) -> bool:
        async with self._lock:
            state, opened_at, failures = await self._get_entry(key)
            now = time.time()

            # auto transition from OPEN to HALF_OPEN if timer elapsed
            if state == CircuitState.OPEN and now - opened_at >= self.open_sec:
                logger.info(f"Circuit {self.name}:{key} passe de OPEN à HALF_OPEN")
                self._state[key] = (CircuitState.HALF_OPEN, opened_at, failures)
                state = CircuitState.HALF_OPEN

            if state == CircuitState.OPEN:
                return False

            if state == CircuitState.HALF_OPEN:
                # allow a single trial; subsequent concurrent requests get rejected
                # set to OPEN optimistically until report_success flips to CLOSED
                self._state[key] = (CircuitState.OPEN, now, failures)
                return True

            # state == CLOSED → allowed
            return True

    async def report_success(self, key: str) -> None:
        async with self._lock:
            state, opened_at, failures = await self._get_entry(key)
            now = time.time()
            # clear old failures in window
            failures = [t for t in failures if now - t <= self.window_sec]
            # success resets breaker in HALF_OPEN or keeps CLOSED
            if state == CircuitState.HALF_OPEN:
                logger.info(f"Circuit {self.name}:{key} passe de HALF_OPEN à CLOSED")
            self._state[key] = (CircuitState.CLOSED, 0.0, failures)

    async def report_failure(self, key: str) -> None:
        async with self._lock:
            state, opened_at, failures = await self._get_entry(key)
            now = time.time()
            
            if state == CircuitState.HALF_OPEN:
                logger.warning(f"Circuit {self.name}:{key} passe de HALF_OPEN à OPEN après échec")
                self._state[key] = (CircuitState.OPEN, now, failures)
                return
                
            # slide window
            failures = [t for t in failures if now - t <= self.window_sec]
            failures.append(now)
            if len(failures) >= self.failure_threshold and state == CircuitState.CLOSED:
                # open breaker
                logger.warning(f"Circuit {self.name}:{key} passe de CLOSED à OPEN après {len(failures)} échecs")
                self._state[key] = (CircuitState.OPEN, now, failures)
            else:
                # keep closed
                self._state[key] = (CircuitState.CLOSED, 0.0, failures)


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
    
    async def circuit_breaker_middleware(request: Any, call_next: Any):
        allowed = await breaker.allow_request(service_name)
        if not allowed:
            logger.warning(f"Circuit breaker {service_name} ouvert, requête bloquée: {request.url.path}")
            from fastapi.responses import PlainTextResponse
            return PlainTextResponse(
                f"Service temporairement indisponible (circuit breaker ouvert)", 
                status_code=503
            )
        
        try:
            response = await call_next(request)
            if response.status_code < 500:
                await breaker.report_success(service_name)
            else:
                await breaker.report_failure(service_name)
            return response
        except Exception as e:
            await breaker.report_failure(service_name)
            raise e
    
    return circuit_breaker_middleware


