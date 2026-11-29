"""OTP delivery port: get a one-time code to a phone number or an email.

SMS, email or anything else is one adapter file. The OTP service never sees the channel.
"""
from typing import Protocol


class OtpDeliveryPort(Protocol):
    def send(self, identifier: str, code: str, purpose: str) -> None: ...
