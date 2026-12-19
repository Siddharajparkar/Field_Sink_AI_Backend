"""Fake vision adapter for tests: reads nothing, so no code is ever invented."""
from app.providers.vision.interface import PhotoReading

IS_FAKE = True


class FakeVision:
    def __init__(self, reading: PhotoReading | None = None):
        self.reading = reading or PhotoReading()
        self.calls = 0

    def read(self, image: bytes, content_type: str) -> PhotoReading:
        self.calls += 1
        return self.reading


def create() -> FakeVision:
    return FakeVision()
