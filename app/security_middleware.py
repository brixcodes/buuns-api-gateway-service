"""
Middleware de sécurité avancé pour l'API Gateway.

Fournit des protections de sécurité multicouches :
- Rate limiting adaptatif et par IP
- Protection DDoS et attaques par déni de service
- Détection d'anomalies de trafic
- Validation et sanitisation des inputs
- Headers de sécurité avancés
- Logging de sécurité structuré
- Blocage d'IPs malveillantes
- Honeypot endpoints
"""

import asyncio
import hashlib
import logging
import re
import time
from typing import Dict, Set, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import PlainTextResponse
import redis.asyncio as redis
from app.shared.constants import UserRoles

logger = logging.getLogger(__name__)

class ThreatLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"  
    HIGH = "high"
    CRITICAL = "critical"

class AttackType(Enum):
    DDOS = "ddos"
    BRUTE_FORCE = "brute_force"
    SQL_INJECTION = "sql_injection"
    XSS = "xss"
    DIRECTORY_TRAVERSAL = "directory_traversal"
    MALICIOUS_USER_AGENT = "malicious_user_agent"
    SUSPICIOUS_PATTERN = "suspicious_pattern"

@dataclass
class SecurityEvent:
    """Représente un événement de sécurité détecté."""
    timestamp: float
    ip_address: str
    user_agent: str
    path: str
    attack_type: AttackType
    threat_level: ThreatLevel
    details: Dict = field(default_factory=dict)
    user_id: Optional[str] = None
    blocked: bool = False

@dataclass
class IPStats:
    """Statistiques par adresse IP."""
    requests_count: int = 0
    last_request: float = field(default_factory=time.time)
    blocked_until: float = 0
    threat_score: int = 0
    attack_types: Set[AttackType] = field(default_factory=set)
    user_agents: Set[str] = field(default_factory=set)

