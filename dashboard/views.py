from datetime import date, datetime, timedelta

from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db.models import Count, Q, Sum
from django.db.models.functions import ExtractHour
from django.utils.dateparse import parse_date
from django.utils import timezone

from app.models import TeamMember
from .models import (
    Gallery,
    Service,
    PublicIssue,
    ContactMessage,
    News,
    PageDailyStat,
    SessionConversion,
    SessionPageVisit,
    VisitorDailyStat,
)

from .forms import (
    GalleryForm,
    ServiceForm,
    PublicIssueForm,
    ContactMessageForm,
    NewsForm,
)


# =====================================================
# Dashboard
# =====================================================

@login_required
def dashboard_home(request):
    today = timezone.localdate()
    return render(
        request,
        "dashboard/overview.html",
        {
            "today_visitor_count": VisitorDailyStat.objects.filter(
                visit_date=today
            ).count(),
            "gallery_count": Gallery.objects.count(),
            "issue_count": PublicIssue.objects.count(),
            "pending_issue_count": PublicIssue.objects.filter(
                status="Pending"
            ).count(),
            "contact_count": ContactMessage.objects.count(),
            "unread_contact_count": ContactMessage.objects.filter(
                status="Unread"
            ).count(),
            "join_count": TeamMember.objects.count(),
            "join_pending_count": TeamMember.objects.filter(
                is_reviewed=False
            ).count(),
            "service_count": Service.objects.filter(status=True).count(),
            "news_count": News.objects.count(),
            "latest_issues": PublicIssue.objects.order_by("-created_at")[:5],
            "latest_contacts": ContactMessage.objects.order_by("-created_at")[:5],
            "pending_joins": TeamMember.objects.filter(
                is_reviewed=False
            ).order_by("-created_at")[:5],
        },
    )


