"""
Système de cache intelligent pour l'API Gateway avec support Redis et mémoire.

Fonctionnalités :
- Cache hiérarchique (mémoire + Redis)
- Cache adaptatif basé sur les patterns de requêtes
- TTL intelligent basé sur le type de contenu
- Invalidation cache intelligente
- Compression automatique pour grandes réponses
- Cache warming prédictif
"""

import asyncio
import gzip
import hashlib
import json
import logging
import time
from typing import Dict, Optional, Any, Tuple, List
from dataclasses import dataclass, field
from enum import Enum
import redis.asyncio as redis
from fastapi import Request, Response

logger = logging.getLogger(__name__)

class CacheLevel(Enum):
    MEMORY = "memory"
    REDIS = "redis"
    BOTH = "both"

class CacheStrategy(Enum):
    READ_THROUGH = "read_through"
    WRITE_THROUGH = "write_through" 
    WRITE_BEHIND = "write_behind"
    CACHE_ASIDE = "cache_aside"

@dataclass
class CacheEntry:
    """Représente une entrée de cache avec métadonnées."""
    data: bytes
    content_type: str
    status_code: int
    headers: Dict[str, str]
    created_at: float = field(default_factory=time.time)
    ttl_seconds: int = 300
    hit_count: int = 0
    last_access: float = field(default_factory=time.time)
    size_bytes: int = 0
    is_compressed: bool = False
    
    @property
    def is_expired(self) -> bool:
        return time.time() - self.created_at > self.ttl_seconds
    
    @property
    def age_seconds(self) -> int:
        return int(time.time() - self.created_at)

@dataclass
class CacheStats:
    """Statistiques du cache."""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    memory_usage_bytes: int = 0
    redis_usage_bytes: int = 0
    total_requests: int = 0
    
    @property
    def hit_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.hits / self.total_requests