class AdvancedSecurityMiddleware:
    """Middleware de sécurité intelligent et adaptatif."""
    
    def __init__(
        self,
        redis_client: Optional[redis.Redis] = None,
        rate_limit_requests: int = 100,
        rate_limit_window: int = 60,
        ddos_threshold: int = 1000,
        block_duration: int = 3600,
        enable_honeypot: bool = True
    ):
        self.redis_client = redis_client
        self.rate_limit_requests = rate_limit_requests
        self.rate_limit_window = rate_limit_window
        self.ddos_threshold = ddos_threshold
        self.block_duration = block_duration
        self.enable_honeypot = enable_honeypot
        
        # Stockage en mémoire local
        self.ip_stats: Dict[str, IPStats] = {}
        self.blocked_ips: Set[str] = set()
        self.security_events: List[SecurityEvent] = []
        self.whitelist_ips: Set[str] = {
            "127.0.0.1", "::1", "localhost",
            "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"
        }
        
        # Patterns de détection d'attaques
        self.malicious_patterns = {
            AttackType.SQL_INJECTION: [
                r"(\bunion\b.*\bselect\b)|(\bselect\b.*\bunion\b)",
                r"(\bdrop\b|\bdelete\b|\binsert\b|\bupdate\b).*(\btable\b|\bfrom\b)",
                r"(\bor\b|\band\b).*(=|<|>).*(\bor\b|\band\b)",
                r"'.*(\bor\b|\band\b).*'",
                r"1=1|1=2|'='|\"=\""
            ],
            AttackType.XSS: [
                r"<script[^>]*>.*?</script>",
                r"javascript:",
                r"on(load|error|click|mouse)",
                r"<iframe|<object|<embed",
                r"eval\(|setTimeout\(|setInterval\("
            ],
            AttackType.DIRECTORY_TRAVERSAL: [
                r"\.\./",
                r"\.\.\\",
                r"\.\.%2f",
                r"\.\.%5c",
                r"%2e%2e%2f",
                r"etc/passwd",
                r"windows/system32"
            ]
        }
        
        # User agents suspects
        self.malicious_user_agents = {
            "sqlmap", "nikto", "nmap", "dirb", "dirbuster", "gobuster",
            "wfuzz", "burp", "owasp zap", "w3af", "havij", "acunetix"
        }
        
        # Endpoints honeypot
        self.honeypot_endpoints = {
            "/admin", "/administrator", "/wp-admin", "/phpmyadmin",
            "/config", "/.env", "/backup", "/test", "/debug",
            "/api/v1/admin", "/management", "/console"
        } if enable_honeypot else set()
    
    async def __call__(self, request: Request, call_next) -> Response:
        """Middleware principal de sécurité."""
        start_time = time.time()
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "unknown")
        
        # Vérification whitelist
        if self._is_whitelisted_ip(client_ip):
            return await call_next(request)
        
        # Vérification blocklist
        if self._is_blocked_ip(client_ip):
            await self._log_security_event(
                client_ip, user_agent, request.url.path,
                AttackType.DDOS, ThreatLevel.HIGH,
                {"reason": "blocked_ip", "block_remaining": self.ip_stats[client_ip].blocked_until - time.time()}
            )
            return self._create_block_response("IP blocked due to suspicious activity")
        
        # Détection honeypot
        if request.url.path in self.honeypot_endpoints:
            await self._handle_honeypot_access(client_ip, user_agent, request.url.path)
            return self._create_honeypot_response()
        
        # Rate limiting par IP
        if not await self._check_rate_limit(client_ip):
            await self._log_security_event(
                client_ip, user_agent, request.url.path,
                AttackType.DDOS, ThreatLevel.MEDIUM,
                {"reason": "rate_limit_exceeded"}
            )
            return self._create_rate_limit_response()
        
        # Détection d'attaques dans les paramètres
        attack_detected = await self._detect_attacks(request)
        if attack_detected:
            attack_type, threat_level, details = attack_detected
            await self._handle_attack_detection(
                client_ip, user_agent, request.url.path,
                attack_type, threat_level, details
            )
            return self._create_attack_response(attack_type)
        
        # Détection user agent malveillant
        if self._is_malicious_user_agent(user_agent):
            await self._handle_attack_detection(
                client_ip, user_agent, request.url.path,
                AttackType.MALICIOUS_USER_AGENT, ThreatLevel.HIGH,
                {"user_agent": user_agent}
            )
            return self._create_attack_response(AttackType.MALICIOUS_USER_AGENT)
        
        # Mise à jour des stats IP
        self._update_ip_stats(client_ip, user_agent)
        
        # Exécution de la requête
        try:
            response = await call_next(request)
            
            # Ajout des headers de sécurité
            response = self._add_security_headers(response)
            
            # Monitoring de performance
            duration = (time.time() - start_time) * 1000
            if duration > 5000:  # Plus de 5 secondes
                await self._log_security_event(
                    client_ip, user_agent, request.url.path,
                    AttackType.SUSPICIOUS_PATTERN, ThreatLevel.LOW,
                    {"reason": "slow_request", "duration_ms": duration}
                )
            
            return response
            
        except Exception as e:
            # Logging des erreurs inattendues
            await self._log_security_event(
                client_ip, user_agent, request.url.path,
                AttackType.SUSPICIOUS_PATTERN, ThreatLevel.MEDIUM,
                {"reason": "request_error", "error": str(e)}
            )
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """Récupère l'IP réelle du client."""
        # Vérifier les headers de proxy
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Prendre la première IP de la liste
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
        
        # IP directe
        return request.client.host if request.client else "unknown"
    
    def _is_whitelisted_ip(self, ip: str) -> bool:
        """Vérifie si l'IP est dans la whitelist."""
        # Implémentation simple - en production utiliser ipaddress
        return ip in {"127.0.0.1", "::1"} or ip.startswith("192.168.") or ip.startswith("10.")
    
    def _is_blocked_ip(self, ip: str) -> bool:
        """Vérifie si l'IP est bloquée."""
        if ip in self.ip_stats:
            stats = self.ip_stats[ip]
            if stats.blocked_until > time.time():
                return True
            elif stats.blocked_until > 0:
                # Débloquer l'IP
                stats.blocked_until = 0
                stats.threat_score = max(0, stats.threat_score - 50)
                if ip in self.blocked_ips:
                    self.blocked_ips.remove(ip)
        return False
    
    async def _check_rate_limit(self, ip: str) -> bool:
        """Vérifie le rate limiting par IP."""
        current_time = time.time()
        
        if ip not in self.ip_stats:
            self.ip_stats[ip] = IPStats()
        
        stats = self.ip_stats[ip]
        
        # Reset du compteur si nécessaire
        if current_time - stats.last_request > self.rate_limit_window:
            stats.requests_count = 0
        
        stats.requests_count += 1
        stats.last_request = current_time
        
        # Vérification DDoS
        if stats.requests_count > self.ddos_threshold:
            await self._block_ip(ip, "DDoS detected")
            return False
        
        # Vérification rate limit normal
        return stats.requests_count <= self.rate_limit_requests
    
    async def _detect_attacks(self, request: Request) -> Optional[Tuple[AttackType, ThreatLevel, Dict]]:
        """Détecte les attaques dans la requête."""
        # Analyse de l'URL
        url_str = str(request.url)
        for attack_type, patterns in self.malicious_patterns.items():
            for pattern in patterns:
                if re.search(pattern, url_str, re.IGNORECASE):
                    return attack_type, ThreatLevel.HIGH, {"pattern": pattern, "url": url_str}
        
        # Analyse des headers
        for header_name, header_value in request.headers.items():
            for attack_type, patterns in self.malicious_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, header_value, re.IGNORECASE):
                        return attack_type, ThreatLevel.MEDIUM, {
                            "pattern": pattern, 
                            "header": header_name,
                            "value": header_value[:100]
                        }
        
        # Analyse du body (pour POST/PUT)
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.body()
                if body:
                    body_str = body.decode("utf-8", errors="ignore")
                    for attack_type, patterns in self.malicious_patterns.items():
                        for pattern in patterns:
                            if re.search(pattern, body_str, re.IGNORECASE):
                                return attack_type, ThreatLevel.HIGH, {
                                    "pattern": pattern,
                                    "body_snippet": body_str[:200]
                                }
            except Exception:
                pass  # Ignore les erreurs de décodage
        
        return None
    
    def _is_malicious_user_agent(self, user_agent: str) -> bool:
        """Détecte les user agents malveillants."""
        ua_lower = user_agent.lower()
        return any(malicious in ua_lower for malicious in self.malicious_user_agents)
    
    def _update_ip_stats(self, ip: str, user_agent: str):
        """Met à jour les statistiques IP."""
        if ip not in self.ip_stats:
            self.ip_stats[ip] = IPStats()
        
        stats = self.ip_stats[ip]
        stats.user_agents.add(user_agent)
        
        # Détection d'anomalies
        if len(stats.user_agents) > 10:  # Trop de user agents différents
            stats.threat_score += 10
    
    async def _block_ip(self, ip: str, reason: str):
        """Bloque une IP pour une durée déterminée."""
        if ip not in self.ip_stats:
            self.ip_stats[ip] = IPStats()
        
        stats = self.ip_stats[ip]
        stats.blocked_until = time.time() + self.block_duration
        stats.threat_score += 100
        self.blocked_ips.add(ip)
        
        logger.warning(f"🚫 IP {ip} blocked for {self.block_duration}s - Reason: {reason}")
    
    async def _handle_honeypot_access(self, ip: str, user_agent: str, path: str):
        """Gère l'accès aux endpoints honeypot."""
        await self._log_security_event(
            ip, user_agent, path,
            AttackType.SUSPICIOUS_PATTERN, ThreatLevel.CRITICAL,
            {"reason": "honeypot_access", "path": path}
        )
        
        # Bloquer automatiquement
        await self._block_ip(ip, f"Honeypot access: {path}")
    
    async def _handle_attack_detection(
        self, ip: str, user_agent: str, path: str,
        attack_type: AttackType, threat_level: ThreatLevel, details: Dict
    ):
        """Gère la détection d'attaque."""
        await self._log_security_event(ip, user_agent, path, attack_type, threat_level, details)
        
        if threat_level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]:
            await self._block_ip(ip, f"Attack detected: {attack_type.value}")
    
    async def _log_security_event(
        self, ip: str, user_agent: str, path: str,
        attack_type: AttackType, threat_level: ThreatLevel, details: Dict
    ):
        """Log un événement de sécurité."""
        event = SecurityEvent(
            timestamp=time.time(),
            ip_address=ip,
            user_agent=user_agent,
            path=path,
            attack_type=attack_type,
            threat_level=threat_level,
            details=details,
            blocked=threat_level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]
        )
        
        self.security_events.append(event)
        
        # Garder seulement les 1000 derniers événements
        if len(self.security_events) > 1000:
            self.security_events = self.security_events[-1000:]
        
        # Log structuré
        logger.warning(
            f"🛡️ Security Event - IP: {ip}, Attack: {attack_type.value}, "
            f"Level: {threat_level.value}, Path: {path}, Details: {details}"
        )
    
    def _add_security_headers(self, response: Response) -> Response:
        """Ajoute les headers de sécurité avancés."""
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
            "Cross-Origin-Embedder-Policy": "require-corp",
            "Cross-Origin-Opener-Policy": "same-origin",
            "Cross-Origin-Resource-Policy": "cross-origin",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "connect-src 'self'; "
                "font-src 'self'; "
                "object-src 'none'; "
                "media-src 'self'; "
                "frame-src 'none'; "
                "frame-ancestors 'none'; "
                "base-uri 'self'"
            ),
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains; preload"
        }
        
        for header, value in security_headers.items():
            response.headers.setdefault(header, value)
        
        return response
    
    def _create_block_response(self, message: str) -> Response:
        """Crée une réponse de blocage."""
        return PlainTextResponse(
            content=message,
            status_code=status.HTTP_403_FORBIDDEN,
            headers={"Retry-After": str(self.block_duration)}
        )
    
    def _create_rate_limit_response(self) -> Response:
        """Crée une réponse de rate limiting."""
        return PlainTextResponse(
            content="Rate limit exceeded. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(self.rate_limit_window)}
        )
    
    def _create_attack_response(self, attack_type: AttackType) -> Response:
        """Crée une réponse pour attaque détectée."""
        return PlainTextResponse(
            content="Request blocked due to suspicious activity.",
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    def _create_honeypot_response(self) -> Response:
        """Crée une réponse honeypot réaliste."""
        # Réponse qui semble réelle pour tromper les attaquants
        fake_content = """<!DOCTYPE html>
<html>
<head><title>Admin Login</title></head>
<body>
<form action="/admin/login" method="post">
<input type="text" name="username" placeholder="Username">
<input type="password" name="password" placeholder="Password">
<input type="submit" value="Login">
</form>
</body>
</html>"""
        return Response(
            content=fake_content,
            status_code=200,
            media_type="text/html"
        )
    
    def get_security_stats(self) -> Dict:
        """Retourne les statistiques de sécurité."""
        current_time = time.time()
        
        return {
            "blocked_ips": len(self.blocked_ips),
            "total_ips_monitored": len(self.ip_stats),
            "active_blocks": sum(
                1 for stats in self.ip_stats.values() 
                if stats.blocked_until > current_time
            ),
            "security_events_24h": len([
                e for e in self.security_events 
                if current_time - e.timestamp < 86400
            ]),
            "events_by_type": {
                attack_type.value: len([
                    e for e in self.security_events 
                    if e.attack_type == attack_type and current_time - e.timestamp < 86400
                ]) 
                for attack_type in AttackType
            },
            "threat_levels": {
                level.value: len([
                    e for e in self.security_events 
                    if e.threat_level == level and current_time - e.timestamp < 86400
                ])
                for level in ThreatLevel
            }
        }

# Instance globale du middleware de sécurité
security_middleware = AdvancedSecurityMiddleware()

async def initialize_security_middleware(redis_client: Optional[redis.Redis] = None):
    """Initialise le middleware de sécurité."""
    security_middleware.redis_client = redis_client
    logger.info("🛡️ Advanced Security Middleware initialized")
    return security_middleware