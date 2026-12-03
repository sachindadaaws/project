import re
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from PIL import Image

from .models import (
    ContactMessage,
    Gallery,
    News,
    PageDailyStat,
    PublicIssue,
    SessionConversion,
    SessionPageVisit,
    VisitorDailyStat,
)


class DashboardWorkflowTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="dashboard-admin",
            password="test-password",
        )
        self.client.force_login(user)

    def test_overview_shows_real_counts_and_recent_work_queues(self):
        PublicIssue.objects.create(
            name="Asha Patil",
            mobile="9876543210",
            village="Pune",
            subject="Road repair",
        )
        ContactMessage.objects.create(
            name="Ravi Shah",
            email="ravi@example.com",
            mobile="9876543211",
            subject="Water supply",
            message="Please review the water supply issue.",
        )

        response = self.client.get("/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Issues awaiting action")
        self.assertContains(response, "Road repair")
        self.assertContains(response, "Water supply")
        self.assertContains(response, "Content at a glance")

    def test_issue_status_filter_only_changes_results_not_global_totals(self):
        PublicIssue.objects.create(
            name="Asha Patil",
            mobile="9876543210",
            village="Pune",
            subject="Road repair",
            status="Pending",
        )
        PublicIssue.objects.create(
            name="Ravi Shah",
            mobile="9876543211",
            village="Pune",
            subject="Street lights",
            status="Completed",
        )

        response = self.client.get("/dashboard/public-issues/?status=Pending")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["issue_count"], 2)
        self.assertEqual(response.context["pending_count"], 1)
        self.assertEqual(response.context["filtered_count"], 1)
        self.assertContains(response, "Road repair")
        self.assertNotContains(response, "Street lights")

    def test_contact_status_filter_preserves_selection_and_total_unread_count(self):
        ContactMessage.objects.create(
            name="Asha Patil",
            email="asha@example.com",
            mobile="9876543210",
            subject="Unread request",
            message="Please respond.",
            status="Unread",
        )
        ContactMessage.objects.create(
            name="Ravi Shah",
            email="ravi@example.com",
            mobile="9876543211",
            subject="Already read",
            message="This was handled.",
            status="Read",
        )

        response = self.client.get("/dashboard/contact-messages/?status=Unread")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["filtered_count"], 1)
        self.assertEqual(response.context["unread_count"], 1)
        self.assertContains(response, "Unread request")
        self.assertNotContains(response, "Already read")
        self.assertContains(response, '<option value="Unread" selected>')

    def test_existing_stock_gallery_images_are_admin_managed(self):
        gallery = Gallery.objects.get(title="Public Event")
        self.assertGreaterEqual(Gallery.objects.count(), 26)

        admin_response = self.client.get(reverse("gallery_list"), {"category": "Events"})
        stock_response = self.client.get(reverse("stock"))
        gallery_response = self.client.get(reverse("gallery"))
        image_response = self.client.get(gallery.image.url)
        uploaded_date = date_format(gallery.created_at, "d M Y")

        self.assertEqual(admin_response.status_code, 200)
        self.assertContains(admin_response, "Public Event")
        self.assertContains(admin_response, uploaded_date)
        self.assertContains(admin_response, reverse("gallery_edit", args=[gallery.pk]))
        self.assertContains(admin_response, reverse("gallery_delete", args=[gallery.pk]))
        self.assertContains(stock_response, "Public Event")
        self.assertNotContains(stock_response, uploaded_date)
        self.assertContains(stock_response, 'data-image-url="' + gallery.image.url + '"')
        self.assertContains(stock_response, 'id="galleryLightboxDownload" href="" download')
        self.assertContains(stock_response, "managed-gallery-lightbox-close")
        self.assertContains(gallery_response, "Public Event")
        self.assertNotContains(gallery_response, uploaded_date)
        self.assertContains(gallery_response, "managed-gallery-download")
        self.assertEqual(image_response.status_code, 200)
        self.assertTrue(image_response["Content-Type"].startswith("image/"))
        download_response = self.client.get(gallery.image.url + "?download=1")
        self.assertEqual(download_response.status_code, 200)
        self.assertTrue(download_response["Content-Disposition"].startswith("attachment;"))
        self.assertEqual(self.client.get("/media/gallery/missing-image.jpg").status_code, 404)

        edit_response = self.client.post(
            reverse("gallery_edit", args=[gallery.pk]),
            {"title": "Edited from admin", "category": "Events"},
        )
        self.assertEqual(edit_response.status_code, 302)
        self.assertContains(self.client.get(reverse("stock")), "Edited from admin")

        delete_response = self.client.post(
            reverse("gallery_delete", args=[gallery.pk])
        )
        self.assertEqual(delete_response.status_code, 302)
        self.assertFalse(Gallery.objects.filter(pk=gallery.pk).exists())
        self.assertNotContains(self.client.get(reverse("stock")), "Edited from admin")

    def test_admin_gallery_upload_appears_on_public_gallery(self):
        image_buffer = BytesIO()
        Image.new("RGB", (1, 1), color="orange").save(image_buffer, format="PNG")
        upload = SimpleUploadedFile(
            "admin-upload.png",
            image_buffer.getvalue(),
            content_type="image/png",
        )

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse("gallery_add"),
                    {"title": "New admin photo", "category": "Events", "image": upload},
                )

                self.assertEqual(response.status_code, 302)
                gallery = Gallery.objects.get(title="New admin photo")
                self.assertTrue(Path(gallery.image.path).is_file())
                self.assertContains(self.client.get(reverse("stock")), "New admin photo")


class VisitorAnalyticsTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="analytics-admin",
            password="test-password",
        )
        self.client.force_login(user)

    def test_analytics_report_filters_daily_and_monthly_totals(self):
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)
        VisitorDailyStat.objects.create(
            visitor_key="visitor-a",
            visit_date=today,
            page_views=5,
            landing_page="home",
            is_returning=False,
            source="Direct",
            device_type="mobile",
            language="en",
        )
        VisitorDailyStat.objects.create(
            visitor_key="visitor-b",
            visit_date=today,
            page_views=3,
            landing_page="home_mr",
            is_returning=True,
            source="example.com",
            device_type="desktop",
            language="mr",
        )
        VisitorDailyStat.objects.create(
            visitor_key="visitor-c",
            visit_date=yesterday,
            page_views=2,
            landing_page="news",
            is_returning=False,
        )
        PageDailyStat.objects.create(
            page_name="home",
            visit_date=today,
            views=8,
        )

        monthly = self.client.get(
            reverse("visitor_analytics"),
            {"period": "month", "month": today.strftime("%Y-%m")},
        )
        daily = self.client.get(
            reverse("visitor_analytics"),
            {"period": "day", "date": today.isoformat()},
        )

        self.assertEqual(monthly.status_code, 200)
        self.assertEqual(monthly.context["totals"]["visitors"], 3)
        self.assertEqual(monthly.context["totals"]["returning_visitors"], 1)
        self.assertEqual(monthly.context["totals"]["page_views"], 10)
        self.assertEqual(daily.context["totals"]["visitors"], 2)
        self.assertEqual(daily.context["totals"]["page_views"], 8)
        self.assertContains(monthly, "Most viewed pages")

    def test_public_page_views_are_aggregated_without_storing_raw_cookie(self):
        public_client = self.client_class()
        first_response = public_client.get(reverse("privacy_policy"))
        second_response = public_client.get(reverse("about"))

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertIn("site_visitor_id", first_response.cookies)
        self.assertEqual(VisitorDailyStat.objects.count(), 1)
        daily_stat = VisitorDailyStat.objects.get()
        self.assertEqual(daily_stat.page_views, 2)
        self.assertNotEqual(daily_stat.visitor_key, first_response.cookies["site_visitor_id"].value)
        self.assertEqual(PageDailyStat.objects.count(), 2)

    def test_authenticated_public_views_count_but_dashboard_pages_do_not(self):
        public_response = self.client.get(reverse("home"))
        dashboard_response = self.client.get(reverse("dashboard_home"))

        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertEqual(VisitorDailyStat.objects.count(), 1)
        self.assertEqual(VisitorDailyStat.objects.get().page_views, 1)

    def test_session_page_order_and_allowed_click_conversions_are_recorded(self):
        public_client = self.client_class()
        public_client.get(reverse("home"))
        public_client.get(reverse("about"))

        page_visits = list(SessionPageVisit.objects.order_by("visited_at", "pk"))
        self.assertEqual(len(page_visits), 2)
        self.assertEqual(page_visits[0].page_name, "home")
        self.assertEqual(page_visits[1].previous_page, "home")
        self.assertEqual(page_visits[0].session_key, page_visits[1].session_key)

        conversion_response = public_client.post(
            reverse("analytics_event"),
            {"action": "whatsapp"},
        )
        invalid_response = public_client.post(
            reverse("analytics_event"),
            {"action": "unknown"},
        )

        self.assertEqual(conversion_response.status_code, 204)
        self.assertEqual(invalid_response.status_code, 400)
        self.assertEqual(SessionConversion.objects.count(), 1)
        self.assertEqual(SessionConversion.objects.get().action, "whatsapp")
        report = self.client.get(reverse("visitor_analytics"))
        self.assertContains(report, "home")
        self.assertContains(report, "WhatsApp click")

    def test_click_event_endpoint_enforces_csrf(self):
        public_client = Client(enforce_csrf_checks=True)
        page_response = public_client.get(reverse("home"))
        token_match = re.search(
            r'name="csrfmiddlewaretoken" value="([^"]+)"',
            page_response.content.decode(),
        )

        self.assertIsNotNone(token_match)
        self.assertEqual(
            public_client.post(
                reverse("analytics_event"),
                {"action": "whatsapp"},
            ).status_code,
            403,
        )
        response = public_client.post(
            reverse("analytics_event"),
            {"action": "whatsapp"},
            HTTP_X_CSRFTOKEN=token_match.group(1),
        )

        self.assertEqual(response.status_code, 204)
        self.assertEqual(SessionConversion.objects.count(), 1)

    def test_successful_public_forms_record_conversions_without_form_data(self):
        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
        ):
            contact_client = self.client_class()
            contact_client.get(reverse("contact"))
            contact_response = contact_client.post(
                reverse("contact"),
                {
                    "name": "Test Citizen",
                    "email": "citizen@example.com",
                    "phone": "9876543210",
                    "subject": "Test request",
                    "grievance_type": "Other",
                    "message": "Test message",
                },
            )

            join_client = self.client_class()
            join_client.get(reverse("join"))
            join_response = join_client.post(
                reverse("join"),
                {
                    "name": "Test Volunteer",
                    "email": "volunteer@example.com",
                    "mobile_no": "9876543211",
                    "address": "Akkalkot",
                    "message": "Interested in helping",
                },
            )

        issue_client = self.client_class()
        issue_client.get(reverse("public_issues"))
        issue_response = issue_client.post(
            reverse("public_issues"),
            {
                "name": "Test Reporter",
                "village": "Akkalkot",
                "phone": "9876543212",
                "main_issue": "Road repair",
            },
        )

        self.assertEqual(contact_response.status_code, 302)
        self.assertEqual(join_response.status_code, 302)
        self.assertEqual(issue_response.status_code, 200)
        self.assertCountEqual(
            SessionConversion.objects.values_list("action", flat=True),
            ["contact_message", "volunteer_join", "issue_report"],
        )


class DashboardNewsManagementTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="news-admin",
            password="test-password",
        )
        self.client.force_login(user)

    @staticmethod
    def image_upload(name):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="orange").save(image_buffer, format="PNG")
        return SimpleUploadedFile(
            name,
            image_buffer.getvalue(),
            content_type="image/png",
        )

    def test_news_crud_edits_bilingual_content_without_replacing_image(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                add_response = self.client.post(
                    reverse("news_add"),
                    {
                        "title": "Community health camp",
                        "title_mr": "आरोग्य शिबिर",
                        "image": self.image_upload("health-camp.png"),
                        "category": "healthcare",
                        "description": "A free health camp was held.",
                        "description_mr": "मोफत आरोग्य शिबिर आयोजित केले.",
                        "is_featured": "on",
                    },
                )

                self.assertRedirects(add_response, reverse("news_list"))
                news = News.objects.get()
                existing_image = news.image.name

                edit_response = self.client.post(
                    reverse("news_edit", args=[news.pk]),
                    {
                        "title": "Updated health camp",
                        "title_mr": "आरोग्य शिबिर अपडेट",
                        "category": "healthcare",
                        "description": "Updated English details.",
                        "description_mr": "मराठी तपशील अपडेट.",
                        "is_featured": "on",
                    },
                )

                self.assertRedirects(edit_response, reverse("news_list"))
                news.refresh_from_db()
                self.assertEqual(news.title, "Updated health camp")
                self.assertEqual(news.title_mr, "आरोग्य शिबिर अपडेट")
                self.assertEqual(news.image.name, existing_image)
                self.assertContains(
                    self.client.get(reverse("news_list")),
                    "Updated health camp",
                )

                delete_response = self.client.post(
                    reverse("news_delete", args=[news.pk])
                )

                self.assertRedirects(delete_response, reverse("news_list"))
                self.assertFalse(News.objects.filter(pk=news.pk).exists())

    def test_news_list_filters_by_marathi_search_category_and_featured_status(self):
        News.objects.create(
            title="Education grant",
            title_mr="विद्यार्थी अनुदान",
            image="news/education.png",
            category="education",
            description="Grant details",
            is_featured=True,
        )
        News.objects.create(
            title="Road update",
            title_mr="रस्ता अपडेट",
            image="news/roads.png",
            category="infrastructure",
            description="Road details",
            is_featured=False,
        )
        previous_month = timezone.localtime(timezone.now()).replace(day=1) - timedelta(days=1)
        older_news = News.objects.get(title="Road update")
        News.objects.filter(pk=older_news.pk).update(created_at=previous_month)
        current_month = timezone.localtime(
            News.objects.get(title="Education grant").created_at
        ).strftime("%Y-%m")

        response = self.client.get(
            reverse("news_list"),
            {
                "search": "विद्यार्थी",
                "category": "education",
                "featured": "yes",
                "month": current_month,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_count"], 2)
        self.assertEqual(response.context["result_count"], 1)
        self.assertContains(response, "विद्यार्थी अनुदान")
        self.assertNotContains(response, "रस्ता अपडेट")

    def test_news_admin_paginates_long_lists(self):
        for index in range(13):
            News.objects.create(
                title="Admin story {}".format(index),
                image="news/admin-{}.png".format(index),
                category="education",
                description="Admin list pagination.",
            )

        first_page = self.client.get(reverse("news_list"))
        second_page = self.client.get(reverse("news_list"), {"page": 2})

        self.assertEqual(first_page.context["page_obj"].paginator.count, 13)
        self.assertEqual(len(first_page.context["news"]), 12)
        self.assertEqual(len(second_page.context["news"]), 1)
        self.assertContains(first_page, "Page 1 of 2")
        self.assertContains(second_page, "Page 2 of 2")
