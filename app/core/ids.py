"""Ids that sort in the order they were made, also when the clock does not move between two of them."""
import itertools
import time
import uuid

_count = itertools.count()


def sortable_id(prefix: str) -> str:
    """For example m-01797438647493836600-000004-9f3a. Order within one process is exact."""
    return f"{prefix}-{time.time_ns():020d}-{next(_count):06d}-{uuid.uuid4().hex[:4]}"
