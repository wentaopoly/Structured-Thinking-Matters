"""ToolChoice live runtime 的不可变配置与审计记录。"""
from types import MappingProxyType

from toolchoice_freeze import CONCURRENCY

LIVE_OPENAI_SDK = "2.32.0"
LIVE_HTTPX_SDK = "0.28.1"
LIVE_BASE_URL_HOST = "llm-proxy.ftai.chat"
LIVE_BASE_URL_PATH = "/v1"
LIVE_LOCK_SHA256 = "fa31ee42d4ce43060af4bee5f8ce32d47fca3ed4a85bbdbdc0d0386c9ce9796b"
LIVE_RUNTIME_DEPENDENCIES = MappingProxyType({
    "annotated-types": "0.8.0",
    "anyio": "4.14.2",
    "certifi": "2026.7.22",
    "distro": "1.9.0",
    "h11": "0.16.0",
    "httpcore": "1.0.9",
    "httpx": LIVE_HTTPX_SDK,
    "idna": "3.18",
    "jiter": "0.16.0",
    "openai": LIVE_OPENAI_SDK,
    "pydantic": "2.13.4",
    "pydantic-core": "2.46.4",
    "sniffio": "1.3.1",
    "tqdm": "4.69.1",
    "typing-extensions": "4.16.0",
    "typing-inspection": "0.4.2",
})
HTTP_TIMEOUT_SECONDS = 480.0


def expected_transport_audit() -> dict[str, object]:
    """返回 qualification 与 full 必须共同绑定的精确配置。"""
    return {
        "sdk_version": LIVE_OPENAI_SDK,
        "httpx_version": LIVE_HTTPX_SDK,
        "max_connections": CONCURRENCY,
        "max_keepalive_connections": CONCURRENCY,
        "retries": 0,
        "timeout": HTTP_TIMEOUT_SECONDS,
        "base_url_host": LIVE_BASE_URL_HOST,
        "lock_sha256": LIVE_LOCK_SHA256,
        "runtime_dependencies": dict(LIVE_RUNTIME_DEPENDENCIES),
    }
