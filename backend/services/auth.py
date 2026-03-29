import logging
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Auth is handled by Supabase on the frontend. Backend accepts all requests."""
    return {"sub": "user", "email": "user@autocase.local"}
