"""Fake OTP delivery: keeps the code in memory so tests and dev can read it.

This is the ONLY place a code can be read back. Never selectable in production.
"""
import logging

IS_FAKE = True
log = logging.getLogger(__name__)


class FakeOtpDelivery:
    def __init__(self):
        self.outbox: list[tuple[str, str, str]] = []  # (identifier, code, purpose)

    def send(self, identifier: str, code: str, purpose: str) -> None:
        self.outbox.append((identifier, code, purpose))
        # Dev and test only (this adapter is refused in production): shows the code in the backend terminal.
        log.info("FAKE OTP for %s (%s): %s", identifier, purpose, code)

    def last_code(self, identifier: str) -> str | None:
        for ident, code, _ in reversed(self.outbox):
            if ident == identifier:
                return code
        return None


def create() -> FakeOtpDelivery:
    return FakeOtpDelivery()
