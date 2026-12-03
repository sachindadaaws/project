from django import forms
from dashboard.models import ContactMessage
from .models import TeamMember, Volunteer

class ContactForm(forms.Form):
    name = forms.CharField(max_length=100)
    email = forms.EmailField(max_length=254)
    phone = forms.CharField(max_length=15)
    subject = forms.CharField(max_length=200)
    grievance_type = forms.ChoiceField(choices=ContactMessage.GRIEVANCE_CHOICES)
    message = forms.CharField(max_length=1500, widget=forms.Textarea)

    def save(self):
        return ContactMessage.objects.create(
            name=self.cleaned_data["name"],
            email=self.cleaned_data["email"],
            mobile=self.cleaned_data["phone"],
            subject=self.cleaned_data["subject"],
            grievance_type=self.cleaned_data["grievance_type"],
            message=self.cleaned_data["message"],
        )

    
    
class VolunteerForm(forms.ModelForm):

    INTEREST_CHOICES = [
        ("Education initiatives", "Education initiatives"),
        ("Infrastructure development", "Infrastructure development"),
        ("Women empowerment", "Women empowerment"),
        ("Agricultural support", "Agricultural support"),
        ("Healthcare programs", "Healthcare programs"),
        ("Environmental conservation", "Environmental conservation"),
        ("Youth development", "Youth development"),
        ("Social welfare", "Social welfare"),
    ]

    interests = forms.MultipleChoiceField(
        choices=INTEREST_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True
    )

    class Meta:
        model = Volunteer
        fields = ['name', 'email', 'phone', 'interests', 'message']

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your full name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your email address'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your phone number'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Why do you want to volunteer?',
                'rows': 3
            }),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.interests = ", ".join(self.cleaned_data['interests'])
        if commit:
            instance.save()
        return instance


class TeamMemberJoinForm(forms.ModelForm):
    interests = forms.MultipleChoiceField(
        choices=Volunteer.INTEREST_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "join-interest-checkbox"}),
    )

    class Meta:
        model = TeamMember
        fields = ["name", "email", "mobile_no", "address", "message"]
        labels = {
            "name": "Full name",
            "email": "Email address",
            "mobile_no": "Phone number",
            "address": "Village / area",
            "message": "Anything else you would like us to know?",
        }
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "autocomplete": "name",
                "placeholder": "Your full name",
                "maxlength": "200",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "autocomplete": "email",
                "placeholder": "name@example.com",
                "maxlength": "254",
            }),
            "mobile_no": forms.TelInput(attrs={
                "class": "form-control",
                "autocomplete": "tel",
                "inputmode": "tel",
                "placeholder": "A number we can use to reach you",
                "maxlength": "15",
            }),
            "address": forms.TextInput(attrs={
                "class": "form-control",
                "autocomplete": "address-level2",
                "placeholder": "Village, town or area",
                "maxlength": "255",
            }),
            "message": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Tell us what you would like to contribute or when you may be available.",
                "rows": 4,
                "maxlength": "1000",
            }),
        }

    def save(self, commit=True):
        member = super().save(commit=False)
        interest_summary = ", ".join(self.cleaned_data.get("interests", []))
        message = (self.cleaned_data.get("message") or "").strip()
        message_parts = []
        if interest_summary:
            message_parts.append(f"Areas of interest: {interest_summary}")
        if message:
            message_parts.append(message)
        member.message = "\n\n".join(message_parts) or None
        if commit:
            member.save()
        return member