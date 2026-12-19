
import re


# ======================================
# COMMON SYMPTOMS
# ======================================

SYMPTOMS = {
    "fever": r"\b(?:fever|feverish)\b",
    "headache": r"\b(?:headaches?|head pain)\b",
    "cold": r"\bcold\b",
    "cough": r"\bcough(?:ing)?\b",
    "stomach pain": r"\b(?:stomach pain|abdominal pain)\b",
    "vomiting": r"\bvomit(?:ing|ed)?\b",
    "dizziness": r"\bdizz(?:y|iness)\b",
    "sore throat": r"\bsore throat\b",
    "fatigue": r"\b(?:fatigue|weakness)\b",
    "diarrhea": r"\bdiarrh(?:ea|oea)\b"
}


# ======================================
# MEDICAL LABELS - ENGLISH AND KANNADA
# ======================================

LABELS = {

    "symptoms": (
        r"current symptoms|reported symptoms|symptoms|symptom|"
        r"ಪ್ರಸ್ತುತ ಲಕ್ಷಣಗಳು"
    ),

    "duration": (
        r"symptom duration|duration|"
        r"ಲಕ್ಷಣಗಳ ಅವಧಿ"
    ),

    "severity": (
        r"symptom severity|severity|"
        r"ಲಕ್ಷಣಗಳ ತೀವ್ರತೆ"
    ),

    "allergies": (
        r"known allergies|allergies|allergy|"
        r"ತಿಳಿದಿರುವ ಅಲರ್ಜಿಗಳು"
    ),

    "medications": (
        r"current medicines|current medications|"
        r"taking medication|medications|medicines|medicine|"
        r"ಪ್ರಸ್ತುತ ಔಷಧಿಗಳು"
    ),

    "previous": (
        r"existing medical conditions|existing conditions|"
        r"previous conditions|past medical history|"
        r"previous illnesses|"
        r"ಹಿಂದಿನ ಕಾಯಿಲೆಗಳು"
    ),

    "surgeries": (
        r"previous surgeries|previous surgery|surgeries|surgery|"
        r"ಹಿಂದಿನ ಶಸ್ತ್ರಚಿಕಿತ್ಸೆಗಳು"
    ),

    "family": (
        r"family conditions|family medical history|"
        r"ಕುಟುಂಬದ ವೈದ್ಯಕೀಯ ಇತಿಹಾಸ"
    ),

    "condition_details": r"condition details|ಕಾಯಿಲೆಗಳ ವಿವರಗಳು",

    "surgery_details": r"surgery details",

    "medication_details": r"medication details",

    "allergy_details": r"allergy details",

    "family_details": r"family details",

    "other": (
        r"patient name|name|age|additional details|"
        r"consent|preferred language"
    )
}


# ======================================
# PARSE MEDICAL HISTORY
# ======================================

def parse_history(text):

    if not isinstance(text, str):
        return {}, ""

    # Ignore disclaimer
    text = re.split(
        r"Important notice|END OF SAMPLE DOCUMENT",
        text,
        flags=re.I
    )[0]

    # Remove general section headings
    text = re.sub(
        r"Patient Details|Medical History|"
        r"Medication and Allergy Information",
        "",
        text,
        flags=re.I
    )

    # Sort labels by length to match longer labels first
    label_patterns = sorted(
        LABELS.items(),
        key=lambda item: len(item[1]),
        reverse=True
    )

    pattern = (
        r"(?<!\w)(?:"
        + "|".join(
            f"(?P<{key}>{value})"
            for key, value in label_patterns
        )
        + r")\s*:?\s*"
    )

    matches = list(re.finditer(pattern, text, re.I))

    fields = {}

    for i, match in enumerate(matches):

        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        value = text[match.end():end].strip(
            " \n\t:;,."
        )

        if value:
            fields.setdefault(
                match.lastgroup, []
            ).append(value)

    free_text = (
        text[:matches[0].start()]
        if matches
        else text
    )

    return fields, free_text


# ======================================
# FILTER PATIENT INFORMATION
# ======================================

def patient_clauses(text):

    clauses = re.split(
        r"\.(?!\d)|[;!?\n]+|\b(?:but|however)\b",
        text,
        flags=re.I
    )

    for clause in clauses:

        clause = clause.strip(" ,")

        if not clause:
            continue

        if re.search(
            r"\b(?:mother|father|sister|brother|son|"
            r"daughter|wife|husband|parents?|family|"
            r"grandmother|grandfather|friend)\b",
            clause,
            re.I
        ):
            continue

        if re.search(
            r"\b(?:possible|possibly|suspected|"
            r"might|maybe|if|rule out)\b",
            clause,
            re.I
        ):
            continue

        yield clause


# ======================================
# NEGATION DETECTION
# ======================================

def mentioned(clause, pattern):

    for match in re.finditer(pattern, clause, re.I):

        before = clause[:match.start()]

        cues = list(re.finditer(
            r"\b(?:(?P<negative>"
            r"no|not\s+(?:have|has|report|reports|"
            r"experience|experiences)|not|without|"
            r"denies|denied|never\s+(?:had|has|have)|"
            r"never|negative for)"
            r"|(?P<positive>"
            r"has|have|reports?|experiences?|"
            r"developed|complains of))\b",
            before,
            re.I
        ))

        if cues and cues[-1].lastgroup == "negative":
            continue

        after = clause[match.end():]

        if re.match(
            r"\s+(?:is\s+)?(?:absent|denied|negative)\b",
            after,
            re.I
        ):
            continue

        return True

    return False


