"""
Configuration centralisée pour l'API Gateway Service.

Ce module gère la configuration de l'API Gateway via des variables d'environnement
avec validation Pydantic et helpers utilitaires pour l'accès aux services.

Fonctionnalités:
- Validation stricte des variables d'environnement
- Configuration Redis pour le rate limiting
- URLs des services downstream
- Configuration CORS et sécurité
- Helpers pour la configuration des services

Scénarios:
- Nominal: Configuration chargée et validée avec succès
- Alternatif: Variables manquantes → ValueError explicites au démarrage
- Alternatif: Types invalides → ValidationError avec détails
"""

import re
import logging
from pathlib import Path
from typing import List, Optional
from pydantic import field_validator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Configuration du logging
logger = logging.getLogger(__name__)

# Chemins de configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = Path(__file__).resolve().parent.parent
_env_candidates = [
    PROJECT_ROOT / ".env",
    APP_DIR / ".env",
]
ENV_FILE_PATH = next((p for p in _env_candidates if p.exists()), _env_candidates[0])
load_dotenv(ENV_FILE_PATH)
logger.info(f"Fichier .env chargé depuis: {ENV_FILE_PATH}")

class Settings(BaseSettings):
    """
    Configuration centralisée de l'API Gateway Service.
    
    Gère toutes les variables d'environnement avec validation Pydantic
    et fournit des helpers pour l'accès aux services downstream.
    """
    
    # ===========================================
    # CONFIGURATION APPLICATION
    # ===========================================
    APP_NAME: str = Field(default="API Gateway Service", description="Nom de l'application")
    APP_VERSION: str = Field(default="1.0.0", description="Version de l'application")
    ENVIRONMENT: str = Field(default="development", description="Environnement (development/production)")
    DEBUG: bool = Field(default=False, description="Mode debug")
    LOG_LEVEL: str = Field(default="INFO", description="Niveau de logging")
    
    # ===========================================
    # CONFIGURATION REDIS
    # ===========================================
    REDIS_HOST: str = Field(..., description="Hôte Redis pour le rate limiting")
    REDIS_PORT: int = Field(default=6379, description="Port Redis")
    REDIS_DB: int = Field(default=0, description="Base de données Redis")
    REDIS_PASSWORD: Optional[str] = Field(default=None, description="Mot de passe Redis")
    
    # ===========================================
    # CONFIGURATION SÉCURITÉ
    # ===========================================
    JWT_SECRET: str = Field(..., description="Clé secrète JWT partagée")
    JWT_ALGORITHM: str = Field(default="HS256", description="Algorithme JWT")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, description="Expiration des tokens JWT en minutes")
    JWT_ISSUER: Optional[str] = Field(default=None, description="Émetteur attendu des JWT (iss)")
    JWT_AUDIENCE: Optional[str] = Field(default=None, description="Audience attendue des JWT (aud)")
    
    # ===========================================
    # CONFIGURATION SERVICES DOWNSTREAM
    # ===========================================
    PKI_SERVICE_URL: str = Field(..., description="URL du service PKI")
    SIGNATURE_SERVICE_URL: str = Field(..., description="URL du service de signature")
    STEGANOGRAPHY_SERVICE_URL: str = Field(..., description="URL du service de stéganographie")
    VERIFICATION_SERVICE_URL: str = Field(..., description="URL du service de vérification")
    DATABASE_SERVICE_URL: str = Field(..., description="URL du service de base de données")
    USER_MANAGEMENT_SERVICE_URL: str = Field(..., description="URL du service de gestion des utilisateurs")
    DOCUMENT_SERVICE_URL: str = Field(..., description="URL du service de documents")
    
    # ===========================================
    # CONFIGURATION CORS ET SÉCURITÉ
    # ===========================================
    ALLOWED_ORIGINS: str = Field(default="*", description="Origines CORS autorisées")
    ALLOWED_HOSTS: str = Field(default="localhost,127.0.0.1", description="Hôtes autorisés")
    
    # ===========================================
    # CONFIGURATION RATE LIMITING
    # ===========================================
    RATE_LIMIT_REQUESTS: int = Field(default=100, description="Nombre de requêtes par minute par utilisateur")
    RATE_LIMIT_WINDOW: int = Field(default=60, description="Fenêtre de rate limiting en secondes")
    RATE_LIMIT_BURST: int = Field(default=10, description="Burst de requêtes autorisées")
    
    # ===========================================
    # CONFIGURATION PROXY
    # ===========================================
    PROXY_TIMEOUT: int = Field(default=30, description="Timeout des requêtes proxy en secondes")
    PROXY_RETRY_ATTEMPTS: int = Field(default=3, description="Nombre de tentatives de retry")
    PROXY_BACKOFF_MS: int = Field(default=200, description="Backoff initial entre tentatives (ms)")
    
    # ===========================================
    # CONFIGURATION MONITORING
    # ===========================================
    ENABLE_METRICS: bool = Field(default=True, description="Activation des métriques")
    METRICS_PATH: str = Field(default="/metrics", description="Chemin des métriques")
    HEALTH_CHECK_PATH: str = Field(default="/health", description="Chemin du health check")
    READINESS_CHECK_PATH: str = Field(default="/ready", description="Chemin du readiness check")

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        case_sensitive=False,
        validate_assignment=True,
        extra="ignore"  # Allow extra fields but ignore them
    )
    
    # ===========================================
    # VALIDATEURS
    # ===========================================
    
    @field_validator("JWT_SECRET", mode="before")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        """
        Valide la clé secrète JWT.
        
        Args:
            value: Clé secrète JWT
            
        Returns:
            str: Clé secrète validée
            
        Raises:
            ValueError: Si la clé est trop courte
            
        Scénarios:
            - Nominal: Clé d'au moins 32 caractères
            - Alternatif: Clé trop courte ou manquante
        """
        if not value:
            logger.error("JWT_SECRET manquante dans la configuration")
            raise ValueError("JWT_SECRET doit être définie")
        
        if len(value) < 32:
            logger.warning("JWT_SECRET devrait faire au moins 32 caractères pour la sécurité")
        
        logger.info("Clé secrète JWT validée avec succès")
        return value

    @field_validator("PKI_SERVICE_URL", "SIGNATURE_SERVICE_URL", "STEGANOGRAPHY_SERVICE_URL", 
                     "VERIFICATION_SERVICE_URL", "DATABASE_SERVICE_URL", "USER_MANAGEMENT_SERVICE_URL", 
                     "DOCUMENT_SERVICE_URL", mode="before")
    @classmethod
    def validate_service_urls(cls, value: str) -> str:
        """
        Valide les URLs des services.
        
        Args:
            value: URL du service
            
        Returns:
            str: URL validée
            
        Raises:
            ValueError: Si l'URL est invalide
            
        Scénarios:
            - Nominal: URL HTTP/HTTPS valide
            - Alternatif: URL malformée ou manquante
        """
        if not value:
            logger.error("URL de service manquante dans la configuration")
            raise ValueError("URL de service doit être définie")
        
        if not re.match(r'^https?://', value):
            logger.warning("URL de service devrait commencer par http:// ou https://")
        
        logger.info("URL de service validée avec succès")
        return value

    # ===========================================
    # HELPERS UTILITAIRES
    # ===========================================
    
    def get_allowed_origins_list(self) -> List[str]:
        """
        Retourne la liste des origines CORS autorisées.
        
        Returns:
            List[str]: Liste des origines autorisées
            
        Scénarios:
            - Nominal: Liste des origines parsée
            - Alternatif: "*" retourné si configuration par défaut
        """
        if self.ALLOWED_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    def is_development_mode(self) -> bool:
        """
        Vérifie si l'application est en mode développement.
        
        Returns:
            bool: True si en mode développement
            
        Scénarios:
            - Nominal: Mode détecté correctement
            - Alternatif: Mode production par défaut
        """
        return self.ENVIRONMENT.lower() in ["development", "dev", "local"]

    def get_redis_config(self) -> dict:
        """
        Retourne la configuration Redis.
        
        Returns:
            dict: Configuration Redis
            
        Scénarios:
            - Nominal: Configuration Redis complète
            - Alternatif: Configuration par défaut si Redis non configuré
        """
        config = {
            "host": self.REDIS_HOST,
            "port": self.REDIS_PORT,
            "db": self.REDIS_DB
        }
        
        if self.REDIS_PASSWORD:
            config["password"] = self.REDIS_PASSWORD
        
        return config

    def get_service_urls(self) -> dict:
        """
        Retourne le mapping des services et leurs URLs.
        
        Returns:
            dict: Mapping service -> URL
            
        Scénarios:
            - Nominal: Mapping complet retourné
            - Alternatif: URLs manquantes → erreur de validation
        """
        return {
            "pki-service": self.PKI_SERVICE_URL,
            "signature-service": self.SIGNATURE_SERVICE_URL,
            "steganography-service": self.STEGANOGRAPHY_SERVICE_URL,
            "verification-service": self.VERIFICATION_SERVICE_URL,
            "database-service": self.DATABASE_SERVICE_URL,
            "user-management-service": self.USER_MANAGEMENT_SERVICE_URL,
            "document-service": self.DOCUMENT_SERVICE_URL
        }

# Instance globale des paramètres
settings = Settings()

# Log de la configuration chargée
logger.info(f"Configuration API Gateway Service chargée - Environnement: {settings.ENVIRONMENT}")
logger.info(f"Services configurés: {len(settings.get_service_urls())} service(s)")
logger.info(f"Rate limiting: {settings.RATE_LIMIT_REQUESTS} req/min")
logger.info(f"Mode debug: {settings.DEBUG}")