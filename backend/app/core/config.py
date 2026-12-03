from functools import lru_cache
from urllib.parse import quote_plus
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / backend/.env."""

    APP_NAME: str = "AI-Powered Smart Student Transportation and Community Ride-Sharing System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Microsoft SQL Server
    MSSQL_SERVER: str = r".\SQLEXPRESS"
    MSSQL_DATABASE: str = "SmartStudentTransportDB"
    MSSQL_DRIVER: str = "ODBC Driver 18 for SQL Server"
    MSSQL_TRUSTED_CONNECTION: str = "yes"
    MSSQL_TRUST_SERVER_CERTIFICATE: str = "yes"
    MSSQL_USERNAME: str = ""
    MSSQL_PASSWORD: str = ""
    DATABASE_URL_OVERRIDE: str = ""

    # Security
    JWT_SECRET_KEY: str = "dev-only-replace-in-env"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    # Public Bus Feed Integration
    ENABLE_OFFICIAL_BUS_FEED: bool = False
    OFFICIAL_BUS_FEED_PROVIDER: str = "APSRTC_GTFS_RT_PLACEHOLDER"
    OFFICIAL_BUS_FEED_URL: str = ""
    OFFICIAL_BUS_FEED_API_KEY: str = ""
    BUS_STALE_THRESHOLD_SECONDS: int = 90

    # Routing
    OSRM_BASE_URL: str = ""

    # Configurable Matching Engine Weights
    MATCH_WEIGHT_ROUTE_SIMILARITY: float = 0.35
    MATCH_WEIGHT_PICKUP_PROXIMITY: float = 0.20
    MATCH_WEIGHT_TIME_COMPATIBILITY: float = 0.20
    MATCH_WEIGHT_DESTINATION_PROXIMITY: float = 0.15
    MATCH_WEIGHT_RIDER_RATING: float = 0.10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    def validate_runtime_security(self) -> None:
        """Fail fast outside dev/test environments if JWT_SECRET_KEY uses an insecure default."""
        env = self.APP_ENV.strip().lower()
        if env in ("development", "dev", "test"):
            return
        weak_prefixes = ("dev-only", "change_me", "replace")
        key = self.JWT_SECRET_KEY.strip()
        if len(key) < 32 or key.lower().startswith(weak_prefixes):
            raise ValueError(
                "Insecure JWT_SECRET_KEY configured for non-development APP_ENV. "
                "Set a strong 32+ character random secret in backend/.env."
            )

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.DATABASE_URL_OVERRIDE:
            return self.DATABASE_URL_OVERRIDE

        driver_enc = quote_plus(self.MSSQL_DRIVER)
        if self.MSSQL_TRUSTED_CONNECTION.lower() in ("yes", "true", "1"):
            odbc_str = (
                f"DRIVER={{{self.MSSQL_DRIVER}}};"
                f"SERVER={self.MSSQL_SERVER};"
                f"DATABASE={self.MSSQL_DATABASE};"
                f"Trusted_Connection=yes;"
                f"TrustServerCertificate={self.MSSQL_TRUST_SERVER_CERTIFICATE};"
            )
            return f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"

        user_enc = quote_plus(self.MSSQL_USERNAME)
        pwd_enc = quote_plus(self.MSSQL_PASSWORD)
        return (
            f"mssql+pyodbc://{user_enc}:{pwd_enc}@{self.MSSQL_SERVER}/{self.MSSQL_DATABASE}"
            f"?driver={driver_enc}&TrustServerCertificate={self.MSSQL_TRUST_SERVER_CERTIFICATE}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
