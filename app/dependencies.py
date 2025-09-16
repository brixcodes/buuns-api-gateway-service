from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from fastapi_limiter import FastAPILimiter
from jose import JWTError, jwt
from app.settings import settings
import redis.asyncio as redis
import logging
from typing import AsyncGenerator, Optional
import asyncio
import httpx

logger = logging.getLogger(__name__)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    max_retries = 3
    retry_delay = 1
    for attempt in range(max_retries):
        try:
            client = await redis.from_url(
                f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
                password=settings.REDIS_PASSWORD,
                decode_responses=True,
                max_connections=100,
                socket_timeout=5,
            )
            await client.ping()
            logger.info("Connexion à Redis réussie")
            yield client
            await client.close()
            return
        except redis.RedisError as e:
            logger.error(f"Échec de la connexion à Redis (tentative {attempt + 1}) : {str(e)}")
            if attempt < max_retries - 1:
                await asyncio.sleep(retry_delay)
                retry_delay *= 2
            else:
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Impossible de se connecter à Redis")

async def init_limiter():
    async for redis_client in get_redis():
        await FastAPILimiter.init(redis_client)
        logger.info("Limiteur de requêtes initialisé")

def get_current_user(required_role: Optional[str] = None):
    async def _get_user(token: str = Depends(oauth2_scheme)):
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM]
            )
            user = payload.get("sub")
            roles = payload.get("roles", [])
            if user is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Utilisateur non authentifié")
            if required_role and required_role not in roles:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès interdit : rôle insuffisant")
            return {"user": user, "roles": roles}
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalide")
    return _get_user