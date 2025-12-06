from datetime import datetime, timedelta
from jose import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from database import users_collection
from utils import verify_password
from bson import ObjectId

SECRET_KEY = "MY_SECRET_KEY_123"
ALGORITHM = "HS256"

# Use HTTP Bearer Auth instead of OAuth2PasswordBearer
security = HTTPBearer()


async def authenticate_user(email: str, password: str):
    user = await users_collection.find_one({"email": email})
    if not user:
        return False

    if not verify_password(password, user["password"]):
        return False

    user["id"] = str(user["_id"])
    return user


def create_token(data: dict):
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(hours=5)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials   # read token from header
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        email = payload.get("email")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")

        user = await users_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid token")

        user["id"] = str(user["_id"])
        user["role"] = user.get("role", "user")
        return user

    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

async def admin_required(user=Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
