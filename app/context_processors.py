from .models import ContactMessage
from django.urls import reverse

def unread_messages_count(request):
    if request.user.is_authenticated and request.user.is_staff:
        count = ContactMessage.objects.filter(is_read=False).count()
    else:
        count = 0
    return {'unread_messages_count': count}


LANGUAGE_ROUTE_PAIRS = {
    "home": ("home", "home_mr"),
    "about": ("about", "about_mr"),
    "news": ("news", "news_mr"),
    "gallery": ("gallery", "gallery_mr"),
    "services": ("services", "services_mr"),
    "public_issues": ("public_issues", "public_issues_mr"),
    "contact": ("contact", "contact_mr"),
    "schemes": ("schemes", "schemes_mr"),
    "faq": ("faq", "faq_mr"),
    "press": ("press", "press_mr"),
    "join": ("join", "join_mr"),
}


def seo_alternates(request):
    match = getattr(request, "resolver_match", None)
    if not match or match.url_name not in LANGUAGE_ROUTE_PAIRS:
        return {}

    english_name, marathi_name = LANGUAGE_ROUTE_PAIRS[match.url_name]
    return {
        "alternate_en_url": request.build_absolute_uri(reverse(english_name)),
        "alternate_mr_url": request.build_absolute_uri(reverse(marathi_name)),
    }
