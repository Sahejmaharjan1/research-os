from collections.abc import Mapping
from contextvars import ContextVar, Token
from types import MappingProxyType

_EMPTY: Mapping[str, str] = MappingProxyType({})

_log_context: ContextVar[Mapping[str, str]] = ContextVar("log_context", default=_EMPTY)


def current_log_context() -> Mapping[str, str]:
    return _log_context.get()


def bind_log_context(**fields: str) -> Token[Mapping[str, str]]:
    merged = {**_log_context.get(), **fields}
    return _log_context.set(MappingProxyType(merged))


def reset_log_context(token: Token[Mapping[str, str]]) -> None:
    _log_context.reset(token)
