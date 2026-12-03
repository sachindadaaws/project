from datetime import timedelta
from io import BytesIO
import smtplib
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core import mail
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from dashboard.models import ContactMessage, News, PublicIssue, Service

from .models import TeamMember


class PublicNewsPageTests(TestCase):
    @staticmethod
    def image_upload(name):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="blue").save(image_buffer, format="PNG")
        return SimpleUploadedFile(
            name,
            image_buffer.getvalue(),
            content_type="image/png",
        )

    def test_public_news_pages_use_dashboard_content_and_filters(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                featured = News.objects.create(
                    title="Community projects approved",
                    title_mr="समुदाय प्रकल्पांना मंजुरी",
                    image=self.image_upload("featured.png"),
                    category="infrastructure",
                    description="Projects to improve local services.",
                    description_mr="स्थानिक सेवांमध्ये सुधारणा करणारे प्रकल्प.",
                    is_featured=True,
                )
                News.objects.create(
                    title="Farmer training program",
                    title_mr="शेतकरी प्रशिक्षण कार्यक्रम",
                    image=self.image_upload("training.png"),
                    category="agriculture",
                    description="Training for modern irrigation.",
                    description_mr="आधुनिक सिंचनासाठी प्रशिक्षण.",
                )

                english_response = self.client.get(reverse("news"))
                marathi_response = self.client.get(reverse("news_mr"))
                filtered_response = self.client.get(
                    reverse("news"),
                    {"search": "सिंचन", "category": "agriculture"},
                )
                featured_only_response = self.client.get(
                    reverse("news"),
                    {"category": "infrastructure"},
                )
                image_response = self.client.get(featured.image.url)

                self.assertEqual(english_response.status_code, 200)
                self.assertContains(english_response, "Community projects approved")
                self.assertContains(english_response, "Farmer training program")
                self.assertContains(marathi_response, "समुदाय प्रकल्पांना मंजुरी")
                self.assertContains(marathi_response, "शेतकरी प्रशिक्षण कार्यक्रम")
                self.assertEqual(filtered_response.context["result_count"], 1)
                self.assertContains(filtered_response, "Farmer training program")
                self.assertNotContains(filtered_response, "Community projects approved")
                self.assertContains(featured_only_response, "Community projects approved")
                self.assertNotContains(featured_only_response, "No matching updates")
                self.assertEqual(image_response.status_code, 200)
                self.assertTrue(image_response["Content-Type"].startswith("image/"))
                image_response.close()

    def test_marathi_page_falls_back_to_english_when_translation_is_missing(self):
        News.objects.create(
            title="Public meeting",
            image="news/meeting.png",
            category="social",
            description="A public meeting was held.",
        )

        response = self.client.get(reverse("news_mr"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Public meeting")
        self.assertContains(response, "A public meeting was held.")

    def test_public_news_is_paginated_and_filterable_by_archive_month(self):
        current_story = News.objects.create(
            title="Current month update",
            image="news/current.png",
            category="education",
            description="Current update.",
        )
        older_story = News.objects.create(
            title="Previous month update",
            image="news/previous.png",
            category="education",
            description="Older update.",
        )
        previous_month = timezone.localtime(timezone.now()).replace(day=1) - timedelta(days=1)
        News.objects.filter(pk=older_story.pk).update(created_at=previous_month)
        for index in range(6):
            News.objects.create(
                title="Recent update {}".format(index),
                image="news/recent-{}.png".format(index),
                category="education",
                description="Recent update.",
            )

        first_page = self.client.get(reverse("news"))
        second_page = self.client.get(reverse("news"), {"page": 2})
        current_month = timezone.localtime(current_story.created_at).strftime("%Y-%m")
        archive_page = self.client.get(
            reverse("news"),
            {"month": current_month, "page": 2},
        )

        self.assertEqual(first_page.context["page_obj"].paginator.count, 8)
        self.assertEqual(len(first_page.context["news_items"]), 6)
        self.assertEqual(len(second_page.context["news_items"]), 2)
        self.assertEqual(archive_page.context["result_count"], 7)
        self.assertContains(archive_page, "Current month update")
        self.assertNotContains(archive_page, "Previous month update")


class SearchEngineDiscoveryTests(TestCase):
    def test_homepage_has_canonical_metadata_and_person_identity(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sachin Kalyanshetti | MLA, Akkalkot")
        self.assertContains(response, 'name="description"')
        self.assertContains(response, 'rel="canonical" href="http://testserver/"')
        self.assertContains(response, 'hreflang="mr-IN" href="http://testserver/mr/"')
        self.assertContains(response, '"@type": "Person"')
        self.assertContains(response, '"name": "Sachin Kalyanshetti"')

    def test_sitemap_and_robots_file_expose_public_pages_to_crawlers(self):
        sitemap_response = self.client.get(reverse("sitemap"))
        robots_response = self.client.get(reverse("robots_txt"))

        self.assertEqual(sitemap_response.status_code, 200)
        self.assertEqual(sitemap_response["Content-Type"], "application/xml")
        self.assertContains(sitemap_response, "http://testserver/about/")
        self.assertContains(sitemap_response, "http://testserver/contact/")
        self.assertContains(sitemap_response, "http://testserver/mr/news/")
        self.assertNotContains(sitemap_response, "http://testserver/dashboard/")
        self.assertEqual(robots_response.status_code, 200)
        self.assertEqual(robots_response["Content-Type"], "text/plain")
        self.assertContains(robots_response, "Sitemap: http://testserver/sitemap.xml")
        self.assertContains(robots_response, "Disallow: /dashboard/")


class PublicIssueReportSubmissionTests(TestCase):
    def test_submission_saves_all_survey_answers(self):
        response = self.client.post(
            reverse("public_issues"),
            {
                "name": "Test Citizen",
                "village": "Akkalkot",
                "address": "Near the bus stand",
                "phone": "9876543210",
                "main_issue": "Water Supply",
                "severity": "High",
                "duration": "1 to 3 years",
                "impact": "Many households",
                "priority": "Water & Sanitation",
                "scheme": "Partially",
                "reported": "Yes",
                "roads": "Average",
                "water": "Sometimes",
                "jobs": "Poor",
                "service": "Healthcare",
                "satisfaction": "Neutral",
                "area_type": "Rural",
                "suggestion": "Improve the local water supply.",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Thank you for sharing your concern.")
        report = PublicIssue.objects.get()
        self.assertEqual(report.village, "Akkalkot")
        self.assertEqual(report.impact, "Many households")
        self.assertEqual(report.reported, "Yes")
        self.assertEqual(report.service, "Healthcare")
        self.assertEqual(report.satisfaction, "Neutral")
        self.assertEqual(report.area_type, "Rural")
        self.assertEqual(report.description, "Improve the local water supply.")

        admin = get_user_model().objects.create_user(username="admin")
        self.client.force_login(admin)
        dashboard_response = self.client.get(reverse("issue_list"))
        self.assertContains(dashboard_response, "Test Citizen")

    def test_optional_survey_answers_can_be_skipped(self):
        response = self.client.post(
            reverse("public_issues"),
            {
                "name": "Test Citizen",
                "village": "Akkalkot",
                "phone": "9876543210",
                "main_issue": "Roads & Infrastructure",
            },
        )

        self.assertEqual(response.status_code, 200)
        report = PublicIssue.objects.get()
        self.assertEqual(report.severity, "")
        self.assertEqual(report.impact, "")
        self.assertEqual(report.reported, "")
        self.assertEqual(report.service, "")
        self.assertEqual(report.satisfaction, "")
        self.assertEqual(report.area_type, "")
        self.assertEqual(report.description, "")

    def test_missing_required_details_are_rejected(self):
        response = self.client.post(
            reverse("public_issues"),
            {
                "name": "Test Citizen",
                "village": "Akkalkot",
                "main_issue": "Water Supply",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please provide your name, area, phone number")
        self.assertEqual(response.context["form_data"]["name"], "Test Citizen")
        self.assertFalse(PublicIssue.objects.exists())

    def test_marathi_submission_saves_report_and_shows_confirmation(self):
        response = self.client.post(
            reverse("public_issues_mr"),
            {
                "name": "सुरेश पाटील",
                "village": "अक्कलकोट",
                "phone": "9876543210",
                "main_issue": "Water Supply",
                "severity": "High",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "आपली समस्या मांडल्याबद्दल धन्यवाद.")
        report = PublicIssue.objects.get()
        self.assertEqual(report.name, "सुरेश पाटील")
        self.assertEqual(report.village, "अक्कलकोट")
        self.assertEqual(report.subject, "Water Supply")
        self.assertEqual(report.severity, "High")

    def test_marathi_submission_shows_localized_required_field_error(self):
        response = self.client.post(
            reverse("public_issues_mr"),
            {
                "name": "सुरेश पाटील",
                "village": "अक्कलकोट",
                "main_issue": "Water Supply",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "कृपया आपले नाव, परिसर, दूरध्वनी क्रमांक आणि मुख्य समस्या भरा.")
        self.assertEqual(response.context["form_data"]["name"], "सुरेश पाटील")
        self.assertFalse(PublicIssue.objects.exists())


class CitizenServicesPageTests(TestCase):
    def test_marathi_services_are_localized_and_searchable_in_marathi(self):
        response = self.client.get(
            reverse("services_mr"),
            {"q": "शेतकरी", "category": "agriculture"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_schemes"], 27)
        self.assertEqual(response.context["result_count"], 3)
        self.assertEqual(response.context["active_category"], "agriculture")
        self.assertContains(response, "पीएम किसान सन्मान निधी")
        self.assertContains(response, "पिकांसाठी विमा संरक्षण")
        self.assertContains(response, "शेती")

    def test_marathi_services_pagination_keeps_catalog_results(self):
        response = self.client.get(
            reverse("services_mr"),
            {"category": "all", "page": 2},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["page_obj"].paginator.count, 27)
        self.assertContains(response, "पुढील")

    def test_search_finds_schemes_by_everyday_need(self):
        response = self.client.get(reverse("services"), {"q": "farmer"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 3)
        self.assertContains(response, "PM Kisan")
        self.assertContains(response, "PM Fasal Bima Yojana")

    def test_public_catalogue_uses_dashboard_service_edits(self):
        scheme = Service.objects.get(title="PM Kisan")
        scheme.benefits = "Updated benefit from the dashboard"
        scheme.save()

        response = self.client.get(reverse("services"), {"q": "farmer"})

        self.assertContains(response, "Updated benefit from the dashboard")

    def test_category_filters_and_pagination_preserve_scheme_results(self):
        agriculture_response = self.client.get(
            reverse("services"),
            {"category": "agriculture"},
        )
        page_two_response = self.client.get(
            reverse("services"),
            {"category": "all", "page": 2},
        )

        self.assertEqual(agriculture_response.context["result_count"], 3)
        self.assertEqual(agriculture_response.context["active_category"], "agriculture")
        self.assertEqual(page_two_response.context["page_obj"].number, 2)
        self.assertEqual(page_two_response.context["page_obj"].paginator.count, 27)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class EnglishContactPageTests(TestCase):
    def test_contact_submission_is_saved_for_dashboard_review(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "Alex Citizen",
                "email": "alex@example.com",
                "phone": "9876543210",
                "subject": "Road repair",
                "grievance_type": "Infrastructure Issues",
                "message": "Please review the damaged road.",
            },
        )

        self.assertRedirects(response, reverse("contact"))
        message = ContactMessage.objects.get()
        self.assertEqual(message.mobile, "9876543210")

        admin = get_user_model().objects.create_user(username="admin")
        self.client.force_login(admin)
        dashboard_response = self.client.get(reverse("contact_list"))
        self.assertContains(dashboard_response, "Alex Citizen")


class DashboardServiceManagementTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_user(username="admin")
        self.client.force_login(admin)

    def test_service_list_shows_real_totals_and_filterable_service_cards(self):
        Service.objects.create(
            title="Inactive clinic service",
            category="health",
            description="A test service that is not currently published.",
            icon="fa-hospital",
            button_text="Learn more",
            button_link="https://example.com/clinic",
            status=False,
        )

        response = self.client.get(reverse("service_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["service_counts"]["total"], Service.objects.count())
        self.assertEqual(response.context["service_counts"]["inactive"], 1)
        self.assertContains(response, 'data-status="inactive"')
        self.assertContains(response, "serviceCategory")
        self.assertContains(response, "resetServiceFilters")

    def test_service_admin_pages_render_scheme_fields(self):
        add_response = self.client.get(reverse("service_add"))
        service = Service.objects.get(title="PM Kisan")
        edit_response = self.client.get(
            reverse("service_edit", args=[service.pk])
        )
        list_response = self.client.get(reverse("service_list"))

        self.assertEqual(add_response.status_code, 200)
        self.assertContains(add_response, "Show this service in the public schemes catalogue")
        self.assertContains(add_response, "Benefits")
        self.assertContains(edit_response, "Eligibility")
        self.assertContains(list_response, "PM Kisan")


class DashboardJoinManagementTests(TestCase):
    def test_dashboard_can_mark_a_join_registration_reviewed(self):
        member = TeamMember.objects.create(
            name="Asha Patil",
            email="asha@example.com",
            mobile_no="9876543210",
            address="Akkalkot",
        )
        admin = get_user_model().objects.create_user(username="admin")
        self.client.force_login(admin)

        response = self.client.post(
            reverse("join_toggle_review", args=[member.pk])
        )

        self.assertRedirects(
            response,
            reverse("join_detail", args=[member.pk]),
        )
        member.refresh_from_db()
        self.assertTrue(member.is_reviewed)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class MarathiContactPageTests(TestCase):
    def test_marathi_contact_form_starts_without_model_default_values(self):
        response = self.client.get(reverse("contact_mr"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["subject"].value(), "")
        self.assertEqual(response.context["form"]["grievance_type"].value(), "")
        self.assertEqual(response.context["form"]["message"].value(), "")

    def test_marathi_contact_form_saves_message_and_notifies_office(self):
        response = self.client.post(
            reverse("contact_mr"),
            {
                "name": "सुरेश पाटील",
                "email": "suresh@example.com",
                "phone": "9876543210",
                "subject": "पाणीपुरवठ्याबाबत",
                "grievance_type": "Water Supply",
                "message": "आमच्या परिसरात नियमित पाणीपुरवठा होत नाही.",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "आपला संदेश यशस्वीपणे पाठवला आहे.")
        contact_message = ContactMessage.objects.get()
        self.assertEqual(contact_message.name, "सुरेश पाटील")
        self.assertEqual(contact_message.grievance_type, "Water Supply")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["amp2052@gmail.com"])

        admin = get_user_model().objects.create_user(username="admin")
        self.client.force_login(admin)
        dashboard_response = self.client.get(reverse("contact_list"))
        self.assertContains(dashboard_response, "सुरेश पाटील")

    def test_invalid_marathi_contact_input_is_not_saved(self):
        response = self.client.post(
            reverse("contact_mr"),
            {
                "name": "सुरेश पाटील",
                "email": "अवैध",
                "phone": "9876543210",
                "subject": "पाणीपुरवठ्याबाबत",
                "grievance_type": "Water Supply",
                "message": "आमच्या परिसरात नियमित पाणीपुरवठा होत नाही.",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "कृपया आवश्यक माहिती तपासून पुन्हा प्रयत्न करा.")
        self.assertFalse(ContactMessage.objects.exists())

    def test_mail_failure_does_not_break_contact_submission_in_either_language(self):
        submissions = (
            (
                "contact",
                {
                    "name": "Asha Patil",
                    "email": "asha@example.com",
                    "phone": "9876543210",
                    "subject": "Water supply",
                    "grievance_type": "Water Supply",
                    "message": "Please help with the water supply.",
                },
                OSError,
            ),
            (
                "contact_mr",
                {
                    "name": "आशा पाटील",
                    "email": "asha.mr@example.com",
                    "phone": "9876543211",
                    "subject": "पाणीपुरवठा",
                    "grievance_type": "Water Supply",
                    "message": "कृपया पाणीपुरवठ्यासाठी मदत करा.",
                },
                smtplib.SMTPException,
            ),
        )

        with self.assertLogs("app.views", level="ERROR") as captured_logs:
            for route_name, form_data, mail_error in submissions:
                with self.subTest(route=route_name):
                    with patch(
                        "app.views.send_mail",
                        side_effect=mail_error("SMTP connection unavailable"),
                    ):
                        response = self.client.post(
                            reverse(route_name),
                            form_data,
                        )

                    self.assertRedirects(response, reverse(route_name))
                    self.assertTrue(
                        ContactMessage.objects.filter(email=form_data["email"]).exists()
                    )

        self.assertEqual(len(captured_logs.records), 2)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class JoinRegistrationTests(TestCase):
    def test_marathi_join_page_renders_localized_interest_choices(self):
        response = self.client.get(reverse("join_mr"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["interest_options"]), 8)
        self.assertContains(response, "सहभागासाठी नोंदणी करा")
        self.assertContains(response, "शेतीविषयक सहाय्य")

    def test_marathi_join_registration_saves_interest_and_sends_confirmation(self):
        response = self.client.post(
            reverse("join_mr"),
            {
                "name": "आशा पाटील",
                "email": "asha@example.com",
                "mobile_no": "9876543210",
                "address": "अक्कलकोट",
                "interests": ["Education initiatives", "Agricultural support"],
                "message": "मी स्थानिक कार्यक्रमांत मदत करू शकते.",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "आपली सहभागाची नोंदणी झाली आहे. धन्यवाद!")
        member = TeamMember.objects.get()
        self.assertEqual(member.address, "अक्कलकोट")
        self.assertIn(
            "Areas of interest: Education initiatives, Agricultural support",
            member.message,
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("स्वयंसेवक सहभागाबाबत", mail.outbox[0].subject)
        self.assertCountEqual(
            mail.outbox[0].to,
            ["asha@example.com", "amp2052@gmail.com"],
        )

        admin = get_user_model().objects.create_user(username="admin")
        self.client.force_login(admin)
        dashboard_response = self.client.get(reverse("join_list"))
        self.assertContains(dashboard_response, "आशा पाटील")

    def test_invalid_marathi_join_email_is_localized_and_not_saved(self):
        response = self.client.post(
            reverse("join_mr"),
            {
                "name": "आशा पाटील",
                "email": "अवैध",
                "mobile_no": "9876543210",
                "address": "अक्कलकोट",
                "interests": ["Education initiatives"],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "कृपया वैध ई-मेल पत्ता द्या.")
        self.assertEqual(
            response.context["form"]["interests"].value(),
            ["Education initiatives"],
        )
        self.assertFalse(TeamMember.objects.exists())

    def test_registration_saves_selected_interests_and_sends_confirmation(self):
        response = self.client.post(
            reverse("join"),
            {
                "name": "Asha Patil",
                "email": "asha@example.com",
                "mobile_no": "9876543210",
                "address": "Akkalkot",
                "interests": ["Education initiatives", "Youth development"],
                "message": "I can help with local events.",
            },
        )

        self.assertRedirects(response, reverse("join"))
        member = TeamMember.objects.get()
        self.assertEqual(member.address, "Akkalkot")
        self.assertIn(
            "Areas of interest: Education initiatives, Youth development",
            member.message,
        )
        self.assertIn("I can help with local events.", member.message)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Sachin Kalyanshetti Office", mail.outbox[0].subject)
        self.assertCountEqual(
            mail.outbox[0].to,
            ["asha@example.com", "amp2052@gmail.com"],
        )

    def test_invalid_email_does_not_create_registration(self):
        response = self.client.post(
            reverse("join"),
            {
                "name": "Asha Patil",
                "email": "not-an-email",
                "mobile_no": "9876543210",
                "address": "Akkalkot",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("email"))
        self.assertFalse(TeamMember.objects.exists())

    def test_mail_failure_does_not_break_join_submission_in_either_language(self):
        submissions = (
            (
                "join",
                {
                    "name": "Asha Patil",
                    "email": "asha@example.com",
                    "mobile_no": "9876543210",
                    "address": "Akkalkot",
                    "interests": ["Education initiatives"],
                    "message": "I can help with local events.",
                },
                OSError,
            ),
            (
                "join_mr",
                {
                    "name": "आशा पाटील",
                    "email": "asha.mr@example.com",
                    "mobile_no": "9876543211",
                    "address": "अक्कलकोट",
                    "interests": ["Education initiatives"],
                    "message": "मी स्थानिक कार्यक्रमांत मदत करू शकते.",
                },
                smtplib.SMTPException,
            ),
        )

        with self.assertLogs("app.views", level="ERROR") as captured_logs:
            for route_name, form_data, mail_error in submissions:
                with self.subTest(route=route_name):
                    with patch(
                        "app.views.send_mail",
                        side_effect=mail_error("SMTP connection unavailable"),
                    ):
                        response = self.client.post(
                            reverse(route_name),
                            form_data,
                        )

                    self.assertRedirects(response, reverse(route_name))
                    self.assertTrue(
                        TeamMember.objects.filter(email=form_data["email"]).exists()
                    )

        self.assertEqual(len(captured_logs.records), 2)


class MarathiFaqPageTests(TestCase):
    def test_faq_page_renders_localized_questions_and_marathi_links(self):
        response = self.client.get(reverse("faq_mr"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "सामान्य प्रश्नांची उत्तरे")
        self.assertContains(response, "योजना व सेवा")
        self.assertContains(response, reverse("services_mr"))
        self.assertContains(response, reverse("public_issues_mr"))
        self.assertContains(response, reverse("contact_mr"))
        self.assertEqual(
            response.content.decode().count('class="accordion-item faq-item"'),
            11,
        )


class FooterAvailabilityTests(TestCase):
    def test_english_footer_shows_anytime_availability_and_working_contact_links(self):
        response = self.client.get(reverse("faq"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Available anytime")
        self.assertContains(response, 'href="tel:+919876543210"')
        self.assertContains(response, 'href="mailto:office@mla.gov.in"')
        self.assertContains(response, 'id="scrollToTop"')
        self.assertContains(response, reverse("press"))

    def test_marathi_footer_shows_anytime_availability_and_working_contact_links(self):
        response = self.client.get(reverse("faq_mr"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "कधीही संपर्क साधा")
        self.assertContains(response, 'href="tel:+919876543210"')
        self.assertContains(response, 'href="mailto:office@mla.gov.in"')
        self.assertContains(response, 'id="scrollToTop"')
        self.assertContains(response, reverse("press_mr"))
