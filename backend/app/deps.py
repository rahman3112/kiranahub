"""Authentication and role-based access dependencies."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AuthenticationError, ForbiddenError
from app.models import Role, User, Vendor, VendorStatus
from app.security import decode_access_token

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise AuthenticationError("Not authenticated")
    user_id = decode_access_token(credentials.credentials)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise AuthenticationError("Invalid or expired token")
    return user


def require_role(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ForbiddenError(f"This action requires role: {', '.join(roles)}")
        return user
    return checker


require_admin = require_role(Role.ADMIN)
require_customer = require_role(Role.CUSTOMER)


def require_approved_vendor(user: User = Depends(require_role(Role.VENDOR))) -> Vendor:
    vendor = user.vendor
    if vendor is None or vendor.status != VendorStatus.APPROVED:
        raise ForbiddenError("Your vendor account is not approved yet")
    return vendor
