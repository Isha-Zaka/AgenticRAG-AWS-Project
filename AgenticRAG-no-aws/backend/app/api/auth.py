import jwt
from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Depends

bearer=HTTPBearer(auto_error=False)
def current_user(request:Request, credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
    if not credentials: raise HTTPException(401,'Authentication required')
    try:
        data=jwt.decode(credentials.credentials, request.app.state.settings.api_token_secret, algorithms=['HS256'], audience='rag-backend', issuer='rag-frontend', options={'require':['sub','exp','aud','iss']})
        if not data['sub']: raise ValueError()
        return data['sub']
    except (jwt.InvalidTokenError,ValueError): raise HTTPException(401,'Invalid token')
