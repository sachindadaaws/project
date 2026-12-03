from django.db import migrations


SCHEMES = [
    ("Ayushman Bharat (PM-JAY)", "health", "₹5 lakh free treatment per family", "SECC database eligible families", "https://pmjay.gov.in"),
    ("Mahatma Jyotiba Phule Jan Arogya Yojana", "health", "Cashless treatment in Maharashtra hospitals", "Residents of Maharashtra", "https://www.jeevandayee.gov.in"),
    ("Pradhan Mantri Suraksha Bima Yojana", "health", "₹2 lakh accident insurance", "Age 18–70 with bank account", "https://jansuraksha.gov.in"),
    ("Pradhan Mantri Jeevan Jyoti Bima Yojana", "health", "₹2 lakh life insurance", "Age 18–50", "https://jansuraksha.gov.in"),
    ("Post Matric Scholarship", "education", "Tuition + maintenance allowance", "SC/ST/OBC students", "https://mahadbt.maharashtra.gov.in"),
    ("Rajarshi Shahu Maharaj Scholarship", "education", "₹600/month support", "Economically weaker students", "https://mahadbt.maharashtra.gov.in"),
    ("EBC Scholarship", "education", "Fee reimbursement", "Income below ₹8 lakh", "https://mahadbt.maharashtra.gov.in"),
    ("Savitribai Phule Scholarship", "education", "Support for girl students", "Girls in govt schools", "https://mahadbt.maharashtra.gov.in"),
    ("MGNREGA", "employment", "100 days guaranteed work", "Rural households", "https://nrega.nic.in"),
    ("PM Kaushal Vikas Yojana", "employment", "Free skill training", "Youth 18+", "https://pmkvyofficial.org"),
    ("Chief Minister Employment Generation Programme", "employment", "Loan subsidy", "Entrepreneurs", "https://mahaonline.gov.in"),
    ("Stand-Up India", "employment", "Loan for SC/ST/Women", "Entrepreneurs", "https://standupmitra.in"),
    ("PM Awas Yojana (Urban)", "housing", "Home subsidy", "Urban poor", "https://pmaymis.gov.in"),
    ("PM Awas Yojana (Gramin)", "housing", "Rural housing support", "Rural families", "https://pmayg.nic.in"),
    ("Mhada Housing Scheme", "housing", "Affordable housing", "Maharashtra residents", "https://mhada.gov.in"),
    ("PM Kisan", "agriculture", "₹6000/year", "Farmers", "https://pmkisan.gov.in"),
    ("PM Fasal Bima Yojana", "agriculture", "Crop insurance", "Farmers", "https://pmfby.gov.in"),
    ("Kisan Credit Card", "agriculture", "Low-interest loans", "Farmers", "https://pmkisan.gov.in"),
    ("Beti Bachao Beti Padhao", "women", "Girl child support", "All families", "https://wcd.nic.in"),
    ("Sukanya Samriddhi Yojana", "women", "Savings for girl child", "Girl under 10 years", "https://nsiindia.gov.in"),
    ("Mahila Shakti Kendra", "women", "Empowerment support", "Women", "https://wcd.nic.in"),
    ("Indira Gandhi Pension", "senior", "Monthly pension", "Age 60+", "https://nsap.nic.in"),
    ("Senior Citizen Saving Scheme", "senior", "High interest savings", "Age 60+", "https://nsiindia.gov.in"),
    ("Income Certificate", "other", "Required for schemes", "All citizens", "https://aaplesarkar.mahaonline.gov.in"),
    ("Domicile Certificate", "other", "Proof of residence", "Maharashtra residents", "https://aaplesarkar.mahaonline.gov.in"),
    ("Caste Certificate", "other", "Reservation benefits", "SC/ST/OBC", "https://aaplesarkar.mahaonline.gov.in"),
    ("Caste Validity Certificate", "other", "Verification for reservation", "SC/ST/OBC", "https://aaplesarkar.mahaonline.gov.in"),
]

CATEGORY_ICONS = {
    "health": "fa-hospital",
    "education": "fa-graduation-cap",
    "employment": "fa-briefcase",
    "housing": "fa-hand-holding-heart",
    "agriculture": "fa-seedling",
    "women": "fa-female",
    "senior": "fa-hand-holding-heart",
    "other": "fa-file-alt",
}


def copy_public_data_and_seed_schemes(apps, schema_editor):
    database = schema_editor.connection.alias
    OldContact = apps.get_model("app", "ContactMessage")
    OldIssue = apps.get_model("app", "IssueReport")
    OldVolunteer = apps.get_model("app", "Volunteer")
    TeamMember = apps.get_model("app", "TeamMember")
    Contact = apps.get_model("dashboard", "ContactMessage")
    Issue = apps.get_model("dashboard", "PublicIssue")
    Service = apps.get_model("dashboard", "Service")

    for old in OldContact.objects.using(database).all().iterator():
        contact = Contact.objects.using(database).create(
            name=old.name,
            email=old.email,
            mobile=old.phone,
            subject=old.subject,
            grievance_type=old.grievance_type,
            message=old.message,
            status="Read" if old.is_read else "Unread",
        )
        Contact.objects.using(database).filter(pk=contact.pk).update(
            created_at=old.created_at,
        )

    priority_by_severity = {
        "Low": "Low",
        "Medium": "Medium",
        "High": "High",
        "Very Critical": "Urgent",
    }
    for old in OldIssue.objects.using(database).all().iterator():
        issue = Issue.objects.using(database).create(
            name=old.name,
            mobile=old.phone,
            email="",
            village=old.village,
            address=old.address,
            taluka="",
            district="",
            subject=old.main_issue,
            description=old.suggestion,
            severity=old.severity,
            duration=old.duration,
            impact=old.impact,
            development_priority=old.priority,
            scheme=old.scheme,
            reported=old.reported,
            roads=old.roads,
            water=old.water,
            jobs=old.jobs,
            service=old.service,
            satisfaction=old.satisfaction,
            area_type=old.area_type,
            priority=priority_by_severity.get(old.severity, "Medium"),
        )
        Issue.objects.using(database).filter(pk=issue.pk).update(
            created_at=old.created_at,
            updated_at=old.created_at,
        )

    for old in OldVolunteer.objects.using(database).all().iterator():
        parts = []
        if old.interests:
            parts.append(f"Areas of interest: {old.interests}")
        if old.message:
            parts.append(old.message)
        member = TeamMember.objects.using(database).create(
            name=old.name,
            email=old.email,
            mobile_no=old.phone,
            address="",
            message="\n\n".join(parts),
            is_reviewed=False,
        )
        TeamMember.objects.using(database).filter(pk=member.pk).update(
            created_at=old.created_at,
        )

    for title, category, benefits, eligibility, link in SCHEMES:
        defaults = {
            "category": category,
            "benefits": benefits,
            "eligibility": eligibility,
            "description": benefits,
            "icon": CATEGORY_ICONS[category],
            "button_text": "Official scheme details",
            "button_link": link,
            "is_scheme": True,
        }
        service = Service.objects.using(database).filter(title=title).order_by("pk").first()
        if service is None:
            Service.objects.using(database).create(title=title, **defaults)
        elif not service.is_scheme:
            for field, value in defaults.items():
                setattr(service, field, value)
            service.save(using=database)


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0009_issuereport_area_type_issuereport_impact_and_more"),
        ("dashboard", "0005_publicissue_address_publicissue_area_type_and_more"),
    ]

    operations = [
        migrations.RunPython(
            copy_public_data_and_seed_schemes,
            migrations.RunPython.noop,
        ),
    ]
