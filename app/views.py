import logging
import smtplib
from datetime import datetime

from django.conf import settings
from django.db import DatabaseError
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.core.paginator import Paginator
from django.db.models import Q
from django.urls import reverse
from django.views.decorators.http import require_POST

from dashboard.models import Gallery, News as SiteNews
from dashboard.analytics import record_conversion
from .service_catalog import services as database_services

logger = logging.getLogger(__name__)


def _send_submission_email(subject, message, recipients, purpose):
    try:
        sent_count = send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            recipients,
            fail_silently=False,
        )
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not send %s email notification", purpose)
        return

    if sent_count == 0:
        logger.error("No %s email notification was sent", purpose)


# Create your views here.
from django.shortcuts import render


@require_POST
def analytics_event(request):
    action = request.POST.get("action", "")
    if action not in {"whatsapp", "service_click"}:
        return HttpResponse(status=400)
    record_conversion(request, action)
    return HttpResponse(status=204)

def home(request):
    return render(
        request,
        "app/home.html",
        {
            "latest_news": SiteNews.objects.order_by("-created_at")[:3],
            "home_gallery": Gallery.objects.order_by("-created_at")[:3],
        },
    )
# ================= MARATHI WEBSITE =================

def home_mr(request):
    return render(request, "app/home_mr.html")


def about_mr(request):
    return render(request, "app/about_mr.html")


def news_mr(request):
    return _news_page(request, is_marathi=True)


def gallery_mr(request):
    return render(
        request,
        "app/gallery_mr_dynamic.html",
        _gallery_context(),
    )


def public_gallery_image(request, filename):
    gallery = get_object_or_404(Gallery, image=f"gallery/{filename}")
    try:
        image_file = gallery.image.open("rb")
    except FileNotFoundError as error:
        raise Http404("Gallery image not found") from error
    return FileResponse(
        image_file,
        as_attachment=request.GET.get("download") == "1",
    )


def public_news_image(request, filename):
    news = get_object_or_404(SiteNews, image=f"news/{filename}")
    try:
        image_file = news.image.open("rb")
    except FileNotFoundError as error:
        raise Http404("News image not found") from error
    return FileResponse(image_file)


def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    content = "\n".join(
        (
            "User-agent: *",
            "Allow: /",
            "Disallow: /admin/",
            "Disallow: /dashboard/",
            "Disallow: /admin-login/",
            "Disallow: /admin-logout/",
            "Disallow: /login/",
            "Disallow: /logout/",
            "Disallow: /register/",
            "Disallow: /verify-otp/",
            "Sitemap: {}".format(sitemap_url),
            "",
        )
    )
    return HttpResponse(content, content_type="text/plain")


NEWS_CATEGORY_LABELS_MR = {
    "education": "शिक्षण",
    "healthcare": "आरोग्य",
    "infrastructure": "पायाभूत सुविधा",
    "agriculture": "कृषी",
    "social": "सामाजिक कल्याण",
    "sports": "क्रीडा",
    "environment": "पर्यावरण",
    "economy": "अर्थव्यवस्था",
}


def _news_page(request, is_marathi=False):
    news = SiteNews.objects.order_by("-created_at", "-pk")
    search = request.GET.get("search", "").strip()
    category = request.GET.get("category", "").strip()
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

    result_count = news.count()
    featured_news = news.filter(is_featured=True).first()
    articles = news.exclude(pk=featured_news.pk) if featured_news else news
    page_obj = Paginator(articles, 6).get_page(request.GET.get("page"))

    category_labels = NEWS_CATEGORY_LABELS_MR if is_marathi else dict(
        SiteNews.CATEGORY_CHOICES
    )
    for article in page_obj.object_list:
        article.display_title = (
            article.title_mr or article.title
            if is_marathi
            else article.title
        )
        article.display_description = (
            article.description_mr or article.description
            if is_marathi
            else article.description
        )
        article.display_category = category_labels.get(
            article.category,
            article.get_category_display(),
        )

    if featured_news:
        featured_news.display_title = (
            featured_news.title_mr or featured_news.title
            if is_marathi
            else featured_news.title
        )
        featured_news.display_description = (
            featured_news.description_mr or featured_news.description
            if is_marathi
            else featured_news.description
        )
        featured_news.display_category = category_labels.get(
            featured_news.category,
            featured_news.get_category_display(),
        )

    return render(
        request,
        "app/news_mr.html" if is_marathi else "app/news.html",
        {
            "is_marathi": is_marathi,
            "news_items": page_obj.object_list,
            "featured_news": featured_news,
            "page_obj": page_obj,
            "search_query": search,
            "selected_category": category,
            "selected_month": selected_month,
            "result_count": result_count,
            "total_news_count": SiteNews.objects.count(),
            "archive_months": [
                {
                    "value": month.strftime("%Y-%m"),
                    "label": month.strftime("%B %Y"),
                }
                for month in SiteNews.objects.dates("created_at", "month", order="DESC")
            ],
            "categories": [
                (value, category_labels.get(value, label))
                for value, label in SiteNews.CATEGORY_CHOICES
            ],
        },
    )


def public_issues_mr(request):
    return _handle_public_issues_survey(
        request,
        "app/public_issues_mr.html",
        {
            "required": "कृपया आपले नाव, परिसर, दूरध्वनी क्रमांक आणि मुख्य समस्या भरा.",
            "database": "माहिती जतन करताना अडचण आली. कृपया पुन्हा प्रयत्न करा.",
        },
    )