@login_required
def visitor_analytics(request):
    today = timezone.localdate()
    period = request.GET.get("period", "month")
    if period not in {"day", "month"}:
        period = "month"

    if period == "day":
        selected_date = parse_date(request.GET.get("date", "")) or today
        start_date = end_date = selected_date
        selected_month = selected_date.strftime("%Y-%m")
    else:
        selected_month = request.GET.get("month", today.strftime("%Y-%m"))
        try:
            month_start = datetime.strptime(selected_month, "%Y-%m").date()
            if month_start.strftime("%Y-%m") != selected_month:
                raise ValueError
        except ValueError:
            selected_month = today.strftime("%Y-%m")
            month_start = today.replace(day=1)

        start_date = month_start.replace(day=1)
        if start_date.month == 12:
            end_date = date(start_date.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(start_date.year, start_date.month + 1, 1) - timedelta(days=1)
        selected_date = today

    retention_cutoff = today - timedelta(days=400)
    VisitorDailyStat.objects.filter(visit_date__lt=retention_cutoff).delete()
    PageDailyStat.objects.filter(visit_date__lt=retention_cutoff).delete()
    SessionPageVisit.objects.filter(visit_date__lt=retention_cutoff).delete()
    SessionConversion.objects.filter(visit_date__lt=retention_cutoff).delete()

    visitor_days = VisitorDailyStat.objects.filter(
        visit_date__range=(start_date, end_date)
    )
    totals = visitor_days.aggregate(
        visitors=Count("pk"),
        returning_visitors=Count("pk", filter=Q(is_returning=True)),
        page_views=Sum("page_views"),
    )
    totals["page_views"] = totals["page_views"] or 0
    totals["new_visitors"] = totals["visitors"] - totals["returning_visitors"]
    totals["pages_per_visitor"] = (
        round(totals["page_views"] / totals["visitors"], 1)
        if totals["visitors"]
        else 0
    )

    daily_rows = {
        row["visit_date"]: row
        for row in visitor_days.values("visit_date").annotate(
            visitors=Count("pk"),
            returning_visitors=Count("pk", filter=Q(is_returning=True)),
            page_views=Sum("page_views"),
        )
    }
    trend = []
    current_day = start_date
    while current_day <= end_date:
        row = daily_rows.get(current_day, {})
        trend.append({
            "date": current_day,
            "visitors": row.get("visitors", 0),
            "returning_visitors": row.get("returning_visitors", 0),
            "page_views": row.get("page_views", 0),
        })
        current_day += timedelta(days=1)
    max_daily_visitors = max((row["visitors"] for row in trend), default=0)

    session_visits = SessionPageVisit.objects.filter(
        visit_date__range=(start_date, end_date)
    )
    session_counts = session_visits.values("session_key").annotate(
        page_count=Count("pk")
    )
    session_count = session_counts.count()
    single_page_sessions = session_counts.filter(page_count=1).count()
    session_page_views = session_visits.count()
    bounce_rate = (
        round(single_page_sessions / session_count * 100, 1)
        if session_count
        else 0
    )
    average_session_pages = (
        round(session_page_views / session_count, 1)
        if session_count
        else 0
    )
    active_sessions = (
        SessionPageVisit.objects.filter(
            visited_at__gte=timezone.now() - timedelta(minutes=5)
        )
        .values("session_key")
        .distinct()
        .count()
    )
    converted_sessions = (
        SessionConversion.objects.filter(
            visit_date__range=(start_date, end_date)
        )
        .values("session_key")
        .distinct()
        .count()
    )
    conversion_rate = (
        round(converted_sessions / session_count * 100, 1)
        if session_count
        else 0
    )
    flows = (
        session_visits.exclude(previous_page="")
        .values("previous_page", "page_name")
        .annotate(transitions=Count("pk"))
        .order_by("-transitions", "previous_page", "page_name")[:12]
    )
    conversion_labels = dict(SessionConversion.ACTION_CHOICES)
    conversions = list(
        SessionConversion.objects.filter(
            visit_date__range=(start_date, end_date)
        )
        .values("action")
        .annotate(
            events=Count("pk"),
            sessions=Count("session_key", distinct=True),
        )
        .order_by("-events", "action")
    )
    for conversion in conversions:
        conversion["label"] = conversion_labels[conversion["action"]]

    hourly_rows = []
    max_hourly_sessions = 0
    if period == "day":
        hourly_counts = {
            row["hour"]: row
            for row in session_visits.filter(visit_date=selected_date)
            .annotate(hour=ExtractHour("visited_at"))
            .values("hour")
            .annotate(
                page_views=Count("pk"),
                sessions=Count("session_key", distinct=True),
            )
        }
        hourly_rows = [
            {
                "hour": hour,
                "page_views": hourly_counts.get(hour, {}).get("page_views", 0),
                "sessions": hourly_counts.get(hour, {}).get("sessions", 0),
            }
            for hour in range(24)
        ]
        max_hourly_sessions = max(
            (row["sessions"] for row in hourly_rows),
            default=0,
        )

    top_pages = list(
        PageDailyStat.objects.filter(visit_date__range=(start_date, end_date))
        .values("page_name")
        .annotate(views=Sum("views"))
        .order_by("-views", "page_name")[:10]
    )
    max_top_page_views = max(
        (page["views"] for page in top_pages),
        default=0,
    )
    landing_pages = (
        visitor_days.values("landing_page")
        .annotate(visitors=Count("pk"))
        .order_by("-visitors", "landing_page")[:8]
    )
    sources = (
        visitor_days.values("source")
        .annotate(visitors=Count("pk"))
        .order_by("-visitors", "source")[:8]
    )
    devices = (
        visitor_days.values("device_type")
        .annotate(visitors=Count("pk"))
        .order_by("-visitors", "device_type")
    )
    languages = (
        visitor_days.values("language")
        .annotate(visitors=Count("pk"))
        .order_by("-visitors", "language")
    )

    return render(
        request,
        "dashboard/visitors/analytics.html",
        {
            "period": period,
            "selected_date": selected_date,
            "selected_month": selected_month,
            "range_start": start_date,
            "range_end": end_date,
            "totals": totals,
            "trend": trend,
            "max_daily_visitors": max_daily_visitors,
            "top_pages": top_pages,
            "max_top_page_views": max_top_page_views,
            "landing_pages": landing_pages,
            "sources": sources,
            "devices": devices,
            "languages": languages,
            "active_sessions": active_sessions,
            "session_count": session_count,
            "single_page_sessions": single_page_sessions,
            "bounce_rate": bounce_rate,
            "average_session_pages": average_session_pages,
            "converted_sessions": converted_sessions,
            "conversion_rate": conversion_rate,
            "flows": flows,
            "conversions": conversions,
            "hourly_rows": hourly_rows,
            "max_hourly_sessions": max_hourly_sessions,
        },
    )


# =====================================================
# Gallery
# =====================================================

@login_required
def gallery_list(request):
    all_galleries = Gallery.objects.all()
    galleries = all_galleries
    search = request.GET.get("search", "").strip()
    category = request.GET.get("category", "").strip()

    if search:
        galleries = galleries.filter(
            Q(title__icontains=search)
            | Q(category__icontains=search)
        )

    if category:
        galleries = galleries.filter(category=category)

    categories = list(
        all_galleries.exclude(category__isnull=True)
        .exclude(category="")
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

    return render(
        request,
        "dashboard/gallery/manage.html",
        {
            "galleries": galleries,
            "gallery_count": all_galleries.count(),
            "category_count": len(categories),
            "categories": categories,
            "filtered_count": galleries.count(),
        },
    )


@login_required
def gallery_add(request):
    form = GalleryForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        messages.success(request, "Gallery image uploaded successfully.")
        return redirect("gallery_list")

    return render(
        request,
        "dashboard/gallery/add.html",
        {"form": form},
    )


@login_required
def gallery_edit(request, pk):
    gallery = get_object_or_404(Gallery, pk=pk)

    form = GalleryForm(
        request.POST or None,
        request.FILES or None,
        instance=gallery,
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Gallery image updated successfully.")
        return redirect("gallery_list")

    return render(
        request,
        "dashboard/gallery/edit.html",
        {"form": form},
    )


@login_required
def gallery_delete(request, pk):
    gallery = get_object_or_404(Gallery, pk=pk)

    if request.method == "POST":
        gallery.delete()
        messages.success(request, "Gallery deleted successfully.")
        return redirect("gallery_list")

    return render(
        request,
        "dashboard/gallery/delete.html",
        {"gallery": gallery},
    )


# =====================================================
# Services
# =====================================================

@login_required
def service_list(request):
    services = Service.objects.all()
    service_counts = services.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(status=True)),
        inactive=Count("pk", filter=Q(status=False)),
        schemes=Count("pk", filter=Q(is_scheme=True)),
    )

    return render(
        request,
        "dashboard/services/list.html",
        {
            "services": services,
            "service_categories": Service.CATEGORY_CHOICES,
            "service_counts": service_counts,
        },
    )


@login_required
def service_add(request):
    form = ServiceForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        messages.success(request, "Service added successfully.")
        return redirect("service_list")

    return render(
        request,
        "dashboard/services/add.html",
        {"form": form},
    )


@login_required
def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk)

    form = ServiceForm(
        request.POST or None,
        request.FILES or None,
        instance=service,
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Service updated successfully.")
        return redirect("service_list")

    return render(
        request,
        "dashboard/services/edit.html",
        {
            "form": form,
            "service": service,
        },
    )


@login_required
def service_delete(request, pk):
    service = get_object_or_404(Service, pk=pk)

    if request.method == "POST":
        service.delete()
        messages.success(request, "Service deleted successfully.")
        return redirect("service_list")

    return render(
        request,
        "dashboard/services/delete.html",
        {"service": service},
    )


# =====================================================
# Public Issues
# =====================================================

@login_required
def issue_list(request):
    all_issues = PublicIssue.objects.all()
    issues = all_issues

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "").strip()
    date_value = request.GET.get("date", "").strip()
    issue_date = parse_date(date_value)

    if search:
        issues = issues.filter(
            Q(subject__icontains=search)
            | Q(name__icontains=search)
            | Q(village__icontains=search)
            | Q(mobile__icontains=search)
        )

    if status:
        issues = issues.filter(status=status)

    if issue_date:
        issues = issues.filter(created_at__date=issue_date)

    return render(
        request,
        "dashboard/public_issues/issue_queue.html",
        {
            "issues": issues,
            "issue_count": all_issues.count(),
            "pending_count": all_issues.filter(status="Pending").count(),
            "progress_count": all_issues.filter(status="In Progress").count(),
            "completed_count": all_issues.filter(status="Completed").count(),
            "rejected_count": all_issues.filter(status="Rejected").count(),
            "filtered_count": issues.count(),
        },
    )


