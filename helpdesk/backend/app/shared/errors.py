"""Business failures shared by services and HTTP adapters."""


class DomainError(Exception):
    """Carry the existing status, code, message and reasons to the adapter."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str | None = None,
        reasons: tuple[str, ...] = (),
    ) -> None:
        self.status = status
        self.code = code
        self.message = message or code
        self.reasons = reasons
