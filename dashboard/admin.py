from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Gallery


@admin.register(Gallery)
class GalleryAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'created_at',
    )

    search_fields = (
        'title',
    )
    