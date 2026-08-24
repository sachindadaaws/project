from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import (
    Gallery,
    Service,
    PublicIssue,
    ContactMessage,
    News,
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
    return render(request, "dashboard/dashboard.html")


# =====================================================
# Gallery
# =====================================================

@login_required
def gallery_list(request):
    galleries = Gallery.objects.all()
    return render(
        request,
        "dashboard/gallery/list.html",
        {"galleries": galleries},
    )


@login_required
def gallery_add(request):
    form = GalleryForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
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

    return render(
        request,
        "dashboard/services/list.html",
        {"services": services},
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
    issues = PublicIssue.objects.all()

    search = request.GET.get("search")
    status = request.GET.get("status")

    if search:
        issues = issues.filter(subject__icontains=search)

    if status:
        issues = issues.filter(status=status)

    return render(
        request,
        "dashboard/public_issues/issue_list.html",
        {"issues": issues},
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
    contacts = ContactMessage.objects.all()

    search = request.GET.get("search")
    status = request.GET.get("status")

    if search:
        contacts = contacts.filter(
            Q(name__icontains=search)
            | Q(email__icontains=search)
            | Q(subject__icontains=search)
        )

    if status:
        contacts = contacts.filter(status=status)

    return render(
        request,
        "dashboard/contact/contact_list.html",
        {"contacts": contacts},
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
# News
# =====================================================

@login_required
def news_list(request):

    news = News.objects.all()

    search = request.GET.get("search")
    category = request.GET.get("category")

    if search:
        news = news.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
        )

    if category:
        news = news.filter(category=category)

    return render(
        request,
        "dashboard/news/news_list.html",
        {
            "news": news,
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
        "dashboard/news/news_add.html",
        {
            "form": form,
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
        "dashboard/news/news_edit.html",
        {
            "form": form,
            "news": news,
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
        "dashboard/news/news_delete.html",
        {
            "news": news,
        },
    )