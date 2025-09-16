"""
Constants shared across the API Gateway Service.

This module defines the common constants used throughout the
API Gateway Service for service routing and user management.
"""

from enum import Enum
from typing import List


class ServiceNames:
    """Service names for routing and discovery."""
    
    PKI_SERVICE = "pki-service"
    SIGNATURE_SERVICE = "signature-service"
    STEGANOGRAPHY_SERVICE = "steganography-service"
    VERIFICATION_SERVICE = "verification-service"
    DATABASE_SERVICE = "database-service"
    USER_MANAGEMENT_SERVICE = "user-management-service"
    DOCUMENT_SERVICE = "document-service"
    
    @classmethod
    def all(cls) -> List[str]:
        """Return all service names."""
        return [
            cls.PKI_SERVICE,
            cls.SIGNATURE_SERVICE,
            cls.STEGANOGRAPHY_SERVICE,
            cls.VERIFICATION_SERVICE,
            cls.DATABASE_SERVICE,
            cls.USER_MANAGEMENT_SERVICE,
            cls.DOCUMENT_SERVICE,
        ]


class UserRoles(Enum):
    """User roles for authorization."""
    
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"
    SERVICE = "service"
    
    def __str__(self) -> str:
        """Return string representation."""
        return self.value
    
    @classmethod
    def from_string(cls, role_str: str) -> "UserRoles":
        """Create UserRole from string value."""
        try:
            return cls(role_str.lower())
        except ValueError:
            return cls.GUEST
    
    @classmethod
    def all(cls) -> List[str]:
        """Return all role values."""
        return [role.value for role in cls]
    
    def has_admin_access(self) -> bool:
        """Check if role has admin access."""
        return self in [self.ADMIN, self.SERVICE]
    
    def has_user_access(self) -> bool:
        """Check if role has user-level access."""
        return self in [self.ADMIN, self.SERVICE, self.USER]
    
    def can_access_service(self, service_name: str) -> bool:
        """Check if role can access specific service."""
        if self.has_admin_access():
            return True
        
        # Basic user access rules
        user_allowed_services = [
            ServiceNames.DOCUMENT_SERVICE,
            ServiceNames.VERIFICATION_SERVICE,
        ]
        
        return self.has_user_access() and service_name in user_allowed_services


# Service health status constants
class ServiceStatus:
    """Service health status constants."""
    
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


# Circuit breaker states
class CircuitBreakerState:
    """Circuit breaker state constants."""
    
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


# Load balancing strategies
class LoadBalancingStrategy:
    """Load balancing strategy constants."""
    
    ROUND_ROBIN = "round_robin"
    WEIGHTED = "weighted"
    HEALTH_BASED = "health_based"
    LEAST_CONNECTIONS = "least_connections"


# Cache constants
class CacheConstants:
    """Cache-related constants."""
    
    DEFAULT_TTL = 300  # 5 minutes
    SHORT_TTL = 60     # 1 minute
    LONG_TTL = 3600    # 1 hour
    
    # Cache key prefixes
    SERVICE_KEY_PREFIX = "service:"
    USER_KEY_PREFIX = "user:"
    RESPONSE_KEY_PREFIX = "response:"
    HEALTH_KEY_PREFIX = "health:"


# Rate limiting constants
class RateLimitConstants:
    """Rate limiting constants."""
    
    DEFAULT_REQUESTS_PER_MINUTE = 100
    ADMIN_REQUESTS_PER_MINUTE = 500
    GUEST_REQUESTS_PER_MINUTE = 20
    
    BURST_MULTIPLIER = 1.5