@login_required
def issue_add(request):
    form = PublicIssueForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        messages.success(request, "Issue added successfully.")
        return redirect("issue_list")

    return render(
        request,
        "dashboard/public_issues/issue_add.html",
        {"form": form},
    )


@login_required
def issue_detail(request, pk):
    issue = get_object_or_404(PublicIssue, pk=pk)

    return render(
        request,
        "dashboard/public_issues/issue_detail.html",
        {"issue": issue},
    )


@login_required
def issue_edit(request, pk):
    issue = get_object_or_404(PublicIssue, pk=pk)

    form = PublicIssueForm(
        request.POST or None,
        request.FILES or None,
        instance=issue,
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Issue updated successfully.")
        return redirect("issue_list")

    return render(
        request,
        "dashboard/public_issues/issue_edit.html",
        {
            "form": form,
            "issue": issue,
        },
    )


@login_required
def issue_delete(request, pk):
    issue = get_object_or_404(PublicIssue, pk=pk)

    if request.method == "POST":
        issue.delete()
        messages.success(request, "Issue deleted successfully.")
        return redirect("issue_list")

    return render(
        request,
        "dashboard/public_issues/issue_delete.html",
        {"issue": issue},
    )


# =====================================================
# Contact Messages
# =====================================================

@login_required
def contact_list(request):
    all_contacts = ContactMessage.objects.all()
    contacts = all_contacts

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "").strip()
    date_value = request.GET.get("date", "").strip()
    contact_date = parse_date(date_value)

    if search:
        contacts = contacts.filter(
            Q(name__icontains=search)
            | Q(email__icontains=search)
            | Q(mobile__icontains=search)
            | Q(subject__icontains=search)
            | Q(message__icontains=search)
        )

    if status:
        contacts = contacts.filter(status=status)

    if contact_date:
        contacts = contacts.filter(created_at__date=contact_date)

    return render(
        request,
        "dashboard/contact/contact_list.html",
        {
            "contacts": contacts,
            "unread_count": all_contacts.filter(status="Unread").count(),
            "filtered_count": contacts.count(),
        },
    )


