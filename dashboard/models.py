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

    description = models.TextField()

    icon = models.CharField(
        max_length=100,
        choices=ICON_CHOICES
    )

    button_text = models.CharField(max_length=100)

    button_link = models.URLField()

    status = models.BooleanField(default=True)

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

    taluka = models.CharField(max_length=150)

    district = models.CharField(max_length=150)

    subject = models.CharField(max_length=250)

    description = models.TextField()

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

    image = models.ImageField(
        upload_to="news/"
    )

    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default="infrastructure"
    )

    description = models.TextField()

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