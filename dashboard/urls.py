from django.urls import path
from . import views

urlpatterns = [

    # Dashboard Home
    path("", views.dashboard_home, name="dashboard_home"),
    path("visitors/", views.visitor_analytics, name="visitor_analytics"),

    # Gallery
    path("gallery/", views.gallery_list, name="gallery_list"),
    path("gallery/add/", views.gallery_add, name="gallery_add"),
    path("gallery/edit/<int:pk>/", views.gallery_edit, name="gallery_edit"),
    path("gallery/delete/<int:pk>/", views.gallery_delete, name="gallery_delete"),

    # Services
    path("services/", views.service_list, name="service_list"),
    path("services/add/", views.service_add, name="service_add"),
    path("services/edit/<int:pk>/", views.service_edit, name="service_edit"),
    path("services/delete/<int:pk>/", views.service_delete, name="service_delete"),

    # Public Issues
    path("public-issues/", views.issue_list, name="issue_list"),
    path("public-issues/add/", views.issue_add, name="issue_add"),
    path("public-issues/<int:pk>/", views.issue_detail, name="issue_detail"),
    path("public-issues/edit/<int:pk>/", views.issue_edit, name="issue_edit"),
    path("public-issues/delete/<int:pk>/", views.issue_delete, name="issue_delete"),

    # Contact Messages
    path("contact-messages/", views.contact_list, name="contact_list"),
    path("contact-messages/<int:pk>/", views.contact_detail, name="contact_detail"),
    path("contact-messages/edit/<int:pk>/", views.contact_edit, name="contact_edit"),
    path("contact-messages/delete/<int:pk>/", views.contact_delete, name="contact_delete"),

    # Join registrations
    path("join/", views.join_list, name="join_list"),
    path("join/<int:pk>/", views.join_detail, name="join_detail"),
    path("join/<int:pk>/review/", views.join_toggle_review, name="join_toggle_review"),
    path("join/<int:pk>/delete/", views.join_delete, name="join_delete"),

# =====================================================
# News
# =====================================================

path("news/", views.news_list, name="news_list"),
path("news/add/", views.news_add, name="news_add"),
path("news/edit/<int:pk>/", views.news_edit, name="news_edit"),
path("news/delete/<int:pk>/", views.news_delete, name="news_delete"),

]