# ======================================
# REMOVE DUPLICATE INFORMATION
# ======================================

def unique_join(values):

    if not values:
        return None

    return "; ".join(dict.fromkeys(values))


# ======================================
# GENERATE MEDICAL SUMMARY
# ======================================

def generate_summary(history_text):

    if not isinstance(history_text, str):
        raise TypeError(
            "Medical history must be a string"
        )

    text = history_text.strip()

    if not text:

        return (
            "PATIENT CASE HISTORY\n"
            "--------------------\n"
            "No medical history provided."
        )

    fields, free_text = parse_history(text)

    # ----------------------------------
    # Clean values
    # ----------------------------------

    def clean_value(values, empty_phrases):

        cleaned = []

        for value in values:

            value = value.strip(" :;,.")

            if not value:
                continue

            normalized = value.lower().strip()

            if normalized in [
                "no", "none", "nil", "not available",
                "ಇಲ್ಲ", "ನೋ"
            ]:
                cleaned.append("None reported")
                continue

            if any(
                phrase.lower() in normalized
                for phrase in empty_phrases
            ):
                cleaned.append("None reported")
            else:
                cleaned.append(value)

        return unique_join(cleaned)

    # ----------------------------------
    # Connect Yes/No answers with details
    # ----------------------------------

    def get_medical_value(main_key, details_key):

        main_values = fields.get(main_key, [])
        detail_values = fields.get(details_key, [])

        if detail_values:

            valid_details = [
                value.strip()
                for value in detail_values
                if value.strip().lower() not in [
                    "not provided",
                    "none",
                    "no",
                    "nil",
                    "not available",
                    "ಇಲ್ಲ",
                    "ನೋ"
                ]
            ]

            if valid_details:
                return unique_join(valid_details)

        if main_values:

            value = main_values[-1].strip()
            normalized = value.lower()

            if normalized in [
                "no", "none", "nil", "ಇಲ್ಲ", "ನೋ"
            ]:
                return "None reported"

            if normalized in ["yes", "ಹೌದು"]:
                return "Details not provided"

            return value

        return None

    # ----------------------------------
    # Symptoms
    # ----------------------------------

    symptoms = clean_value(
        fields.get("symptoms", []),
        ["not provided", "no symptom details"]
    )

    if not symptoms:

        clauses = list(patient_clauses(free_text))

        found = [
            name
            for name, pattern in SYMPTOMS.items()
            if any(
                mentioned(clause, pattern)
                for clause in clauses
            )
        ]

        symptoms = (
            ", ".join(found)
            if found
            else None
        )

    # ----------------------------------
    # Duration
    # ----------------------------------

    duration = clean_value(
        fields.get("duration", []),
        ["not provided"]
    )

    # ----------------------------------
    # Severity
    # ----------------------------------

    severity = clean_value(
        fields.get("severity", []),
        ["not provided"]
    )

    # ----------------------------------
    # Allergies
    # ----------------------------------

    allergies = get_medical_value(
        "allergies",
        "allergy_details"
    )

    # ----------------------------------
    # Medications
    # ----------------------------------

    medications = get_medical_value(
        "medications",
        "medication_details"
    )

    # ----------------------------------
    # Previous conditions
    # ----------------------------------

    previous = get_medical_value(
        "previous",
        "condition_details"
    )

    # ----------------------------------
    # Previous surgeries
    # ----------------------------------

    surgeries = get_medical_value(
        "surgeries",
        "surgery_details"
    )

    # ----------------------------------
    # Family medical history
    # ----------------------------------

    family = get_medical_value(
        "family",
        "family_details"
    )

    # ==================================
    # STRUCTURED SUMMARY
    # ==================================

    summary = (
        "PATIENT CASE HISTORY\n"
        "--------------------\n"
        f"Symptoms: {symptoms or 'Not reported'}\n"
        f"Duration: {duration or 'Not reported'}\n"
        f"Severity: {severity or 'Not reported'}\n"
        f"Allergies: {allergies or 'Not reported'}\n"
        f"Medications: {medications or 'Not reported'}\n"
        f"Previous Conditions: {previous or 'Not reported'}\n"
        f"Previous Surgeries: {surgeries or 'Not reported'}\n"
        f"Family Medical History: {family or 'Not reported'}"
    )

    return (
        summary
        + "\n\nNote: AI-generated summary. Requires doctor review."
    )


# ======================================
# TEST AI PROCESSOR
# ======================================

if __name__ == "__main__":

    print("\n================================")
    print("    MEDIKIOSK AI PROCESSOR")
    print("================================")

    history = input(
        "\nEnter patient medical history:\n"
    ).strip()

    print("\n" + generate_summary(history))

    print(
        "\nIMPORTANT: Verify the summary "
        "against the original patient history."
    )
