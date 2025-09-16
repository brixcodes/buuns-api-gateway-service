"""
Service Discovery optimisé avec health checks automatiques et failover.

Fournit un système de découverte de services intelligent avec :
- Health checks automatiques des services
- Load balancing round-robin et weighted
- Failover automatique
- Cache des statuts des services
- Configuration dynamique des services
"""

import asyncio
import logging
import time
import httpx
from typing import Dict, List, Optional, NamedTuple, Tuple
from enum import Enum
from dataclasses import dataclass, field
from app.shared.constants import ServiceNames

logger = logging.getLogger(__name__)

class ServiceStatus(Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"

@dataclass
class ServiceInstance:
    """Représente une instance de service avec ses métadonnées."""
    url: str
    name: str
    weight: int = 100  # Poids pour le load balancing (0-100)
    status: ServiceStatus = ServiceStatus.UNKNOWN
    last_check: float = field(default_factory=time.time)
    response_time_ms: float = 0.0
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    metadata: Dict = field(default_factory=dict)

    @property
    def is_healthy(self) -> bool:
        return self.status == ServiceStatus.HEALTHY

    @property
    def health_score(self) -> float:
        """Score de santé basé sur le statut, temps de réponse et succès."""
        base_score = {
            ServiceStatus.HEALTHY: 100,
            ServiceStatus.DEGRADED: 50,
            ServiceStatus.UNHEALTHY: 0,
            ServiceStatus.UNKNOWN: 25
        }[self.status]
        
        # Ajustement basé sur le temps de réponse
        if self.response_time_ms > 0:
            latency_penalty = min(50, self.response_time_ms / 10)  # -5 points par 100ms
            base_score = max(0, base_score - latency_penalty)
        
        # Bonus pour les succès consécutifs
        success_bonus = min(20, self.consecutive_successes * 2)
        return min(100, base_score + success_bonus)

class LoadBalancingStrategy(Enum):
    ROUND_ROBIN = "round_robin"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin" 
    HEALTH_BASED = "health_based"
    LEAST_CONNECTIONS = "least_connections"

class ServiceRegistry:
    """Registre des services avec discovery et health checking."""
    
    def __init__(self, health_check_interval: int = 30):
        self.services: Dict[str, List[ServiceInstance]] = {}
        self.health_check_interval = health_check_interval
        self.round_robin_counters: Dict[str, int] = {}
        self.active_connections: Dict[str, int] = {}
        self._health_check_task: Optional[asyncio.Task] = None
        self._client: Optional[httpx.AsyncClient] = None
        
    async def start(self):
        """Démarre le service registry avec health checks."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(5.0),
                limits=httpx.Limits(max_connections=50)
            )
            
        if self._health_check_task is None:
            self._health_check_task = asyncio.create_task(self._health_check_loop())
            logger.info("Service discovery démarré avec health checks automatiques")
    
    async def stop(self):
        """Arrête le service registry."""
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
            
        if self._client:
            await self._client.aclose()
            
        logger.info("Service discovery arrêté")
    
    def register_service(self, name: str, instances: List[str], weights: Optional[List[int]] = None):
        """
        Enregistre un service avec ses instances.
        
        Args:
            name: Nom du service
            instances: Liste des URLs des instances
            weights: Poids optionnels pour chaque instance
        """
        if name not in self.services:
            self.services[name] = []
            self.round_robin_counters[name] = 0
            self.active_connections[name] = 0
            
        self.services[name].clear()
        
        for i, url in enumerate(instances):
            weight = weights[i] if weights and i < len(weights) else 100
            instance = ServiceInstance(
                url=url.rstrip('/'),
                name=name,
                weight=weight
            )
            self.services[name].append(instance)
            
        logger.info(f"Service {name} enregistré avec {len(instances)} instance(s)")
    
    async def get_service_instance(
        self, 
        service_name: str, 
        strategy: LoadBalancingStrategy = LoadBalancingStrategy.HEALTH_BASED
    ) -> Optional[ServiceInstance]:
        """
        Sélectionne une instance de service selon la stratégie de load balancing.
        
        Args:
            service_name: Nom du service
            strategy: Stratégie de load balancing
            
        Returns:
            Instance sélectionnée ou None si aucune disponible
        """
        if service_name not in self.services:
            logger.warning(f"Service {service_name} non enregistré")
            return None
            
        instances = self.services[service_name]
        healthy_instances = [i for i in instances if i.is_healthy]
        
        if not healthy_instances:
            # Fallback sur les instances dégradées
            degraded_instances = [i for i in instances if i.status == ServiceStatus.DEGRADED]
            if degraded_instances:
                healthy_instances = degraded_instances
                logger.warning(f"Aucune instance saine pour {service_name}, utilisation d'instances dégradées")
            else:
                logger.error(f"Aucune instance disponible pour {service_name}")
                return None
        
        # Application de la stratégie de load balancing
        if strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._round_robin_selection(service_name, healthy_instances)
        elif strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            return self._weighted_round_robin_selection(service_name, healthy_instances)
        elif strategy == LoadBalancingStrategy.HEALTH_BASED:
            return self._health_based_selection(healthy_instances)
        elif strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._least_connections_selection(healthy_instances)
        else:
            return healthy_instances[0]  # Fallback
    
    def _round_robin_selection(self, service_name: str, instances: List[ServiceInstance]) -> ServiceInstance:
        """Sélection round-robin simple."""
        counter = self.round_robin_counters[service_name]
        selected = instances[counter % len(instances)]
        self.round_robin_counters[service_name] = (counter + 1) % len(instances)
        return selected
    
    def _weighted_round_robin_selection(self, service_name: str, instances: List[ServiceInstance]) -> ServiceInstance:
        """Sélection round-robin pondérée."""
        total_weight = sum(i.weight for i in instances)
        if total_weight == 0:
            return instances[0]
            
        # Algorithme de weighted round robin
        target = (self.round_robin_counters[service_name] % total_weight)
        self.round_robin_counters[service_name] += 1
        
        current_weight = 0
        for instance in instances:
            current_weight += instance.weight
            if current_weight > target:
                return instance
        
        return instances[-1]  # Fallback
    
    def _health_based_selection(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """Sélection basée sur le score de santé."""
        return max(instances, key=lambda i: i.health_score)
    
    def _least_connections_selection(self, instances: List[ServiceInstance]) -> ServiceInstance:
        """Sélection basée sur le nombre de connexions actives (approximation)."""
        # Pour l'instant, on utilise le health score comme proxy
        return self._health_based_selection(instances)
    
    async def _health_check_loop(self):
        """Boucle de health checks automatiques."""
        while True:
            try:
                await asyncio.sleep(self.health_check_interval)
                await self._perform_health_checks()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Erreur dans le health check loop: {e}")
                await asyncio.sleep(5)
    
    async def _perform_health_checks(self):
        """Effectue les health checks sur tous les services."""
        tasks = []
        for service_name, instances in self.services.items():
            for instance in instances:
                task = self._health_check_instance(instance)
                tasks.append(task)
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
            logger.debug(f"Health checks effectués sur {len(tasks)} instances")
    
    async def _health_check_instance(self, instance: ServiceInstance):
        """Effectue un health check sur une instance spécifique."""
        health_url = f"{instance.url}/health"
        start_time = time.time()
        
        try:
            response = await self._client.get(health_url)
            duration_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                instance.status = ServiceStatus.HEALTHY
                instance.consecutive_failures = 0
                instance.consecutive_successes += 1
                logger.debug(f"Health check OK pour {instance.name} ({instance.url}) - {duration_ms:.1f}ms")
            elif response.status_code in [503, 502, 504]:
                instance.status = ServiceStatus.DEGRADED
                instance.consecutive_successes = 0
                instance.consecutive_failures += 1
                logger.warning(f"Health check DEGRADED pour {instance.name} ({instance.url}) - {response.status_code}")
            else:
                instance.status = ServiceStatus.UNHEALTHY
                instance.consecutive_successes = 0
                instance.consecutive_failures += 1
                logger.warning(f"Health check UNHEALTHY pour {instance.name} ({instance.url}) - {response.status_code}")
            
            instance.response_time_ms = duration_ms
            instance.last_check = time.time()
            
        except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as e:
            instance.status = ServiceStatus.UNHEALTHY
            instance.consecutive_successes = 0
            instance.consecutive_failures += 1
            instance.response_time_ms = (time.time() - start_time) * 1000
            instance.last_check = time.time()
            logger.error(f"Health check FAILED pour {instance.name} ({instance.url}): {e}")
        except Exception as e:
            logger.error(f"Erreur inattendue dans health check pour {instance.url}: {e}")
    
    def get_service_status(self) -> Dict:
        """Retourne le statut de tous les services pour monitoring."""
        status = {}
        for service_name, instances in self.services.items():
            healthy_count = sum(1 for i in instances if i.is_healthy)
            status[service_name] = {
                "total_instances": len(instances),
                "healthy_instances": healthy_count,
                "unhealthy_instances": len(instances) - healthy_count,
                "instances": [
                    {
                        "url": i.url,
                        "status": i.status.value,
                        "health_score": i.health_score,
                        "response_time_ms": i.response_time_ms,
                        "consecutive_failures": i.consecutive_failures,
                        "consecutive_successes": i.consecutive_successes,
                        "last_check": i.last_check
                    } for i in instances
                ]
            }
        return status

# Instance globale du service registry
service_registry = ServiceRegistry()

async def initialize_service_discovery(settings):
    """Initialize service discovery avec la configuration des services."""
    
    # Configuration des services basée sur les settings
    service_configs = {
        "pki-service": [settings.PKI_SERVICE_URL],
        "signature-service": [settings.SIGNATURE_SERVICE_URL], 
        "steganography-service": [settings.STEGANOGRAPHY_SERVICE_URL],
        "verification-service": [settings.VERIFICATION_SERVICE_URL],
        "database-service": [settings.DATABASE_SERVICE_URL],
        "user-management-service": [settings.USER_MANAGEMENT_SERVICE_URL],
        "document-service": [settings.DOCUMENT_SERVICE_URL]
    }
    
    # Enregistrement de tous les services
    for service_name, urls in service_configs.items():
        service_registry.register_service(service_name, urls)
    
    # Démarrage du service discovery
    await service_registry.start()
    logger.info("Service discovery initialisé avec succès")

async def get_service_url(service_name: str) -> Optional[str]:
    """
    Récupère l'URL d'une instance de service disponible.
    
    Args:
        service_name: Nom du service
        
    Returns:
        URL de l'instance sélectionnée ou None
    """
    instance = await service_registry.get_service_instance(service_name)
    return instance.url if instance else None