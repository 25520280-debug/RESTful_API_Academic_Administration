# Dùng cho việc băm và xác minh mật khẩu.
import bcrypt

# Tạo, giải mã, xác minh JSON Web Token. 
import jwt

from datetime import datetime, timedelta, timezone

# Đọc secret key.
from app.config import settings

# Tên thuật toán ký xác minh JWT.
ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 30


def hash_password(password: str) -> str:
    """ Hàm băm mật khẩu. """

    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:    # Giới hạn đầu vào ít hơn 72 bytes, vì thư viện bcrypt nhận đầu vào ít hơn 72 bytes.
        raise ValueError("Password exceeds 72 bytes.")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()    # Tạo dữ liệu ngẫu nhiên thêm vào chuỗi mật khẩu khi băm.
    )

    return hashed.decode("utf-8")


def verify_password(
        plain_password: str,
        hashed_password: str
) -> bool:
    """ Hàm xác minh mật khẩu. """

    password_bytes = plain_password.encode("utf-8")

    if len(password_bytes) > 72:
        return False

    return bcrypt.checkpw(
        password_bytes,
        hashed_password.encode("utf-8")
    )


def create_access_token(
        username: str,
        role: str
) -> str:
    """ Hàm tạo JWT Access Token. """

    now = datetime.now(timezone.utc)

    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """ Hàm giải mã và xác minh JWT. """

    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[ALGORITHM]
    )