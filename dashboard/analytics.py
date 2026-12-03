import logging
import uuid

from django.conf import settings
from django.db import DatabaseError
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import SessionConversion


logger = logging.getLogger(__name__)
SESSION_COOKIE = "site_session_id"


def record_conversion(request, action):
    allowed_actions = {value for value, _ in SessionConversion.ACTION_CHOICES}
    if action not in allowed_actions:
        raise ValueError("Unsupported analytics conversion action.")

    session_id = request.COOKIES.get(SESSION_COOKIE, "")
    try:
        session_id = str(uuid.UUID(session_id))
    except (ValueError, AttributeError, TypeError):
        return

    session_key = salted_hmac(
        "visitor-session",
        session_id,
        secret=settings.SECRET_KEY,
    ).hexdigest()
    page_name = (
        request.resolver_match.url_name
        if request.resolver_match and request.resolver_match.url_name
        else "unknown"
    )[:100]

    try:
        SessionConversion.objects.create(
            session_key=session_key,
            action=action,
            visit_date=timezone.localdate(),
            occurred_at=timezone.now(),
            page_name=page_name,
        )
    except DatabaseError:
        logger.exception("Could not record an anonymous analytics conversion.")
