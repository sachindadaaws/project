from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class PublicPagesSitemap(Sitemap):
    priority = 0.7
    changefreq = "weekly"

    def items(self):
        return [
            "home",
            "about",
            "news",
            "gallery",
            "services",
            "public_issues",
            "contact",
            "schemes",
            "faq",
            "press",
            "join",
            "privacy_policy",
            "disclaimer",
            "home_mr",
            "about_mr",
            "news_mr",
            "gallery_mr",
            "services_mr",
            "public_issues_mr",
            "contact_mr",
            "schemes_mr",
            "faq_mr",
            "press_mr",
            "join_mr",
        ]

    def location(self, item):
        return reverse(item)

    def get_priority(self, item):
        if item in {"home", "home_mr"}:
            return 1.0
        if item in {"news", "news_mr", "about", "about_mr"}:
            return 0.9
        return self.priority

    def get_changefreq(self, item):
        if item in {"news", "news_mr"}:
            return "daily"
        return self.changefreq
