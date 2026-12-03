import logging
import re
import uuid
from urllib.parse import urlsplit

from django.conf import settings
from django.db import DatabaseError, transaction
from django.db.models import F
from django.utils.crypto import salted_hmac
from django.utils import timezone

from .models import PageDailyStat, SessionPageVisit, VisitorDailyStat


logger = logging.getLogger(__name__)
VISITOR_COOKIE = "site_visitor_id"
SESSION_COOKIE = "site_session_id"
VISITOR_COOKIE_MAX_AGE = 60 * 60 * 24 * 400
SESSION_COOKIE_MAX_AGE = 60 * 30
BOT_PATTERN = re.compile(r"bot|crawler|spider|preview|facebookexternalhit", re.I)


class VisitorAnalyticsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not self._should_track(request, response):
            return response

        visitor_id = request.COOKIES.get(VISITOR_COOKIE, "")
        try:
            visitor_id = str(uuid.UUID(visitor_id))
            has_visitor_cookie = True
        except (ValueError, AttributeError, TypeError):
            visitor_id = str(uuid.uuid4())
            has_visitor_cookie = False

        session_id = request.COOKIES.get(SESSION_COOKIE, "")
        try:
            session_id = str(uuid.UUID(session_id))
        except (ValueError, AttributeError, TypeError):
            session_id = str(uuid.uuid4())

        try:
            self._record_page_view(request, visitor_id, session_id)
        except DatabaseError:
            logger.exception("Could not record an anonymous visitor page view.")

        if not has_visitor_cookie:
            response.set_cookie(
                VISITOR_COOKIE,
                visitor_id,
                max_age=VISITOR_COOKIE_MAX_AGE,
                httponly=True,
                secure=request.is_secure(),
                samesite="Lax",
            )
        response.set_cookie(
            SESSION_COOKIE,
            session_id,
            max_age=SESSION_COOKIE_MAX_AGE,
            httponly=True,
            secure=request.is_secure(),
            samesite="Lax",
        )
        return response

    @staticmethod
    def _should_track(request, response):
        if request.method != "GET" or response.status_code != 200:
            return False
        if not response.get("Content-Type", "").startswith("text/html"):
            return False
        if request.path_info.startswith(("/dashboard/", "/admin/", "/static/", "/media/")):
            return False
        return not BOT_PATTERN.search(request.META.get("HTTP_USER_AGENT", ""))

    @staticmethod
    def _source(request):
        referrer = request.META.get("HTTP_REFERER", "")
        if not referrer:
            return "Direct"
        hostname = urlsplit(referrer).hostname
        if not hostname:
            return "Direct"
        current_host = urlsplit("//{}".format(request.get_host())).hostname
        return "Internal" if hostname.lower() == (current_host or "").lower() else hostname[:255]

    @staticmethod
    def _device_type(request):
        user_agent = request.META.get("HTTP_USER_AGENT", "")
        if re.search(r"ipad|tablet|kindle|silk", user_agent, re.I):
            return "tablet"
        if re.search(r"mobile|iphone|ipod|android", user_agent, re.I):
            return "mobile"
        return "desktop"

    def _record_page_view(self, request, visitor_id, session_id):
        today = timezone.localdate()
        visitor_key = salted_hmac(
            "visitor-analytics",
            visitor_id,
            secret=settings.SECRET_KEY,
        ).hexdigest()
        page_name = (
            request.resolver_match.url_name
            if request.resolver_match and request.resolver_match.url_name
            else "unknown"
        )[:100]
        language = "mr" if page_name.endswith("_mr") or request.path_info.startswith("/mr/") else "en"
        session_key = salted_hmac(
            "visitor-session",
            session_id,
            secret=settings.SECRET_KEY,
        ).hexdigest()

        with transaction.atomic():
            visitor_day, _ = VisitorDailyStat.objects.get_or_create(
                visitor_key=visitor_key,
                visit_date=today,
                defaults={
                    "is_returning": VisitorDailyStat.objects.filter(
                        visitor_key=visitor_key,
                        visit_date__lt=today,
                    ).exists(),
                    "landing_page": page_name,
                    "source": self._source(request),
                    "device_type": self._device_type(request),
                    "language": language,
                },
            )
            VisitorDailyStat.objects.filter(pk=visitor_day.pk).update(
                page_views=F("page_views") + 1
            )

            page_day, _ = PageDailyStat.objects.get_or_create(
                page_name=page_name,
                visit_date=today,
            )
            PageDailyStat.objects.filter(pk=page_day.pk).update(
                views=F("views") + 1
            )

            previous_visit = SessionPageVisit.objects.filter(
                session_key=session_key
            ).order_by("-visited_at", "-pk").first()
            SessionPageVisit.objects.create(
                session_key=session_key,
                visit_date=today,
                visited_at=timezone.now(),
                page_name=page_name,
                previous_page=previous_visit.page_name if previous_visit else "",
            )
