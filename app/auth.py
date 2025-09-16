"""
Routes d'authentification pour l'API Gateway Service.

Ce module fournit les endpoints d'authentification centralisés pour
obtenir des tokens JWT et gérer l'authentification des utilisateurs.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from jose import jwt
from datetime import datetime, timedelta
from app.settings import settings
from app.shared.constants import UserRoles
import logging
import hashlib

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

class UserLogin(BaseModel):
    username: str
    password: str

# Endpoint temporaire pour le développement - À SUPPRIMER EN PRODUCTION
@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Endpoint d'authentification temporaire pour le développement.
    
    ⚠️ ATTENTION: Cet endpoint utilise des credentials codés en dur.
    EN PRODUCTION, intégrer avec le user-management-service.
    
    Args:
        form_data: Données de connexion (username/password)
        
    Returns:
        Token: Token JWT d'accès avec expiration
        
    Raises:
        HTTPException: 401 si les credentials sont invalides
    """
    # Vérification temporaire avec credentials développement
    dev_user = getattr(settings, "DEV_USER", "admin")
    dev_password = getattr(settings, "DEV_PASSWORD", "admin")
    
    if form_data.username != dev_user or form_data.password != dev_password:
        logger.warning(f"Tentative de connexion échouée pour: {form_data.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nom d'utilisateur ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Création du token JWT
    expires_delta = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.utcnow() + expires_delta
    
    to_encode = {
        "sub": form_data.username,
        "roles": [UserRoles.ADMIN, UserRoles.STUDENT],  # Rôles par défaut pour le développement
        "exp": expire,
        "iat": datetime.utcnow(),
        "iss": getattr(settings, "JWT_ISSUER", "schools-platform"),
        "aud": getattr(settings, "JWT_AUDIENCE", "schools-users")
    }
    
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    
    logger.info(f"Token JWT généré pour l'utilisateur: {form_data.username}")
    
    return {
        "access_token": encoded_jwt,
        "token_type": "bearer",
        "expires_in": int(expires_delta.total_seconds())
    }

@router.post("/verify")
async def verify_token(token: str):
    """
    Endpoint de vérification de token (pour les services internes).
    
    Args:
        token: Token JWT à vérifier
        
    Returns:
        dict: Informations de l'utilisateur si le token est valide
        
    Raises:
        HTTPException: 401 si le token est invalide
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        user = payload.get("sub")
        roles = payload.get("roles", [])
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token invalide"
            )
        
        return {
            "user": user,
            "roles": roles,
            "expires": payload.get("exp"),
            "valid": True
        }
        
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide"
        )

# TODO: En production, remplacer par l'intégration avec user-management-service
"""
@router.post("/token")  # Version production
async def authenticate_user(form_data: OAuth2PasswordRequestForm = Depends()):
    # 1. Appeler user-management-service pour vérifier les credentials
    # 2. Récupérer les rôles et permissions de l'utilisateur
    # 3. Générer un token JWT avec les bonnes informations
    # 4. Logger l'événement d'authentification
    pass
"""