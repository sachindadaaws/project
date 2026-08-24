from django.contrib import admin

from .models import (
    ContactMessage,
    Volunteer,
    TeamMember,
    News,
    IssueReport,
)




@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "phone",
        "grievance_type",
        "created_at",
        "is_read",
    )
    list_filter = (
        "grievance_type",
        "is_read",
        "created_at",
    )
    search_fields = (
        "name",
        "email",
        "phone",
        "message",
    )
    ordering = ("-created_at",)
    list_editable = ("is_read",)
    readonly_fields = ("created_at",)


@admin.register(Volunteer)
class VolunteerAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "phone",
        "created_at",
    )
    search_fields = (
        "name",
        "email",
        "phone",
    )
    list_filter = ("created_at",)
    ordering = ("-created_at",)


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "mobile_no",
        "created_at",
        "is_reviewed",
    )
    list_filter = (
        "is_reviewed",
        "created_at",
    )
    search_fields = (
        "name",
        "email",
        "mobile_no",
    )
    list_editable = ("is_reviewed",)
    ordering = ("-created_at",)


# @admin.register(Gallery)
# class GalleryAdmin(admin.ModelAdmin):
#     list_display = (
#         "title",
#         "category",
#         "created_at",
#     )
#     search_fields = (
#         "title",
#         "category",
#     )
#     list_filter = (
#         "category",
#         "created_at",
#     )
#     ordering = ("-created_at",)
@admin.register(News)
class NewsAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "category",
        "is_featured",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "category",
        "is_featured",
        "created_at",
    )

    search_fields = (
        "title",
        "description",
    )

    list_editable = (
        "is_featured",
    )

    ordering = (
        "-created_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )
@admin.register(IssueReport)
class IssueReportAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "village",
        "main_issue",
        "severity",
        "created_at",
    )
    list_filter = (
        "main_issue",
        "severity",
        "priority",
        "scheme",
    )
    search_fields = (
        "name",
        "village",
        "phone",
    )
    ordering = ("-created_at",)