def services_mr(request):
    return database_services(request, is_marathi=True)


def contact_mr(request):
    return _handle_marathi_contact(request)


def join_mr(request):
    return _handle_join_registration(
        request,
        "app/join_mr.html",
        "join_mr",
        is_marathi=True,
    )


def faq_mr(request):
    return render(request, "app/faq_mr.html")


def schemes_mr(request):
    return render(request, "app/schemes_mr.html")


def press_mr(request):
    return render(request, "app/press_mr.html")
def about(request):
    return render(request, 'app/about.html')

def news(request):
    return _news_page(request)

def stock(request):
    return gallery_view(request)
def press(request):
    return render(request, 'app/press.html')
def faq(request):
    return render(request, 'app/faq.html')
# def join(request):
#     return render(request, 'app/join.html')
from django.shortcuts import render, redirect
from django.contrib import messages
def stock(request):
    return gallery_view(request)

def schemes(request):
    return render(request, 'app/schemes.html')

def privacy_policy(request):
    return render(request, 'app/privacy_policy.html')

def disclaimer(request):
    return render(request, 'app/disclaimer.html')



from django.shortcuts import render,HttpResponse, HttpResponseRedirect, redirect
from .models import *
# from flight.utils import *
from django.contrib.auth import login,logout,authenticate
from django.urls import reverse
from django.http import JsonResponse
import math
from django.views.decorators.csrf import csrf_exempt
# from .constant import FEE
# from flight.utils import render_to_pdf, createticket, generate_otp, send_otp_email
# from .constant import FEE
from django.contrib.auth import get_user_model
User = get_user_model()
from django.contrib import messages
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        
        else:
            return render(request, 'flight/login.html',{
                'message': 'Invalid Username'  # so it remains in the form
            })
            
    else:
        if request.user.is_authenticated:
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, 'flight/login.html')

import random
from django.core.mail import send_mail
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import login,get_user_model
from django.urls import reverse
from django.contrib import messages

