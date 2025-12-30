from passlib.context import CryptContext

# Use pbkdf2_sha256 instead of bcrypt to avoid bcrypt backend issues
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    # Make sure it's a string
    plain_password = str(plain_password)
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    plain_password = str(plain_password)
    return pwd_context.verify(plain_password, hashed_password)