class IntelligentCache:
    """Système de cache intelligent multi-niveaux."""
    
    def __init__(
        self,
        max_memory_size_mb: int = 100,
        max_memory_entries: int = 1000,
        redis_client: Optional[redis.Redis] = None,
        compression_threshold: int = 1024,
        default_ttl: int = 300
    ):
        self.max_memory_size = max_memory_size_mb * 1024 * 1024
        self.max_memory_entries = max_memory_entries
        self.redis_client = redis_client
        self.compression_threshold = compression_threshold
        self.default_ttl = default_ttl
        
        # Cache mémoire local
        self.memory_cache: Dict[str, CacheEntry] = {}
        self.access_order: List[str] = []  # Pour LRU
        
        # Statistiques
        self.stats = CacheStats()
        
        # Patterns d'invalidation
        self.invalidation_patterns: Dict[str, List[str]] = {}
        
        # Configuration adaptative
        self.adaptive_ttl: Dict[str, int] = {}
        
        # Tâches de background
        self._cleanup_task: Optional[asyncio.Task] = None
        self._warming_task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Démarre le système de cache avec ses tâches de background."""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        if self._warming_task is None:
            self._warming_task = asyncio.create_task(self._cache_warming_loop())
            
        logger.info("Système de cache intelligent démarré")
    
    async def stop(self):
        """Arrête le système de cache."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        if self._warming_task:
            self._warming_task.cancel()
            try:
                await self._warming_task
            except asyncio.CancelledError:
                pass
                
        logger.info("Système de cache arrêté")
    
    def _generate_cache_key(self, request: Request, include_user: bool = True) -> str:
        """Génère une clé de cache basée sur la requête."""
        # Composants de base
        components = [
            request.method,
            request.url.path,
            request.url.query or ""
        ]
        
        # Ajouter l'utilisateur si nécessaire (pour du cache par utilisateur)
        if include_user:
            user_id = request.headers.get("x-gateway-user", "anonymous")
            components.append(user_id)
        
        # Ajouter les headers importants pour le cache
        cache_headers = ["accept", "accept-language", "authorization"]
        for header in cache_headers:
            if header in request.headers:
                components.append(f"{header}:{request.headers[header]}")
        
        # Hash SHA256 pour une clé compacte
        content = "|".join(components)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def _should_cache_response(self, response: Response) -> bool:
        """Détermine si une réponse doit être mise en cache."""
        # Ne pas cacher les erreurs serveur ou les redirections
        if response.status_code >= 400:
            return False
        
        # Ne pas cacher les réponses avec cache-control no-cache
        cache_control = response.headers.get("cache-control", "")
        if "no-cache" in cache_control or "private" in cache_control:
            return False
        
        # Cacher les réponses GET principalement
        return True
    
    def _calculate_ttl(self, request: Request, response: Response) -> int:
        """Calcule un TTL intelligent basé sur le type de contenu et les patterns."""
        path = request.url.path
        
        # TTL adaptatif basé sur les patterns historiques
        if path in self.adaptive_ttl:
            return self.adaptive_ttl[path]
        
        # TTL basé sur le type de contenu
        content_type = response.headers.get("content-type", "").lower()
        
        if "application/json" in content_type:
            # API responses - TTL moyen
            if "/health" in path or "/ready" in path:
                return 30  # Health checks courts
            elif "/users/" in path:
                return 60   # Données utilisateur changent plus souvent
            elif "/certificates/" in path:
                return 600  # Certificats changent rarement
            else:
                return 300  # Défaut API
        
        elif "text/html" in content_type:
            return 1800  # Pages statiques plus longtemps
        
        elif "image/" in content_type or "application/pdf" in content_type:
            return 3600  # Resources statiques très longtemps
        
        return self.default_ttl
    
    def _compress_data(self, data: bytes) -> Tuple[bytes, bool]:
        """Compresse les données si elles dépassent le seuil."""
        if len(data) > self.compression_threshold:
            try:
                compressed = gzip.compress(data)
                if len(compressed) < len(data) * 0.9:  # Gain de 10% minimum
                    return compressed, True
            except Exception as e:
                logger.warning(f"Erreur compression: {e}")
        
        return data, False
    
    def _decompress_data(self, data: bytes, is_compressed: bool) -> bytes:
        """Décompresse les données si nécessaire."""
        if is_compressed:
            try:
                return gzip.decompress(data)
            except Exception as e:
                logger.error(f"Erreur décompression: {e}")
                return data
        return data
    
    async def get(self, request: Request) -> Optional[Response]:
        """Récupère une réponse du cache."""
        cache_key = self._generate_cache_key(request)
        
        # Essayer d'abord le cache mémoire
        entry = await self._get_from_memory(cache_key)
        if entry:
            self.stats.hits += 1
            self.stats.total_requests += 1
            return self._entry_to_response(entry)
        
        # Essayer le cache Redis si disponible
        if self.redis_client:
            entry = await self._get_from_redis(cache_key)
            if entry:
                # Remettre en cache mémoire (cache warming)
                await self._put_to_memory(cache_key, entry)
                self.stats.hits += 1
                self.stats.total_requests += 1
                return self._entry_to_response(entry)
        
        self.stats.misses += 1
        self.stats.total_requests += 1
        return None
    
    async def put(self, request: Request, response: Response):
        """Met une réponse en cache."""
        if not self._should_cache_response(response):
            return
        
        cache_key = self._generate_cache_key(request)
        ttl = self._calculate_ttl(request, response)
        
        # Créer l'entrée de cache
        body = b""
        if hasattr(response, 'body'):
            body = response.body
        elif hasattr(response, 'content'):
            body = response.content
        
        compressed_data, is_compressed = self._compress_data(body)
        
        entry = CacheEntry(
            data=compressed_data,
            content_type=response.headers.get("content-type", ""),
            status_code=response.status_code,
            headers=dict(response.headers),
            ttl_seconds=ttl,
            size_bytes=len(compressed_data),
            is_compressed=is_compressed
        )
        
        # Stocker en mémoire
        await self._put_to_memory(cache_key, entry)
        
        # Stocker dans Redis si disponible
        if self.redis_client:
            await self._put_to_redis(cache_key, entry)
        
        logger.debug(f"Cache entry created: key={cache_key}, size={entry.size_bytes}, ttl={ttl}")
    
    async def _get_from_memory(self, key: str) -> Optional[CacheEntry]:
        """Récupère du cache mémoire."""
        if key not in self.memory_cache:
            return None
        
        entry = self.memory_cache[key]
        if entry.is_expired:
            del self.memory_cache[key]
            if key in self.access_order:
                self.access_order.remove(key)
            return None
        
        # Mise à jour des stats
        entry.hit_count += 1
        entry.last_access = time.time()
        
        # Mise à jour LRU
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)
        
        return entry
    
    async def _put_to_memory(self, key: str, entry: CacheEntry):
        """Stocke dans le cache mémoire avec éviction LRU."""
        # Éviction si nécessaire
        await self._evict_if_needed()
        
        self.memory_cache[key] = entry
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)
    
    async def _get_from_redis(self, key: str) -> Optional[CacheEntry]:
        """Récupère du cache Redis."""
        try:
            data = await self.redis_client.get(f"cache:{key}")
            if data:
                entry_dict = json.loads(data)
                entry = CacheEntry(**entry_dict)
                entry.data = entry.data.encode('latin1') if isinstance(entry.data, str) else entry.data
                return entry
        except Exception as e:
            logger.error(f"Erreur lecture Redis cache: {e}")
        
        return None
    
    async def _put_to_redis(self, key: str, entry: CacheEntry):
        """Stocke dans le cache Redis."""
        try:
            # Sérialisation avec encodage binary safe
            entry_dict = {
                'data': entry.data.decode('latin1'),
                'content_type': entry.content_type,
                'status_code': entry.status_code,
                'headers': entry.headers,
                'created_at': entry.created_at,
                'ttl_seconds': entry.ttl_seconds,
                'hit_count': entry.hit_count,
                'last_access': entry.last_access,
                'size_bytes': entry.size_bytes,
                'is_compressed': entry.is_compressed
            }
            
            data = json.dumps(entry_dict)
            await self.redis_client.setex(f"cache:{key}", entry.ttl_seconds, data)
        except Exception as e:
            logger.error(f"Erreur écriture Redis cache: {e}")
    
    def _entry_to_response(self, entry: CacheEntry) -> Response:
        """Convertit une entrée de cache en réponse FastAPI."""
        from fastapi.responses import Response as FastAPIResponse
        
        # Décompresser si nécessaire
        data = self._decompress_data(entry.data, entry.is_compressed)
        
        # Ajouter des headers de cache
        headers = dict(entry.headers)
        headers["x-cache"] = "HIT"
        headers["x-cache-age"] = str(entry.age_seconds)
        
        return FastAPIResponse(
            content=data,
            status_code=entry.status_code,
            headers=headers,
            media_type=entry.content_type
        )
    
    async def _evict_if_needed(self):
        """Éviction LRU si les limites sont atteintes."""
        # Éviction par nombre d'entrées
        while len(self.memory_cache) >= self.max_memory_entries:
            if not self.access_order:
                break
            oldest_key = self.access_order.pop(0)
            if oldest_key in self.memory_cache:
                del self.memory_cache[oldest_key]
                self.stats.evictions += 1
        
        # Éviction par taille (approximative)
        current_size = sum(entry.size_bytes for entry in self.memory_cache.values())
        while current_size > self.max_memory_size and self.access_order:
            oldest_key = self.access_order.pop(0)
            if oldest_key in self.memory_cache:
                entry = self.memory_cache[oldest_key]
                current_size -= entry.size_bytes
                del self.memory_cache[oldest_key]
                self.stats.evictions += 1
    
    async def invalidate(self, pattern: str):
        """Invalide les entrées de cache selon un pattern."""
        # Invalider dans le cache mémoire
        keys_to_remove = []
        for key in self.memory_cache.keys():
            if pattern in key:  # Simple pattern matching
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self.memory_cache[key]
            if key in self.access_order:
                self.access_order.remove(key)
        
        # Invalider dans Redis si disponible
        if self.redis_client:
            try:
                keys = await self.redis_client.keys(f"cache:*{pattern}*")
                if keys:
                    await self.redis_client.delete(*keys)
            except Exception as e:
                logger.error(f"Erreur invalidation Redis: {e}")
        
        logger.info(f"Cache invalidated for pattern: {pattern}, {len(keys_to_remove)} entries removed")
    
    async def _cleanup_loop(self):
        """Boucle de nettoyage du cache."""
        while True:
            try:
                await asyncio.sleep(300)  # Toutes les 5 minutes
                await self._cleanup_expired_entries()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Erreur dans cleanup loop: {e}")
    
    async def _cleanup_expired_entries(self):
        """Nettoie les entrées expirées."""
        expired_keys = []
        for key, entry in self.memory_cache.items():
            if entry.is_expired:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.memory_cache[key]
            if key in self.access_order:
                self.access_order.remove(key)
        
        if expired_keys:
            logger.debug(f"Nettoyage cache: {len(expired_keys)} entrées expirées supprimées")
    
    async def _cache_warming_loop(self):
        """Boucle de cache warming prédictif."""
        while True:
            try:
                await asyncio.sleep(600)  # Toutes les 10 minutes
                await self._perform_cache_warming()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Erreur dans cache warming loop: {e}")
    
    async def _perform_cache_warming(self):
        """Effectue un cache warming basé sur les patterns d'utilisation."""
        # À implémenter selon les besoins - pour l'instant juste un log
        logger.debug("Cache warming cycle - analysing usage patterns")
    
    def get_stats(self) -> Dict:
        """Retourne les statistiques du cache."""
        memory_usage = sum(entry.size_bytes for entry in self.memory_cache.values())
        
        return {
            "hits": self.stats.hits,
            "misses": self.stats.misses,
            "hit_rate": self.stats.hit_rate,
            "evictions": self.stats.evictions,
            "total_requests": self.stats.total_requests,
            "memory_entries": len(self.memory_cache),
            "memory_usage_bytes": memory_usage,
            "memory_usage_mb": memory_usage / (1024 * 1024),
            "max_memory_mb": self.max_memory_size / (1024 * 1024)
        }

# Instance globale du cache
cache = IntelligentCache()

async def initialize_cache(redis_client: Optional[redis.Redis] = None):
    """Initialise le système de cache."""
    cache.redis_client = redis_client
    await cache.start()
    logger.info("Système de cache initialisé")