def register_view(request):
    if request.method == 'POST':
        fname = request.POST['firstname']
        lname = request.POST['lastname']
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']

        if password != confirm_password:
            return render(request, 'flight/register.html', {
                "messages": "Passwords do not match."
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'flight/register.html', {
                "messages": "Username already exists."
            })

        # Generate 6-digit OTP
        otp = str(random.randint(100000, 999999))

        # Send OTP email
        subject = "Your OTP for Registration"
        message = f"Hi {fname},\n\nYour OTP to complete registration is: {otp}\n\nDo not share it with anyone."
        from_email = 'your_email@gmail.com'  # Must match EMAIL_HOST_USER in settings
        recipient_list = [email]

        try:
            send_mail(subject, message, from_email, recipient_list)
        except Exception as e:
            return render(request, 'flight/register.html', {
                "messages": f"Failed to send OTP email. Error: {str(e)}"
            })

        # Store form data and OTP in session
        request.session['registration_data'] = {
            'fname': fname,
            'lname': lname,
            'username': username,
            'email': email,
            'password': password
        }
        request.session['otp'] = otp

        return redirect('verify_otp')
    
    return render(request, 'flight/register.html')


from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, get_user_model

User = get_user_model()

def verify_otp(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        session_otp = request.session.get('otp')
        reg_data = request.session.get('registration_data')

        # Check if session data exists
        if not reg_data or not session_otp:
            messages.error(request, "Session expired or invalid. Please register again.")
            return redirect('register')

        # Check if OTP is correct
        if entered_otp == session_otp:
            # Double-check username/email uniqueness
            if User.objects.filter(username=reg_data['username']).exists():
                messages.error(request, "Username already exists. Please try a different one.")
                return redirect('register')

            if User.objects.filter(email=reg_data['email']).exists():
                messages.error(request, "Email already registered. Try logging in.")
                return redirect('login')

            # Create the user
            user = User.objects.create_user(
                username=reg_data['username'],
                email=reg_data['email'],
                password=reg_data['password']
            )
            user.first_name = reg_data['fname']
            user.last_name = reg_data['lname']
            user.save()

            # Log the user in
            login(request, user)

            # Clean up session
            request.session.pop('registration_data', None)
            request.session.pop('otp', None)

            messages.success(request, "Registration successful! Welcome.")
            return redirect('index')

        else:
            messages.error(request, "Invalid OTP. Please try again.")
            return render(request, 'flight/verify_otp.html')

    # If GET request, render form if data exists
    if request.session.get('registration_data'):
        return render(request, 'flight/verify_otp.html')
    else:
        messages.error(request, "Session expired. Please register again.")
        return redirect('register')


    
def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


























from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages

# def contact(request):
#     if request.method == "POST":
#         name = request.POST.get("name")
#         email = request.POST.get("email")
#         message = request.POST.get("message")

#         subject = f"New Contact Form Submission from {name}"
#         full_message = f"Sender: {name}\nEmail: {email}\n\nMessage:\n{message}"

#         send_mail(
#             subject,
#             full_message,
#             "amp2052@gmail.com",        # sender
#             ["amp2052@gmail.com"],      # recipient(s) -> must be a list
#         )

#         messages.success(request, "Your message has been sent successfully!")
#         return redirect('contact')

#     return render(request, "app/contact.html")
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from .forms import ContactForm

def contact(request):
    form = ContactForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        contact_message = form.save()
        record_conversion(request, "contact_message")
        full_message = (
            f"Name: {contact_message.name}\n"
            f"Email: {contact_message.email}\n"
            f"Phone: {contact_message.mobile}\n"
            f"Subject: {contact_message.subject}\n"
            f"Grievance: {contact_message.grievance_type}\n\n"
            f"Message:\n{contact_message.message}"
        )
        _send_submission_email(
            f"New Contact: {contact_message.subject}",
            full_message,
            ["amp2052@gmail.com"],
            "contact message",
        )
        messages.success(request, "✅ Your message has been sent successfully!")
        return redirect("contact")

    return render(request, "app/contact.html", {"form": form})


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test

def _handle_marathi_contact(request):
    form = ContactForm(
        request.POST if request.method == "POST" else None,
        initial={"subject": "", "grievance_type": "", "message": ""},
    )
    if request.method == "POST":
        if form.is_valid():
            contact_message = form.save()
            record_conversion(request, "contact_message")
            full_message = (
                f"नाव: {contact_message.name}\n"
                f"ईमेल: {contact_message.email}\n"
                f"दूरध्वनी: {contact_message.mobile}\n"
                f"विषय: {contact_message.subject}\n"
                f"विभाग: {contact_message.grievance_type}\n\n"
                f"संदेश:\n{contact_message.message}"
            )
            _send_submission_email(
                f"नवीन संपर्क संदेश: {contact_message.subject}",
                full_message,
                ["amp2052@gmail.com"],
                "Marathi contact message",
            )
            messages.success(request, "आपला संदेश यशस्वीपणे पाठवला आहे. धन्यवाद!")
            return redirect("contact_mr")

    return render(
        request,
        "app/contact_mr.html",
        {
            "form": form,
            "form_error": (
                "कृपया आवश्यक माहिती तपासून पुन्हा प्रयत्न करा."
                if request.method == "POST"
                else ""
            ),
        },
    )


def admin_login(request):
    next_url = request.GET.get('next') or 'dashboard_home'
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            messages.success(request, "✅ Logged in successfully!")
            return redirect(next_url)
        else:
            messages.error(request, "❌ Invalid credentials or not authorized.")
    return render(request, "app/admin_login.html")

# Admin Logout
def admin_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("admin_login")

# Admin-only Contact Submissions Page
@login_required
@user_passes_test(lambda u: u.is_staff)
def contact_submissions(request):
    return redirect("contact_list")

# Delete Contact Message
@login_required
@user_passes_test(lambda u: u.is_staff)
def delete_contact_message(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    msg.delete()
    messages.success(request, "✅ Contact message deleted successfully!")
    return redirect("contact_submissions")
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import ContactMessage

@login_required
@user_passes_test(lambda u: u.is_staff)
def mark_as_read(request, pk):
    msg = get_object_or_404(ContactM, HttpResponseRedirectessage, pk=pk)
    msg.is_read = True
    msg.save()
    messages.success(request, f"✅ Message from {msg.name} marked as read!")
    return redirect("contact_submissions")
from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import redirect

def admin_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("admin_login")
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from .models import ContactMessage

@login_required
@user_passes_test(lambda u: u.is_staff)
def download_contact_pdf(request):
    # Create the HttpResponse object
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="contact_submissions.pdf"'

    # Create PDF
    doc = SimpleDocTemplate(response, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=3*cm, bottomMargin=2*cm)
    elements = []

    styles = getSampleStyleSheet()
    styleH = styles['Heading1']
    styleN = styles['Normal']

    # Header
    elements.append(Paragraph("📩 Contact Submissions", styleH))
    elements.append(Spacer(1, 12))

    # Fetch all messages
    messages_list = ContactMessage.objects.all().order_by('-created_at')

    # Prepare data for table
    data = [['#', 'Name', 'Email', 'Mobile', 'Address', 'Message', 'Date']]
    for idx, msg in enumerate(messages_list, start=1):
        data.append([
            idx,
            msg.name,
            msg.email,
            msg.mobile_no,
            msg.address,
            msg.message,
            msg.created_at.strftime("%d-%b-%Y %H:%M")
        ])

    # Create Table
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.black),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
    ]))
    elements.append(table)

    # Footer: Page numbers
    def add_page_number(canvas, doc):
        page_num = canvas.getPageNumber()
        text = f"Page {page_num}"
        canvas.setFont('Helvetica', 9)
        canvas.drawRightString(A4[0] - 2*cm, 1*cm, text)

    doc.build(elements, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return response
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from .forms import TeamMemberJoinForm
from .models import TeamMember  # your model

def join(request):
    return _handle_join_registration(request, "app/join.html", "join")


def _handle_join_registration(request, template_name, redirect_name, is_marathi=False):
    if request.method == "POST":
        form = TeamMemberJoinForm(request.POST)
    else:
        form = TeamMemberJoinForm()

    interest_labels = {
        "Education initiatives": "शिक्षण उपक्रम",
        "Infrastructure development": "पायाभूत सुविधा विकास",
        "Women empowerment": "महिला सक्षमीकरण",
        "Agricultural support": "शेतीविषयक सहाय्य",
        "Healthcare programs": "आरोग्यविषयक उपक्रम",
        "Environmental conservation": "पर्यावरण संवर्धन",
        "Youth development": "युवक विकास",
        "Social welfare": "सामाजिक कल्याण",
    }

    if is_marathi:
        for field_name in ("name", "email", "mobile_no", "address"):
            form.fields[field_name].error_messages["required"] = "कृपया ही माहिती भरा."
            form.fields[field_name].error_messages["max_length"] = "दिलेली माहिती खूप मोठी आहे."
        form.fields["email"].error_messages["invalid"] = "कृपया वैध ई-मेल पत्ता द्या."
        form.fields["interests"].error_messages["invalid_choice"] = "कृपया यादीतील पर्याय निवडा."
        placeholders = {
            "name": "आपले पूर्ण नाव",
            "email": "name@example.com",
            "mobile_no": "पाठपुरावा करण्यासाठी संपर्क क्रमांक",
            "address": "गाव, शहर किंवा परिसर",
            "message": "आपण कशा प्रकारे योगदान देऊ शकता किंवा कधी उपलब्ध असाल ते सांगा.",
        }
        for field_name, placeholder in placeholders.items():
            form.fields[field_name].widget.attrs["placeholder"] = placeholder

    if request.method == "POST":
        if form.is_valid():
            team_member = form.save()
            record_conversion(request, "volunteer_join")
            if is_marathi:
                interests = ", ".join(
                    interest_labels[value]
                    for value in form.cleaned_data["interests"]
                ) or "निवडलेले नाही"
                note = form.cleaned_data.get("message") or "दिलेला नाही"
                subject = "स्वयंसेवक सहभागाबाबत - सचिन कल्याणशेट्टी कार्यालय"
                full_message = (
                    f"नमस्कार {team_member.name},\n\n"
                    "आपली स्वयंसेवक म्हणून सहभागी होण्याची इच्छा कार्यालयाला प्राप्त झाली आहे. "
                    "पुढील माहितीसाठी कार्यालय आपल्याशी संपर्क साधू शकते.\n\n"
                    f"गाव / परिसर: {team_member.address}\n"
                    f"दूरध्वनी: {team_member.mobile_no}\n"
                    f"ई-मेल: {team_member.email}\n"
                    f"स्वारस्याचे क्षेत्र: {interests}\n"
                    f"संदेश: {note}"
                )
                success_message = "आपली सहभागाची नोंदणी झाली आहे. धन्यवाद!"
            else:
                subject = "Volunteer interest - Sachin Kalyanshetti Office"
                full_message = (
                    f"Hello {team_member.name},\n\n"
                    "Thank you for sharing your interest in supporting local community initiatives. "
                    "The office has received your details and may use your contact information to follow up.\n\n"
                    f"Village / area: {team_member.address}\n"
                    f"Phone: {team_member.mobile_no}\n"
                    f"Email: {team_member.email}\n"
                    f"Interests / note: {team_member.message or 'Not provided'}"
                )
                success_message = "Thank you for sharing your interest. The office can follow up using your contact details."

            _send_submission_email(
                subject,
                full_message,
                [team_member.email, "amp2052@gmail.com"],
                "volunteer registration",
            )
            messages.success(request, success_message)
            return redirect(redirect_name)

        error_message = (
            "कृपया अधोरेखित माहिती तपासून पुन्हा प्रयत्न करा."
            if is_marathi
            else "Please review the highlighted fields and try again."
        )
        messages.error(request, error_message)

    context = {"form": form}
    if is_marathi:
        context.update(
            {
                "interest_options": [
                    {"value": value, "label": interest_labels[value]}
                    for value, _ in form.fields["interests"].choices
                ],
                "selected_interests": form["interests"].value() or [],
            }
        )
    return render(request, template_name, context)

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import TeamMember

# View all Team Members
@login_required
@user_passes_test(lambda u: u.is_staff)
def team_members_list(request):
    return redirect("join_list")

# Delete Team Member
@login_required
@user_passes_test(lambda u: u.is_staff)
def delete_team_member(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    member.delete()
    messages.success(request, "✅ Team member deleted successfully!")
    return redirect("contact_submissions")

@login_required
@user_passes_test(lambda u: u.is_staff)
def mark_team_member_reviewed(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    member.is_reviewed = True
    member.save()
    messages.success(request, f"✅ Team member {member.name} marked as reviewed!")
    return redirect("contact_submissions")

@login_required
@user_passes_test(lambda u: u.is_staff)
def mark_team_member_unreviewed(request, pk):
    member = get_object_or_404(TeamMember, pk=pk)
    member.is_reviewed = False
    member.save()
    messages.success(request, f"⚠️ Team member {member.name} marked as unreviewed!")
    return redirect("contact_submissions")

from django.http import HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from .models import TeamMember

@login_required
@user_passes_test(lambda u: u.is_staff)
def download_team_members_pdf(request):
    # Create the HttpResponse object
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="team_members.pdf"'

    # Create PDF document
    doc = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=3*cm,
        bottomMargin=2*cm
    )

    elements = []
    styles = getSampleStyleSheet()
    styleH = styles['Heading1']
    styleN = styles['Normal']

    # Header
    elements.append(Paragraph("👥 Team Members List", styleH))
    elements.append(Spacer(1, 12))

    # Fetch all team members
    members = TeamMember.objects.all().order_by('-created_at')

    # Prepare table data
    data = [['#', 'Name', 'Email', 'Mobile', 'Address', 'Message', 'Date Joined', 'Status']]
    for idx, member in enumerate(members, start=1):
        status = "Reviewed" if member.is_reviewed else "Pending"
        data.append([
            idx,
            member.name,
            member.email,
            member.mobile_no,
            member.address,
            member.message,
            member.created_at.strftime("%d-%b-%Y %H:%M"),
            status
        ])

    # Create Table
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.black),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
    ]))

    elements.append(table)

    # Footer: Page numbers
    def add_page_number(canvas, doc):
        page_num = canvas.getPageNumber()
        text = f"Page {page_num}"
        canvas.setFont('Helvetica', 9)
        canvas.drawRightString(A4[0] - 2*cm, 1*cm, text)

    # Build PDF
    doc.build(elements, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return response

# # changes
# from django.shortcuts import render, get_object_or_404
# from .models import News


# def news_list(request):

#     news = News.objects.all().order_by("-date")

#     featured_news = News.objects.filter(featured=True).first()

#     context = {
#         "news": news,
#         "featured_news": featured_news
#     }

#     return render(request, "app/news.html", context)



# def news_detail(request, slug):

#     article = get_object_or_404(News, slug=slug)

#     return render(request, "app/news_detail.html", {"article": article})
# from .models import Gallery, News

# def gallery_view(request):
#     images = Gallery.objects.all().order_by('-created_at')
#     return render(request, 'app/gallery.html', {'images': images})

from django.shortcuts import render
from dashboard.models import Gallery

def gallery_view(request):
    return render(request, "app/gallery.html", _gallery_context())


def _gallery_context():
    galleries = Gallery.objects.all().order_by("-created_at")
    categories = list(
        Gallery.objects
        .exclude(category__isnull=True)
        .exclude(category="")
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

    if (
        Gallery.objects.filter(category__isnull=True).exists()
        or Gallery.objects.filter(category="").exists()
    ) and "General" not in categories:
        categories.insert(0, "General")

    return {
        "galleries": galleries,
        "categories": categories,
        "total_images": galleries.count(),
        "category_count": len(categories),
    }



from django.shortcuts import render, redirect
from dashboard.models import PublicIssue

def _handle_public_issues_survey(request, template_name, error_messages):
    if request.method == 'POST':
        missing_contact_details = any(
            not request.POST.get(field, '').strip()
            for field in ('name', 'village', 'phone')
        )
        missing_main_issue = not request.POST.get('main_issue', '').strip()
        if missing_contact_details or missing_main_issue:
            return render(request, template_name, {
                'error': error_messages["required"],
                'form_data': request.POST.dict(),
                'form_step': 0 if missing_contact_details else 1,
            })

        try:
            severity = request.POST.get('severity', '').strip()
            issue_priority = {
                "Low": "Low",
                "Medium": "Medium",
                "High": "High",
                "Very Critical": "Urgent",
            }.get(severity, "Medium")
            PublicIssue.objects.create(
                name=request.POST.get('name', '').strip(),
                mobile=request.POST.get('phone', '').strip(),
                email="",
                village=request.POST.get('village', '').strip(),
                address=request.POST.get('address', '').strip(),
                taluka="",
                district="",
                subject=request.POST.get('main_issue', '').strip(),
                description=request.POST.get('suggestion', '').strip(),
                severity=severity,
                duration=request.POST.get('duration', '').strip(),
                impact=request.POST.get('impact', '').strip(),
                priority=issue_priority,
                development_priority=request.POST.get('priority', '').strip(),
                scheme=request.POST.get('scheme', '').strip(),
                reported=request.POST.get('reported', '').strip(),
                roads=request.POST.get('roads', '').strip(),
                water=request.POST.get('water', '').strip(),
                jobs=request.POST.get('jobs', '').strip(),
                service=request.POST.get('service', '').strip(),
                satisfaction=request.POST.get('satisfaction', '').strip(),
                area_type=request.POST.get('area_type', '').strip(),
            )
            record_conversion(request, "issue_report")

            return render(request, template_name, {
                'success': True
            })

        except DatabaseError:
            logger.exception("Could not save public issue report")
            return render(request, template_name, {
                'error': error_messages["database"],
                'form_data': request.POST.dict(),
                'form_step': 2,
            })

    return render(request, template_name)


def public_issues(request):
    return _handle_public_issues_survey(
        request,
        "app/public_issues.html",
        {
            "required": "Please provide your name, area, phone number, and the main issue.",
            "database": "Something went wrong. Please try again.",
        },
    )


from django.shortcuts import render
from django.core.paginator import Paginator

def _legacy_services(request, is_marathi=False):

    schemes = [

    # ================= HEALTH =================
    {
        "name": "Ayushman Bharat (PM-JAY)",
        "category": "health",
        "benefits": "₹5 lakh free treatment per family",
        "eligibility": "SECC database eligible families",
        "link": "https://pmjay.gov.in"
    },
    {
        "name": "Mahatma Jyotiba Phule Jan Arogya Yojana",
        "category": "health",
        "benefits": "Cashless treatment in Maharashtra hospitals",
        "eligibility": "Residents of Maharashtra",
        "link": "https://www.jeevandayee.gov.in"
    },
    {
        "name": "Pradhan Mantri Suraksha Bima Yojana",
        "category": "health",
        "benefits": "₹2 lakh accident insurance",
        "eligibility": "Age 18–70 with bank account",
        "link": "https://jansuraksha.gov.in"
    },
    {
        "name": "Pradhan Mantri Jeevan Jyoti Bima Yojana",
        "category": "health",
        "benefits": "₹2 lakh life insurance",
        "eligibility": "Age 18–50",
        "link": "https://jansuraksha.gov.in"
    },

    # ================= EDUCATION =================
    {
        "name": "Post Matric Scholarship",
        "category": "education",
        "benefits": "Tuition + maintenance allowance",
        "eligibility": "SC/ST/OBC students",
        "link": "https://mahadbt.maharashtra.gov.in"
    },
    {
        "name": "Rajarshi Shahu Maharaj Scholarship",
        "category": "education",
        "benefits": "₹600/month support",
        "eligibility": "Economically weaker students",
        "link": "https://mahadbt.maharashtra.gov.in"
    },
    {
        "name": "EBC Scholarship",
        "category": "education",
        "benefits": "Fee reimbursement",
        "eligibility": "Income below ₹8 lakh",
        "link": "https://mahadbt.maharashtra.gov.in"
    },
    {
        "name": "Savitribai Phule Scholarship",
        "category": "education",
        "benefits": "Support for girl students",
        "eligibility": "Girls in govt schools",
        "link": "https://mahadbt.maharashtra.gov.in"
    },

    # ================= EMPLOYMENT =================
    {
        "name": "MGNREGA",
        "category": "employment",
        "benefits": "100 days guaranteed work",
        "eligibility": "Rural households",
        "link": "https://nrega.nic.in"
    },
    {
        "name": "PM Kaushal Vikas Yojana",
        "category": "employment",
        "benefits": "Free skill training",
        "eligibility": "Youth 18+",
        "link": "https://pmkvyofficial.org"
    },
    {
        "name": "Chief Minister Employment Generation Programme",
        "category": "employment",
        "benefits": "Loan subsidy",
        "eligibility": "Entrepreneurs",
        "link": "https://mahaonline.gov.in"
    },
    {
        "name": "Stand-Up India",
        "category": "employment",
        "benefits": "Loan for SC/ST/Women",
        "eligibility": "Entrepreneurs",
        "link": "https://standupmitra.in"
    },

    # ================= HOUSING =================
    {
        "name": "PM Awas Yojana (Urban)",
        "category": "housing",
        "benefits": "Home subsidy",
        "eligibility": "Urban poor",
        "link": "https://pmaymis.gov.in"
    },
    {
        "name": "PM Awas Yojana (Gramin)",
        "category": "housing",
        "benefits": "Rural housing support",
        "eligibility": "Rural families",
        "link": "https://pmayg.nic.in"
    },
    {
        "name": "Mhada Housing Scheme",
        "category": "housing",
        "benefits": "Affordable housing",
        "eligibility": "Maharashtra residents",
        "link": "https://mhada.gov.in"
    },

    # ================= AGRICULTURE =================
    {
        "name": "PM Kisan",
        "category": "agriculture",
        "benefits": "₹6000/year",
        "eligibility": "Farmers",
        "link": "https://pmkisan.gov.in"
    },
    {
        "name": "PM Fasal Bima Yojana",
        "category": "agriculture",
        "benefits": "Crop insurance",
        "eligibility": "Farmers",
        "link": "https://pmfby.gov.in"
    },
    {
        "name": "Kisan Credit Card",
        "category": "agriculture",
        "benefits": "Low-interest loans",
        "eligibility": "Farmers",
        "link": "https://pmkisan.gov.in"
    },

    # ================= WOMEN =================
    {
        "name": "Beti Bachao Beti Padhao",
        "category": "women",
        "benefits": "Girl child support",
        "eligibility": "All families",
        "link": "https://wcd.nic.in"
    },
    {
        "name": "Sukanya Samriddhi Yojana",
        "category": "women",
        "benefits": "Savings for girl child",
        "eligibility": "Girl <10 years",
        "link": "https://nsiindia.gov.in"
    },
    {
        "name": "Mahila Shakti Kendra",
        "category": "women",
        "benefits": "Empowerment support",
        "eligibility": "Women",
        "link": "https://wcd.nic.in"
    },

    # ================= SENIOR =================
    {
        "name": "Indira Gandhi Pension",
        "category": "senior",
        "benefits": "Monthly pension",
        "eligibility": "60+ age",
        "link": "https://nsap.nic.in"
    },
    {
        "name": "Senior Citizen Saving Scheme",
        "category": "senior",
        "benefits": "High interest savings",
        "eligibility": "60+",
        "link": "https://nsiindia.gov.in"
    },

    # ================= CERTIFICATES =================
    {
        "name": "Income Certificate",
        "category": "other",
        "benefits": "Required for schemes",
        "eligibility": "All citizens",
        "link": "https://aaplesarkar.mahaonline.gov.in"
    },
    {
        "name": "Domicile Certificate",
        "category": "other",
        "benefits": "Proof of residence",
        "eligibility": "Maharashtra residents",
        "link": "https://aaplesarkar.mahaonline.gov.in"
    },
    {
        "name": "Caste Certificate",
        "category": "other",
        "benefits": "Reservation benefits",
        "eligibility": "SC/ST/OBC",
        "link": "https://aaplesarkar.mahaonline.gov.in"
    },
    {
        "name": "Caste Validity Certificate",
        "category": "other",
        "benefits": "Verification for reservation",
        "eligibility": "SC/ST/OBC",
        "link": "https://aaplesarkar.mahaonline.gov.in"
    },

    ]

    category_options = [
        {"key": "all", "label": "सर्व सेवा" if is_marathi else "All services"},
        {"key": "health", "label": "आरोग्य" if is_marathi else "Healthcare"},
        {"key": "education", "label": "शिक्षण" if is_marathi else "Education"},
        {"key": "employment", "label": "रोजगार" if is_marathi else "Employment"},
        {"key": "housing", "label": "गृहनिर्माण" if is_marathi else "Housing"},
        {"key": "agriculture", "label": "शेती" if is_marathi else "Agriculture"},
        {"key": "women", "label": "महिला व बालकल्याण" if is_marathi else "Women & child"},
        {"key": "senior", "label": "ज्येष्ठ नागरिक" if is_marathi else "Senior citizens"},
        {"key": "other", "label": "प्रमाणपत्रे" if is_marathi else "Certificates"},
    ]
    category_labels = {
        option["key"]: option["label"]
        for option in category_options
        if option["key"] != "all"
    }
    search_terms = {
        "health": "doctor hospital treatment medical insurance",
        "education": "school college student scholarship fees",
        "employment": "job work skills training loan",
        "housing": "house home shelter",
        "agriculture": "farmer farming crop kisan",
        "women": "women girl child",
        "senior": "elderly older pension",
        "other": "certificate income caste domicile residence",
    }
    marathi_search_terms = {
        "health": "आरोग्य डॉक्टर रुग्णालय उपचार विमा",
        "education": "शिक्षण शाळा महाविद्यालय विद्यार्थी शिष्यवृत्ती",
        "employment": "रोजगार नोकरी काम कौशल्य प्रशिक्षण कर्ज",
        "housing": "घर निवास गृहनिर्माण",
        "agriculture": "शेतकरी शेती पीक किसान",
        "women": "महिला मुलगी बालक",
        "senior": "ज्येष्ठ वृद्ध पेन्शन",
        "other": "प्रमाणपत्र उत्पन्न जात अधिवास रहिवास",
    }
    marathi_scheme_text = {
        "Ayushman Bharat (PM-JAY)": (
            "आयुष्मान भारत (PM-JAY)",
            "प्रत्येक कुटुंबासाठी ₹५ लाखांपर्यंत विनामूल्य उपचार",
            "SECC यादीतील पात्र कुटुंबे",
        ),
        "Mahatma Jyotiba Phule Jan Arogya Yojana": (
            "महात्मा ज्योतिराव फुले जनआरोग्य योजना",
            "महाराष्ट्रातील रुग्णालयांमध्ये कॅशलेस उपचार",
            "महाराष्ट्रातील रहिवासी",
        ),
        "Pradhan Mantri Suraksha Bima Yojana": (
            "प्रधानमंत्री सुरक्षा विमा योजना",
            "₹२ लाखांपर्यंतचा अपघात विमा",
            "वय १८ ते ७० वर्षे आणि बँक खाते असलेले नागरिक",
        ),
        "Pradhan Mantri Jeevan Jyoti Bima Yojana": (
            "प्रधानमंत्री जीवन ज्योती विमा योजना",
            "₹२ लाखांपर्यंतचा जीवन विमा",
            "वय १८ ते ५० वर्षे",
        ),
        "Post Matric Scholarship": (
            "मॅट्रिकोत्तर शिष्यवृत्ती",
            "शिक्षण शुल्क आणि निर्वाह भत्ता",
            "अनुसूचित जाती, जमाती व इतर मागासवर्गीय विद्यार्थी",
        ),
        "Rajarshi Shahu Maharaj Scholarship": (
            "राजर्षी शाहू महाराज शिष्यवृत्ती",
            "दरमहा ₹६०० आर्थिक मदत",
            "आर्थिकदृष्ट्या दुर्बल विद्यार्थी",
        ),
        "EBC Scholarship": (
            "आर्थिकदृष्ट्या मागास प्रवर्ग शिष्यवृत्ती",
            "शिक्षण शुल्काची परतफेड",
            "वार्षिक उत्पन्न ₹८ लाखांपेक्षा कमी",
        ),
        "Savitribai Phule Scholarship": (
            "सावित्रीबाई फुले शिष्यवृत्ती",
            "मुलींच्या शिक्षणासाठी आर्थिक मदत",
            "शासकीय शाळांतील मुली",
        ),
        "MGNREGA": (
            "महात्मा गांधी राष्ट्रीय ग्रामीण रोजगार हमी योजना (मनरेगा)",
            "वर्षाला १०० दिवसांच्या रोजगाराची हमी",
            "ग्रामीण कुटुंबे",
        ),
        "PM Kaushal Vikas Yojana": (
            "प्रधानमंत्री कौशल्य विकास योजना",
            "मोफत कौशल्य प्रशिक्षण",
            "१८ वर्षांवरील युवक",
        ),
        "Chief Minister Employment Generation Programme": (
            "मुख्यमंत्री रोजगार निर्मिती कार्यक्रम",
            "कर्जावरील अनुदान",
            "उद्योजक",
        ),
        "Stand-Up India": (
            "स्टँड-अप इंडिया",
            "अनुसूचित जाती-जमाती आणि महिलांसाठी कर्ज",
            "उद्योजक",
        ),
        "PM Awas Yojana (Urban)": (
            "प्रधानमंत्री आवास योजना (शहरी)",
            "घरासाठी अनुदान",
            "शहरी भागातील आर्थिकदृष्ट्या दुर्बल नागरिक",
        ),
        "PM Awas Yojana (Gramin)": (
            "प्रधानमंत्री आवास योजना (ग्रामीण)",
            "ग्रामीण घरकुलासाठी मदत",
            "ग्रामीण कुटुंबे",
        ),
        "Mhada Housing Scheme": (
            "म्हाडा गृहनिर्माण योजना",
            "परवडणारी घरे",
            "महाराष्ट्रातील रहिवासी",
        ),
        "PM Kisan": (
            "पीएम किसान सन्मान निधी",
            "दरवर्षी ₹६,००० आर्थिक मदत",
            "शेतकरी",
        ),
        "PM Fasal Bima Yojana": (
            "प्रधानमंत्री पीक विमा योजना",
            "पिकांसाठी विमा संरक्षण",
            "शेतकरी",
        ),
        "Kisan Credit Card": (
            "किसान क्रेडिट कार्ड",
            "कमी व्याजदरात कर्ज",
            "शेतकरी",
        ),
        "Beti Bachao Beti Padhao": (
            "बेटी बचाओ बेटी पढाओ",
            "मुलींचे संरक्षण व शिक्षणासाठी सहाय्य",
            "सर्व कुटुंबे",
        ),
        "Sukanya Samriddhi Yojana": (
            "सुकन्या समृद्धी योजना",
            "मुलीच्या भविष्यासाठी बचत योजना",
            "१० वर्षांखालील मुली",
        ),
        "Mahila Shakti Kendra": (
            "महिला शक्ती केंद्र",
            "महिला सक्षमीकरणासाठी मदत",
            "महिला",
        ),
        "Indira Gandhi Pension": (
            "इंदिरा गांधी पेन्शन योजना",
            "दरमहा पेन्शन",
            "६० वर्षे व त्यावरील नागरिक",
        ),
        "Senior Citizen Saving Scheme": (
            "ज्येष्ठ नागरिक बचत योजना",
            "जास्त व्याजदरासह बचतीची सुविधा",
            "६० वर्षे व त्यावरील नागरिक",
        ),
        "Income Certificate": (
            "उत्पन्न प्रमाणपत्र",
            "विविध शासकीय योजनांसाठी आवश्यक",
            "सर्व नागरिक",
        ),
        "Domicile Certificate": (
            "अधिवास प्रमाणपत्र",
            "रहिवासाचा पुरावा",
            "महाराष्ट्रातील रहिवासी",
        ),
        "Caste Certificate": (
            "जात प्रमाणपत्र",
            "आरक्षणाच्या लाभांसाठी आवश्यक",
            "अनुसूचित जाती, जमाती व इतर मागासवर्गीय नागरिक",
        ),
        "Caste Validity Certificate": (
            "जात वैधता प्रमाणपत्र",
            "आरक्षणाच्या लाभांसाठी जात प्रमाणपत्राची पडताळणी",
            "अनुसूचित जाती, जमाती व इतर मागासवर्गीय नागरिक",
        ),
    }
    for scheme in schemes:
        original_text = (scheme["name"], scheme["benefits"], scheme["eligibility"])
        if is_marathi:
            scheme["name"], scheme["benefits"], scheme["eligibility"] = marathi_scheme_text[scheme["name"]]
        scheme["category_label"] = category_labels[scheme["category"]]
        scheme["search_text"] = " ".join(
            original_text
            + (scheme["category"],)
            + (scheme["name"], scheme["benefits"], scheme["eligibility"])
            + (search_terms[scheme["category"]],)
            + ((marathi_search_terms[scheme["category"]],) if is_marathi else ())
        )

    total_schemes = len(schemes)
    query = request.GET.get("q", "").strip()
    active_category = request.GET.get("category", "all")
    if active_category not in category_labels and active_category != "all":
        active_category = "all"

    filtered_schemes = [
        scheme
        for scheme in schemes
        if (
            active_category == "all"
            or scheme["category"] == active_category
        )
        and (
            not query
            or query.casefold() in scheme["search_text"].casefold()
        )
    ]

    # PAGINATION
    paginator = Paginator(filtered_schemes, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    template_name = "app/services_mr.html" if is_marathi else "app/services.html"
    return render(request, template_name, {
        "page_obj": page_obj,
        "total_schemes": total_schemes,
        "result_count": len(filtered_schemes),
        "category_count": len(category_labels),
        "categories": category_options,
        "active_category": active_category,
        "query": query,
        "is_marathi": is_marathi,
    })


def services(request, is_marathi=False):
    return database_services(request, is_marathi=is_marathi)
    
