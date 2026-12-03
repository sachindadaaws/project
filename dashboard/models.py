from django.db import models


# ==========================================
# Gallery
# ==========================================

class Gallery(models.Model):

    title = models.CharField(max_length=200)

    image = models.ImageField(upload_to="gallery/")

    category = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


# ==========================================
# Services
# ==========================================

class Service(models.Model):

    CATEGORY_CHOICES = (
        ("health", "Healthcare"),
        ("education", "Education"),
        ("employment", "Employment"),
        ("housing", "Housing"),
        ("agriculture", "Agriculture"),
        ("women", "Women & child"),
        ("senior", "Senior citizens"),
        ("other", "Certificates / other"),
    )

    ICON_CHOICES = [
        ("fa-file-alt", "Certificate"),
        ("fa-comments", "Grievance"),
        ("fa-hand-holding-heart", "Welfare"),
        ("fa-briefcase", "Employment"),
        ("fa-graduation-cap", "Education"),
        ("fa-hospital", "Health"),
        ("fa-seedling", "Farmer"),
        ("fa-female", "Women"),
    ]

    title = models.CharField(max_length=200)

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="other",
    )

    benefits = models.TextField(blank=True)

    eligibility = models.TextField(blank=True)

    description = models.TextField()

    icon = models.CharField(
        max_length=100,
        choices=ICON_CHOICES
    )

    button_text = models.CharField(max_length=100)

    button_link = models.URLField()

    status = models.BooleanField(default=True)

    is_scheme = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


# ==========================================
# Public Issues
# ==========================================

class PublicIssue(models.Model):

    STATUS_CHOICES = (
        ("Pending", "Pending"),
        ("In Progress", "In Progress"),
        ("Completed", "Completed"),
        ("Rejected", "Rejected"),
    )

    PRIORITY_CHOICES = (
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
        ("Urgent", "Urgent"),
    )

    name = models.CharField(max_length=150)

    mobile = models.CharField(max_length=15)

    email = models.EmailField(blank=True)

    village = models.CharField(max_length=150)

    address = models.TextField(blank=True)

    taluka = models.CharField(max_length=150, blank=True)

    district = models.CharField(max_length=150, blank=True)

    subject = models.CharField(max_length=250)

    description = models.TextField(blank=True)

    severity = models.CharField(max_length=50, blank=True)

    duration = models.CharField(max_length=50, blank=True)

    impact = models.CharField(max_length=50, blank=True)

    development_priority = models.CharField(max_length=100, blank=True)

    scheme = models.CharField(max_length=50, blank=True)

    reported = models.CharField(max_length=20, blank=True)

    roads = models.CharField(max_length=50, blank=True)

    water = models.CharField(max_length=50, blank=True)

    jobs = models.CharField(max_length=50, blank=True)

    service = models.CharField(max_length=100, blank=True)

    satisfaction = models.CharField(max_length=50, blank=True)

    area_type = models.CharField(max_length=30, blank=True)

    photo = models.ImageField(
        upload_to="public_issues/",
        blank=True,
        null=True
    )

    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default="Medium"
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.subject


# ==========================================
# Contact Messages
# ==========================================

class ContactMessage(models.Model):

    STATUS_CHOICES = (
        ("Unread", "Unread"),
        ("Read", "Read"),
        ("Replied", "Replied"),
    )

    GRIEVANCE_CHOICES = (
        ("Infrastructure Issues", "Infrastructure Issues"),
        ("Healthcare Services", "Healthcare Services"),
        ("Education and Schools", "Education and Schools"),
        ("Water Supply", "Water Supply"),
        ("Electricity", "Electricity"),
        ("Sanitation", "Sanitation"),
        ("Public Transport", "Public Transport"),
        ("Law and Order", "Law and Order"),
        ("Land and Property", "Land and Property"),
        ("Social Welfare Schemes", "Social Welfare Schemes"),
        ("Other", "Other"),
    )

    name = models.CharField(max_length=150)

    email = models.EmailField()

    mobile = models.CharField(max_length=15)

    subject = models.CharField(max_length=250)

    grievance_type = models.CharField(
        max_length=100,
        choices=GRIEVANCE_CHOICES,
        default="Other"
    )

    message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Unread"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
    
# =====================================================
# NEWS
# =====================================================

class News(models.Model):

    CATEGORY_CHOICES = [
        ("education", "Education"),
        ("healthcare", "Healthcare"),
        ("infrastructure", "Infrastructure"),
        ("agriculture", "Agriculture"),
        ("social", "Social Welfare"),
        ("sports", "Sports"),
        ("environment", "Environment"),
        ("economy", "Economy"),
    ]

    title = models.CharField(max_length=255)

    title_mr = models.CharField(max_length=255, blank=True)

    image = models.ImageField(
        upload_to="news/"
    )

    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default="infrastructure"
    )

    description = models.TextField()

    description_mr = models.TextField(blank=True)

    is_featured = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.title


class VisitorDailyStat(models.Model):
    visitor_key = models.CharField(max_length=64)
    visit_date = models.DateField(db_index=True)
    page_views = models.PositiveIntegerField(default=0)
    is_returning = models.BooleanField(default=False)
    landing_page = models.CharField(max_length=100)
    source = models.CharField(max_length=255, default="Direct")
    device_type = models.CharField(max_length=10, default="unknown")
    language = models.CharField(max_length=2, default="en")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["visitor_key", "visit_date"],
                name="unique_visitor_daily_stat",
            ),
        ]
        indexes = [
            models.Index(fields=["visit_date", "source"]),
            models.Index(fields=["visit_date", "device_type"]),
        ]


class PageDailyStat(models.Model):
    page_name = models.CharField(max_length=100)
    visit_date = models.DateField(db_index=True)
    views = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["page_name", "visit_date"],
                name="unique_page_daily_stat",
            ),
        ]


class SessionPageVisit(models.Model):
    session_key = models.CharField(max_length=64, db_index=True)
    visit_date = models.DateField(db_index=True)
    visited_at = models.DateTimeField(db_index=True)
    page_name = models.CharField(max_length=100)
    previous_page = models.CharField(max_length=100, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["visit_date", "previous_page", "page_name"]),
            models.Index(fields=["session_key", "visited_at"]),
        ]


class SessionConversion(models.Model):
    ACTION_CHOICES = [
        ("issue_report", "Public issue submitted"),
        ("contact_message", "Contact message sent"),
        ("volunteer_join", "Volunteer registration"),
        ("whatsapp", "WhatsApp click"),
        ("service_click", "Service link click"),
    ]

    session_key = models.CharField(max_length=64, db_index=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    visit_date = models.DateField(db_index=True)
    occurred_at = models.DateTimeField(db_index=True)
    page_name = models.CharField(max_length=100)