@login_required
def contact_detail(request, pk):
    contact = get_object_or_404(ContactMessage, pk=pk)

    if contact.status == "Unread":
        contact.status = "Read"
        contact.save()

    return render(
        request,
        "dashboard/contact/contact_detail.html",
        {"contact": contact},
    )


@login_required
def contact_edit(request, pk):
    contact = get_object_or_404(ContactMessage, pk=pk)

    form = ContactMessageForm(
        request.POST or None,
        instance=contact,
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Message updated successfully.")
        return redirect("contact_list")

    return render(
        request,
        "dashboard/contact/contact_edit.html",
        {
            "form": form,
            "contact": contact,
        },
    )


@login_required
def contact_delete(request, pk):
    contact = get_object_or_404(ContactMessage, pk=pk)

    if request.method == "POST":
        contact.delete()
        messages.success(request, "Message deleted successfully.")
        return redirect("contact_list")

    return render(
        request,
        "dashboard/contact/contact_delete.html",
        {"contact": contact},
    )


# =====================================================
# Join Registrations
# =====================================================

@login_required
def join_list(request):
    members = TeamMember.objects.order_by("-created_at")
    search = request.GET.get("search", "").strip()
    review_status = request.GET.get("reviewed", "").strip()

    if search:
        members = members.filter(
            Q(name__icontains=search)
            | Q(email__icontains=search)
            | Q(mobile_no__icontains=search)
            | Q(address__icontains=search)
        )

    if review_status == "yes":
        members = members.filter(is_reviewed=True)
    elif review_status == "no":
        members = members.filter(is_reviewed=False)

    return render(
        request,
        "dashboard/join/list.html",
        {
            "members": members,
            "total_count": members.count(),
            "pending_count": members.filter(is_reviewed=False).count(),
        },
    )


@login_required
def join_detail(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    return render(
        request,
        "dashboard/join/detail.html",
        {"member": member},
    )


@login_required
@require_POST
def join_toggle_review(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    member.is_reviewed = not member.is_reviewed
    member.save(update_fields=["is_reviewed"])
    messages.success(
        request,
        "Registration review status updated.",
    )
    return redirect("join_detail", pk=member.pk)


@login_required
@require_POST
def join_delete(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    member.delete()
    messages.success(request, "Join registration deleted.")
    return redirect("join_list")
    
# =====================================================
# News
# =====================================================

@login_required
def news_list(request):

    all_news = News.objects.order_by("-created_at", "-pk")
    news = all_news

    search = request.GET.get("search", "").strip()
    category = request.GET.get("category", "").strip()
    featured = request.GET.get("featured", "").strip()
    selected_month = request.GET.get("month", "").strip()

    if search:
        news = news.filter(
            Q(title__icontains=search)
            | Q(title_mr__icontains=search)
            | Q(description__icontains=search)
            | Q(description_mr__icontains=search)
        )

    if category:
        news = news.filter(category=category)

    if featured == "yes":
        news = news.filter(is_featured=True)
    elif featured == "no":
        news = news.filter(is_featured=False)

    try:
        month_date = datetime.strptime(selected_month, "%Y-%m").date()
        if month_date.strftime("%Y-%m") != selected_month:
            selected_month = ""
        else:
            news = news.filter(
                created_at__year=month_date.year,
                created_at__month=month_date.month,
            )
    except ValueError:
        selected_month = ""

    page_obj = Paginator(news, 12).get_page(request.GET.get("page"))

    return render(
        request,
        "dashboard/news/list.html",
        {
            "news": page_obj.object_list,
            "page_obj": page_obj,
            "search": search,
            "selected_category": category,
            "selected_featured": featured,
            "selected_month": selected_month,
            "categories": News.CATEGORY_CHOICES,
            "result_count": news.count(),
            "total_count": all_news.count(),
            "featured_count": all_news.filter(is_featured=True).count(),
            "category_count": all_news.values("category").distinct().count(),
            "archive_months": [
                {
                    "value": month.strftime("%Y-%m"),
                    "label": month.strftime("%B %Y"),
                }
                for month in all_news.dates("created_at", "month", order="DESC")
            ],
        },
    )


@login_required
def news_add(request):

    form = NewsForm(
        request.POST or None,
        request.FILES or None
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "News added successfully."
        )

        return redirect("news_list")

    return render(
        request,
        "dashboard/news/add.html",
        {
            "form": form,
            "page_heading": "Add news",
            "page_description": "Create an update for the English and Marathi news pages.",
            "submit_label": "Publish news",
        },
    )


@login_required
def news_edit(request, pk):

    news = get_object_or_404(
        News,
        pk=pk
    )

    form = NewsForm(
        request.POST or None,
        request.FILES or None,
        instance=news
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "News updated successfully."
        )

        return redirect("news_list")

    return render(
        request,
        "dashboard/news/edit.html",
        {
            "form": form,
            "news": news,
            "page_heading": "Edit news",
            "page_description": "Update this story on the English and Marathi news pages.",
            "submit_label": "Save changes",
        },
    )


@login_required
def news_delete(request, pk):

    news = get_object_or_404(
        News,
        pk=pk
    )

    if request.method == "POST":

        news.delete()

        messages.success(
            request,
            "News deleted successfully."
        )

        return redirect("news_list")

    return render(
        request,
        "dashboard/news/delete.html",
        {
            "news": news,
        },
    )