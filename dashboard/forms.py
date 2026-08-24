from django import forms


from .models import (
    Gallery,
    Service,
    PublicIssue,
    ContactMessage,
    News,
)
class NewsForm(forms.ModelForm):

    class Meta:
        model = News

        fields = [
            "title",
            "image",
            "category",
            "description",
            "is_featured",
        ]

        widgets = {

            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter news title",
                }
            ),

            "image": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),

            "category": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 8,
                    "placeholder": "Write news description...",
                }
            ),

            "is_featured": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }

class GalleryForm(forms.ModelForm):

    class Meta:
        model = Gallery

        fields = "__all__"

        widgets = {

            "title": forms.TextInput(
                attrs={
                    "class": "form-control"
                }
            ),

            "category": forms.TextInput(
                attrs={
                    "class": "form-control"
                }
            ),

            "image": forms.FileInput(
                attrs={
                    "class": "form-control"
                }
            ),

        }
        
class ServiceForm(forms.ModelForm):

    class Meta:

        model = Service

        fields = "__all__"

        widgets = {

            "title": forms.TextInput(attrs={
                "class":"form-control"
            }),

            "description": forms.Textarea(attrs={
                "class":"form-control",
                "rows":4
            }),

            "icon": forms.Select(attrs={
                "class":"form-select"
            }),

            "button_text": forms.TextInput(attrs={
                "class":"form-control"
            }),

            "button_link": forms.URLInput(attrs={
                "class":"form-control"
            }),

            "status": forms.CheckboxInput(attrs={
                "class":"form-check-input"
            }),

        }
        
        from django import forms
from .models import PublicIssue


class PublicIssueForm(forms.ModelForm):

    class Meta:
        model = PublicIssue

        fields = "__all__"

        widgets = {

            "description": forms.Textarea(attrs={
                "rows":5,
                "class":"form-control"
            }),

            "remarks": forms.Textarea(attrs={
                "rows":4,
                "class":"form-control"
            }),

        }
        

from django import forms
from .models import ContactMessage
class ContactMessageForm(forms.ModelForm):

    class Meta:
        model = ContactMessage
        fields = "__all__"
        
