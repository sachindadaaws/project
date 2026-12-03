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
            "title_mr",
            "image",
            "category",
            "description",
            "description_mr",
            "is_featured",
        ]

        labels = {
            "title_mr": "Title (Marathi)",
            "description_mr": "Description (Marathi)",
        }

        widgets = {

            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter news title",
                }
            ),

            "title_mr": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "मराठी शीर्षक",
                }
            ),

            "image": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                    "accept": "image/*",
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

            "description_mr": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 8,
                    "placeholder": "मराठी बातमीचा तपशील लिहा...",
                }
            ),

            "is_featured": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["image"].required = False

class GalleryForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["image"].required = False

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

        fields = [
            "title",
            "category",
            "benefits",
            "eligibility",
            "description",
            "icon",
            "button_text",
            "button_link",
            "status",
            "is_scheme",
        ]

        widgets = {

            "title": forms.TextInput(attrs={
                "class":"form-control"
            }),

            "category": forms.Select(attrs={
                "class": "form-select"
            }),

            "benefits": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),

            "eligibility": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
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

            "is_scheme": forms.CheckboxInput(attrs={
                "class": "form-check-input"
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
        
