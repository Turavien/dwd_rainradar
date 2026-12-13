"""Validate HTTP cache validators before storage or transmission."""

from email.utils import format_datetime, parsedate_to_datetime
import re

from .models import ProductMetadata

_MAX_ETAG_LENGTH = 1024
_ETAG = re.compile(r'(?:W/)?"[\x21\x23-\x7e]*"')
_HTTP_DATE = re.compile(
    r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), [0-9]{2} "
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) "
    r"[0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT"
)


def _valid_etag(value: object) -> str | None:
    """Accept a single bounded ASCII entity tag, including weak tags."""
    if isinstance(value, str) and len(value) <= _MAX_ETAG_LENGTH and _ETAG.fullmatch(value):
        return value
    return None


def _valid_last_modified(value: object) -> str | None:
    """Accept only a canonical, valid IMF-fixdate."""
    if not isinstance(value, str) or len(value) != 29 or not _HTTP_DATE.fullmatch(value):
        return None
    try:
        date = parsedate_to_datetime(value)
    except ValueError:
        return None
    if format_datetime(date, usegmt=True) != value:
        return None
    return value


def validated_metadata(etag: object, last_modified: object) -> ProductMetadata:
    """Keep usable validators and discard invalid ones independently."""
    return ProductMetadata(
        etag=_valid_etag(etag),
        last_modified=_valid_last_modified(last_modified),
    )
