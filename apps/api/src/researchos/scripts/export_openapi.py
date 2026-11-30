import json
import sys
from typing import Any

from pydantic import SecretStr

from researchos.core.settings import Settings
from researchos.main import create_app

PLACEHOLDER_DATABASE_URL = "postgresql+asyncpg://openapi-export@localhost/openapi-export"
PLACEHOLDER_REDIS_URL = "redis://localhost:6379/0"


def build_openapi_document() -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        app_env="test",
        database_url=SecretStr(PLACEHOLDER_DATABASE_URL),
        redis_url=SecretStr(PLACEHOLDER_REDIS_URL),
    )
    document: dict[str, Any] = create_app(settings).openapi()
    return document


def render_openapi_document() -> str:
    return json.dumps(build_openapi_document(), indent=2, sort_keys=True) + "\n"


def main() -> None:
    sys.stdout.write(render_openapi_document())


if __name__ == "__main__":
    main()
