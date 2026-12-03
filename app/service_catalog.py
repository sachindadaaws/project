from django.core.paginator import Paginator
from django.shortcuts import render

from dashboard.models import Service


MARATHI_SCHEME_TEXT = {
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

CATEGORY_LABELS = {
    "health": ("Healthcare", "आरोग्य"),
    "education": ("Education", "शिक्षण"),
    "employment": ("Employment", "रोजगार"),
    "housing": ("Housing", "गृहनिर्माण"),
    "agriculture": ("Agriculture", "शेती"),
    "women": ("Women & child", "महिला व बालकल्याण"),
    "senior": ("Senior citizens", "ज्येष्ठ नागरिक"),
    "other": ("Certificates", "प्रमाणपत्रे"),
}

SEARCH_TERMS = {
    "health": ("doctor hospital treatment medical insurance", "आरोग्य डॉक्टर रुग्णालय उपचार विमा"),
    "education": ("school college student scholarship fees", "शिक्षण शाळा महाविद्यालय विद्यार्थी शिष्यवृत्ती"),
    "employment": ("job work skills training loan", "रोजगार नोकरी काम कौशल्य प्रशिक्षण कर्ज"),
    "housing": ("house home shelter", "घर निवास गृहनिर्माण"),
    "agriculture": ("farmer farming crop kisan", "शेतकरी शेती पीक किसान"),
    "women": ("women girl child", "महिला मुलगी बालक"),
    "senior": ("elderly older pension", "ज्येष्ठ वृद्ध पेन्शन"),
    "other": ("certificate income caste domicile residence", "प्रमाणपत्र उत्पन्न जात अधिवास रहिवास"),
}


def services(request, is_marathi=False):
    category_options = [
        {
            "key": "all",
            "label": "सर्व सेवा" if is_marathi else "All services",
        },
        *[
            {
                "key": key,
                "label": labels[1 if is_marathi else 0],
            }
            for key, labels in CATEGORY_LABELS.items()
        ],
    ]
    schemes = []

    for service in Service.objects.filter(
        is_scheme=True,
        status=True,
    ).order_by("id"):
        original_text = (
            service.title,
            service.benefits,
            service.eligibility,
        )
        translated_text = MARATHI_SCHEME_TEXT.get(service.title)
        name, benefits, eligibility = original_text
        if is_marathi and translated_text:
            name, benefits, eligibility = translated_text

        english_terms, marathi_terms = SEARCH_TERMS[service.category]
        category_label = CATEGORY_LABELS[service.category][1 if is_marathi else 0]
        search_text = " ".join(
            original_text
            + (service.category, name, benefits, eligibility, english_terms)
            + ((marathi_terms,) if is_marathi else ())
        )
        schemes.append(
            {
                "name": name,
                "category": service.category,
                "category_label": category_label,
                "benefits": benefits,
                "eligibility": eligibility,
                "link": service.button_link,
                "search_text": search_text,
            }
        )

    category_keys = set(CATEGORY_LABELS)
    query = request.GET.get("q", "").strip()
    active_category = request.GET.get("category", "all")
    if active_category not in category_keys and active_category != "all":
        active_category = "all"

    filtered_schemes = [
        scheme
        for scheme in schemes
        if (active_category == "all" or scheme["category"] == active_category)
        and (not query or query.casefold() in scheme["search_text"].casefold())
    ]

    paginator = Paginator(filtered_schemes, 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    template_name = "app/services_mr.html" if is_marathi else "app/services.html"
    return render(
        request,
        template_name,
        {
            "page_obj": page_obj,
            "total_schemes": len(schemes),
            "result_count": len(filtered_schemes),
            "category_count": len(CATEGORY_LABELS),
            "categories": category_options,
            "active_category": active_category,
            "query": query,
            "is_marathi": is_marathi,
        },
    )
