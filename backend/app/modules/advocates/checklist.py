"""Versioned pilot checklist. Each application retains its configured check snapshot."""
DOCUMENTS = {"photo", "enrolment", "bar_id", "cop", "government_id", "selfie", "address", "membership"}
FIELDS = {
    "full_name": 255, "email": 255, "phone": 20, "city": 128, "district": 128,
    "languages": 250, "council": 128, "enrolment": 64, "year": 4, "cop": 500,
    "education": 500, "experience": 2, "primary_practice": 64, "secondary_practice": 250,
    "courts": 500, "office_address": 600, "office_phone": 20, "fees": 12,
    "modes": 128, "availability": 250, "membership": 250,
}
LAYERS = (
    {"enrolment": "Review the enrolment certificate", "number": "Match the number on the certificate",
     "bar_id": "Review the council identity card", "cop": "Review the Certificate of Practice",
     "government_id": "Review government photo identification", "liveness": "Witness identity and liveness",
     "address": "Review office address proof", "consent": "Review signed declaration and consent",
     "identity": "Cross-check name and identity across documents"},
    {"roll_name": "Match registered name on the official roll", "roll_number": "Match enrolment number and year",
     "roll_status": "Review available professional status"},
    {"court_activity": "Confirm identity and appearances from official court records"},
    {"membership_letter": "Review local membership letter", "membership": "Independently confirm local membership",
     "office_phone": "Verify the listed office number", "office_call": "Call the listed office",
     "office_address": "Cross-check professional address and contact"},
    {"final": "Final human decision"},
)
DOC_CHECKS = {"enrolment": "enrolment", "number": "enrolment", "bar_id": "bar_id", "cop": "cop",
              "government_id": "government_id", "address": "address", "membership_letter": "membership"}
OPTIONAL = {"court_activity", "membership_letter", "membership", "roll_status"}
WAIVABLE = OPTIONAL | {"cop"}
BADGES = {
    "Identity checked": ("liveness", "government_id", "identity"),
    "Bar Council record checked": ("roll_name", "roll_number"),
    "Court activity confirmed": ("court_activity",),
    "Office contact checked": ("office_call", "office_phone"),
    "Local association membership checked": ("membership_letter", "membership"),
    "Human review completed": ("final",),
}


def checklist():
    return {key: {"key": key, "label": label, "layer": layer, "mandatory": key not in OPTIONAL,
                  "status": "PENDING", "remark": None, "reviewed_at": None}
            for layer, checks in enumerate(LAYERS, 1) for key, label in checks.items()}
