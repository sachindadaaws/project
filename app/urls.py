from django.urls import path
from django.contrib.sitemaps.views import sitemap

from .sitemaps import PublicPagesSitemap
from . import views
urlpatterns = [
    path('', views.home, name='home'),
    path('analytics/event/', views.analytics_event, name='analytics_event'),
    path('sitemap.xml', sitemap, {'sitemaps': {'public': PublicPagesSitemap}}, name='sitemap'),
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('media/gallery/<str:filename>', views.public_gallery_image, name='public_gallery_image'),
    path('media/news/<str:filename>', views.public_news_image, name='public_news_image'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    # path('news/', views.news, name='news'),
        path('faq/', views.faq, name='faq'),

    path('schemes/', views.schemes, name='schemes'),
path('services/', views.services, name='services'),
    path('press/', views.press, name='press'),
    path('join/', views.join, name='join'),
    path('stock/', views.stock, name='stock'),
    path("admin-login/", views.admin_login, name="admin_login"),
    path("admin-logout/", views.admin_logout, name="admin_logout"),
    path("contact-submissions/", views.contact_submissions, name="contact_submissions"),
    path("contact-submissions/delete/<int:pk>/", views.delete_contact_message, name="delete_contact_message"),
path("contact-submissions/mark-read/<int:pk>/", views.mark_as_read, name="mark_as_read"),
    path("contact-submissions/download-pdf/", views.download_contact_pdf, name="download_contact_pdf"),
    path('team-member/delete/<int:pk>/', views.delete_team_member, name='delete_team_member'),
    path('admin/team-members/download/', views.download_team_members_pdf, name='download_team_members_pdf'),
    path('team-member/<int:pk>/reviewed/', views.mark_team_member_reviewed, name='mark_team_member_reviewed'),
    path('team-member/<int:pk>/unreviewed/', views.mark_team_member_unreviewed, name='mark_team_member_unreviewed'),

path('team-member/pdf/', views.download_team_members_pdf, name='download_team_members_pdf'),



    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('disclaimer/', views.disclaimer, name='disclaimer'),



    
    
    path('public-issues/', views.public_issues, name='public_issues'),
    path('gallery/', views.gallery_view, name='gallery'),
path('news/', views.news, name='news'),

# ================= MARATHI WEBSITE =================

path("mr/", views.home_mr, name="home_mr"),
path("mr/about/", views.about_mr, name="about_mr"),
path("mr/news/", views.news_mr, name="news_mr"),
path("mr/gallery/", views.gallery_mr, name="gallery_mr"),
path("mr/public-issues/", views.public_issues_mr, name="public_issues_mr"),
path("mr/services/", views.services_mr, name="services_mr"),
path("mr/contact/", views.contact_mr, name="contact_mr"),
path("mr/join/", views.join_mr, name="join_mr"),
path("mr/faq/", views.faq_mr, name="faq_mr"),
path("mr/schemes/", views.schemes_mr, name="schemes_mr"),
path("mr/press/", views.press_mr, name="press_mr"),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),


]
