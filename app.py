import asyncio
from io import BytesIO
import edge_tts
from datetime import date
import re
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid
from werkzeug.utils import secure_filename
from flask_cors import CORS

import database
from supabase import create_client
import mimetypes

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
from ai_module import ai_processor
from ai_module.ocr.multilingual_ocr import extract_text
from ai_module.document_extraction import extract_document_text


# Optional voice translation module
try:
    from ai_module.voice_module.translator import translate_to_english
    TRANSLATION_AVAILABLE = True

except Exception as error:
    translate_to_english = None
    TRANSLATION_AVAILABLE = False
    print(f"Voice translation unavailable: {error}")

# Optional audio processing module
try:
    from ai_module.audio_processor import process_audio
    AUDIO_PROCESSING_AVAILABLE = True
except Exception as error:
    process_audio = None
    AUDIO_PROCESSING_AVAILABLE = False
    print(f"Audio processing unavailable: {error}")


from ai_module.nlp.medical_extraction import extract_medical_info
from ai_module.summarization.medical_summary import generate_medical_summary


# ======================================
# FLASK APPLICATION CONFIGURATION
# ======================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "medikiosk-development-secret-change-before-deployment"
)

# Session cookie configuration
IS_PRODUCTION = bool(os.environ.get("FRONTEND_URL"))

app.config.update(
    SESSION_COOKIE_SECURE=IS_PRODUCTION,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="None" if IS_PRODUCTION else "Lax"
)

# Doctor demo login configuration
DOCTOR_EMAIL = "doctor@medikiosk.com"

DOCTOR_PASSWORD_HASH = (
    "scrypt:32768:8:1$VyPxvv3EoGqoiICm$2d05cb0dcca06caf2fe40f1667b25ec58d2ed4a3f67adad2d385f73ee8202a5cadfd9556299cde3c7d27b49aeb2b834307d80864a174ca6e037bdf62b7c72918"
)


# ======================================
# AUTHENTICATION DECORATORS
# ======================================

def doctor_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        if not session.get("doctor_email"):
            return jsonify({
                "error": "Unauthorized. Please login as a doctor."
            }), 401

        return func(*args, **kwargs)

    return wrapper


# Allow patients to access their own records
# and authenticated doctors to access patient records
def patient_or_doctor_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        if session.get("doctor_email"):
            return func(*args, **kwargs)

        if not session.get("patient_id"):
            return jsonify({
                "error": "Please login as a patient or doctor."
            }), 401

        if session["patient_id"] != kwargs.get("patient_id"):
            return jsonify({
                "error": "You cannot access another patient's records."
            }), 403

        return func(*args, **kwargs)

    return wrapper


# Patient authentication decorator
def patient_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        if not session.get("patient_id"):
            return jsonify({
                "error": "Unauthorized. Please login as a patient."
            }), 401

        if session["patient_id"] != kwargs.get("patient_id"):
            return jsonify({
                "error": "You cannot access another patient's records."
            }), 403

        return func(*args, **kwargs)

    return wrapper


# ======================================
# MEDICAL DOCUMENT SETTINGS
# ======================================

UPLOAD_FOLDER = os.path.join("uploads", "medical_documents")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "pdf", "png", "jpg", "jpeg", "doc", "docx"
}


# ======================================
# FRONTEND PAGE ROUTES
# ======================================

@app.route("/")
def home():
    return send_from_directory("frontend", "dashboard.html")


@app.route("/<path:filename>")
def frontend_pages(filename):

    protected_pages = [
        "doctor-dashboard.html",
        "doctor-review.html"
    ]

    if filename in protected_pages:
        if not session.get("doctor_email"):
            return send_from_directory(
                "frontend",
                "doctor-login.html"
            )

    return send_from_directory("frontend", filename)


# ======================================
# CORS AND DATABASE INITIALIZATION
# ======================================

ALLOWED_FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "FRONTEND_URL",
        "http://127.0.0.1:5500"
    ).split(",")
    if origin.strip()
]

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": ALLOWED_FRONTEND_ORIGINS
        }
    },
    supports_credentials=True
)

database.create_table()


# ======================================
# BACKEND STATUS API
# ======================================

@app.route("/api/status", methods=["GET"])
def backend_status():

    return jsonify({
        "message": "Patient Management Backend Running"
    }), 200


# ======================================
# KANNADA TEXT TO SPEECH API
# ======================================

@app.route("/api/tts", methods=["POST"])
def kannada_text_to_speech():

    # Only logged-in patients or doctors can use TTS
    if not session.get("patient_id") and not session.get("doctor_email"):
        return jsonify({
            "error": "Please login to use text-to-speech."
        }), 401

    data = request.get_json(silent=True) or {}

    text = data.get("text", "")
    language = data.get("language", "")

    if language != "kn":
        return jsonify({
            "error": "This endpoint currently supports Kannada only."
        }), 400

    if not isinstance(text, str) or not text.strip():
        return jsonify({
            "error": "Text is required."
        }), 400

    text = text.strip()

    if len(text) > 1500:
        return jsonify({
            "error": "Text is too long."
        }), 400

    try:

        async def generate_audio():

            communicate = edge_tts.Communicate(
                text,
                "kn-IN-SapnaNeural"
            )

            audio_data = bytearray()

            async for chunk in communicate.stream():

                if chunk["type"] == "audio":
                    audio_data.extend(chunk["data"])

            return bytes(audio_data)

        audio_bytes = asyncio.run(generate_audio())

        if not audio_bytes:
            raise ValueError("No audio was generated.")

        return send_file(
            BytesIO(audio_bytes),
            mimetype="audio/mpeg",
            as_attachment=False,
            download_name="kannada_speech.mp3"
        )

    except Exception:

        app.logger.exception("Kannada TTS generation failed")

        return jsonify({
            "error": "Unable to generate Kannada speech."
        }), 500


# ======================================
# REGISTER PATIENT API
# ======================================

@app.route("/api/patients", methods=["POST"])
def register_patient():

    data = request.get_json(silent=True) or {}

    print("RECEIVED DATA:", data)
    print("RECEIVED DOB:", repr(data.get("dob")))

    name = data.get("name")
    dob = data.get("dob")
    gender = data.get("gender")
    phone = data.get("phone")
    email = data.get("email") or None
    language = data.get("language")
    address = data.get("address") or None
    consent = data.get("consent")
    password = data.get("password", "")

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({
            "error": "Password must be at least 8 characters long"
        }), 400

    # Validate name
    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Name is required"}), 400

    # Validate date of birth and calculate age
    try:
        birth_date = date.fromisoformat(dob)

        if birth_date >= date.today():
            raise ValueError()

        age = date.today().year - birth_date.year

        if (date.today().month, date.today().day) < (
            birth_date.month, birth_date.day
        ):
            age -= 1

        if age > 130:
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({
            "error": "Enter a valid date of birth"
        }), 400

    # Validate gender
    if gender not in [
        "Male", "Female", "Other", "Prefer not to say"
    ]:
        return jsonify({
            "error": "Select a valid gender"
        }), 400

    existing_patient = database.get_patient_by_phone(phone)

    if existing_patient:
        return jsonify({
            "error": "This mobile number is already registered. Please login."
        }), 409

    # Validate phone
    if not isinstance(phone, str) or not re.fullmatch(r"[6-9]\d{9}", phone):
        return jsonify({
            "error": "Enter a valid 10-digit mobile number"
        }), 400

    # Validate email if provided
    if email is not None:
        if not isinstance(email, str) or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ):
            return jsonify({
                "error": "Enter a valid email address"
            }), 400

    # Validate preferred language
    if language not in ["English", "Kannada", "Hindi"]:
        return jsonify({
            "error": "Select a preferred language"
        }), 400

    # Validate consent
    if consent is not True:
        return jsonify({
            "error": "Patient consent is required"
        }), 400

    password_hash = generate_password_hash(password)

    # Save patient
    patient_id = database.add_patient(
        name.strip(),
        dob,
        age,
        gender,
        phone,
        email,
        language,
        address,
        consent,
        password_hash
    )

    return jsonify({
        "message": "Patient registered successfully",
        "patient_id": patient_id,
        "name": name.strip(),
        "age": age
    }), 201


# ======================================
# PATIENT LOGIN API
# ======================================

@app.route("/api/patient/login", methods=["POST"])
def patient_login():

    data = request.get_json(silent=True) or {}

    phone = data.get("phone", "").strip()
    password = data.get("password", "")

    if not phone or not password:
        return jsonify({
            "error": "Mobile number and password are required"
        }), 400

    patient = database.get_patient_by_phone(phone)

    if not patient or not patient.get("password_hash"):
        return jsonify({
            "error": "Invalid mobile number or password"
        }), 401

    if not check_password_hash(patient["password_hash"], password):
        return jsonify({
            "error": "Invalid mobile number or password"
        }), 401

    # Start patient session
    session.pop("doctor_email", None)

    session["patient_id"] = patient["patient_id"]
    session["patient_name"] = patient["name"]

    return jsonify({
        "message": "Patient login successful",
        "patient_id": patient["patient_id"],
        "name": patient["name"]
    }), 200


# ======================================
# PATIENT LOGOUT API
# ======================================

@app.route("/api/patient/logout", methods=["POST"])
def patient_logout():

    if not session.get("patient_id"):
        return jsonify({
            "error": "No active patient session"
        }), 401

    session.pop("patient_id", None)
    session.pop("patient_name", None)

    return jsonify({
        "message": "Patient logged out successfully"
    }), 200


# ======================================
# GET ALL PATIENTS API
# ======================================

@app.route("/api/patients", methods=["GET"])
@doctor_required
def get_all_patients():

    patients = database.get_patients()

    return jsonify(patients)


# ======================================
# GET SINGLE PATIENT API
# ======================================

@app.route("/api/patients/<int:patient_id>", methods=["GET"])
@patient_or_doctor_required
def get_single_patient(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    return jsonify(patient), 200


# ======================================
# SUBMIT PATIENT MEDICAL HISTORY API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/history",
    methods=["POST"]
)
@patient_required
def submit_history(patient_id):

    patients = database.get_patients()

    patient_exists = any(
        patient["id"] == patient_id
        for patient in patients
    )

    if not patient_exists:
        return jsonify({
            "error": "Patient not found"
        }), 404

    data = request.get_json(silent=True) or {}

    history_text = data.get("history_text")

    if not isinstance(history_text, str) or not history_text.strip():
        return jsonify({
            "error": "Medical history is required"
        }), 400

    history_id = database.add_history(
        patient_id,
        history_text.strip()
    )

    return jsonify({
        "message": "Medical history saved successfully",
        "history_id": history_id,
        "patient_id": patient_id
    }), 201


# ======================================
# RETRIEVE PATIENT MEDICAL HISTORY API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/history",
    methods=["GET"]
)
@patient_or_doctor_required
def retrieve_history(patient_id):

    patients = database.get_patients()

    patient_exists = any(
        patient["id"] == patient_id
        for patient in patients
    )

    if not patient_exists:
        return jsonify({
            "error": "Patient not found"
        }), 404

    histories = database.get_history(patient_id)

    return jsonify(histories), 200


# ======================================
# SAVE DOCTOR REVIEW API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/review",
    methods=["POST"]
)
@doctor_required
def save_patient_review(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    data = request.get_json(silent=True) or {}

    summary_id = data.get("summary_id")
    doctor_notes = data.get("doctor_notes", "")

    if not isinstance(doctor_notes, str) or not doctor_notes.strip():
        return jsonify({
            "error": "Doctor notes are required"
        }), 400

    if summary_id is None:
        return jsonify({
            "error": "Summary ID is required"
        }), 400

    try:
        summary_id = int(summary_id)
    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid summary ID"
        }), 400

    doctor_notes = doctor_notes.strip()

    saved = database.save_doctor_review(
        patient_id,
        summary_id,
        doctor_notes
    )

    if not saved:
        return jsonify({
            "error": "AI summary not found for this patient"
        }), 404

    return jsonify({
        "message": "Doctor review saved successfully",
        "patient_id": patient_id,
        "summary_id": summary_id,
        "doctor_notes": doctor_notes,
        "review_status": "Reviewed"
    }), 200


# ======================================
# RETRIEVE DOCTOR REVIEW API
# DOCTOR ONLY - PRIVATE NOTES
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/review",
    methods=["GET"]
)
@doctor_required
def get_patient_review(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    review = database.get_doctor_review(patient_id)

    if review is None:
        return jsonify({
            "patient_id": patient_id,
            "doctor_notes": "",
            "review_status": "Pending Review",
            "reviewed_at": None
        }), 200

    return jsonify(review), 200


# ======================================
# PATIENT-SAFE REVIEW STATUS API
# DOES NOT RETURN DOCTOR NOTES
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/review-status",
    methods=["GET"]
)
@patient_or_doctor_required
def get_patient_review_status(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    review = database.get_doctor_review(patient_id)

    if review is None:
        return jsonify({
            "patient_id": patient_id,
            "review_status": "Pending Review",
            "reviewed_at": None
        }), 200

    # Only return review status and date.
    # Never return private doctor notes.
    return jsonify({
        "patient_id": patient_id,
        "review_status": review.get(
            "review_status",
            "Pending Review"
        ),
        "reviewed_at": review.get("reviewed_at")
    }), 200


# ======================================
# GENERATE AI PATIENT SUMMARY API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/generate-summary",
    methods=["POST"]
)
@patient_or_doctor_required
def generate_patient_summary(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    # Retrieve medical history
    histories = database.get_history(patient_id)

    if histories:
        latest_history = histories[0]
        history_text = latest_history.get(
            "history_text", ""
        ).strip()
        history_id = latest_history["history_id"]

    else:
        history_text = "No medical history submitted by the patient."
        history_id = None

    # Generate AI summary
    try:
        summary = ai_processor.generate_summary(history_text)

        # Save AI summary
        summary_id = database.save_ai_summary(
            patient_id,
            history_id,
            summary
        )

        return jsonify({
            "message": "AI summary generated and saved successfully",
            "patient_id": patient_id,
            "summary_id": summary_id,
            "summary": summary,
            "review_status": "Pending doctor review"
        }), 200

    except Exception:
        app.logger.exception(
            "AI summary generation failed"
        )

        return jsonify({
            "error": "Unable to generate AI summary"
        }), 500


# ======================================
# GET AI SUMMARIES API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/summaries",
    methods=["GET"]
)
@patient_or_doctor_required
def get_patient_summaries(patient_id):

    patient = database.get_patient(patient_id)

    if not patient:
        return jsonify({
            "error": "Patient not found"
        }), 404

    summaries = database.get_ai_summaries(patient_id)

    return jsonify({
        "patient_id": patient_id,
        "summaries": summaries
    }), 200


# ======================================
# MEDICAL DOCUMENT UPLOAD API
# ======================================


@app.route(
    "/api/patients/<int:patient_id>/documents",
    methods=["POST"]
)
@patient_or_doctor_required
def upload_medical_document(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({"error": "Patient not found"}), 404

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if not file or not file.filename:
        return jsonify({"error": "Please select a file"}), 400

    safe_name = secure_filename(file.filename)

    if "." not in safe_name:
        return jsonify({"error": "Invalid file type"}), 400

    extension = safe_name.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "File type not allowed"}), 400

    if extension == "doc":
        return jsonify({
            "error": "Old .doc files are not supported. Please upload PDF or DOCX."
        }), 400

    language = request.form.get(
        "language", "english"
    ).strip().lower()

    if language not in {"english", "kannada", "hindi"}:
        return jsonify({
            "error": "Unsupported report language"
        }), 400

    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    file_path = os.path.join(UPLOAD_FOLDER, stored_name)

    file.save(file_path)

    try:
        extracted_text = None
        english_text = None
        medical_info = None
        summary = None

        processing_status = "Document uploaded; text extraction pending"

        # Step 1: Save original document to Supabase Storage

        storage_path = f"{patient_id}/{stored_name}"

        mime_type = (
            mimetypes.guess_type(safe_name)[0]
            or "application/octet-stream"
        )

        with open(file_path, "rb") as uploaded_file:
            file_bytes = uploaded_file.read()

        supabase.storage.from_("medical-documents").upload(
            storage_path,
            file_bytes,
            file_options={
                "content-type": mime_type,
                "upsert": "false"
            }
        )

        app.logger.info(
            "Document saved to Supabase Storage: %s",
            storage_path
        )

        # Step 2: Attempt text extraction

        try:
            if extension in {"png", "jpg", "jpeg"}:
                extracted_text = extract_text(
                    file_path,
                    language
                )

            elif extension in {"pdf", "docx"}:
                extracted_text = extract_document_text(file_path)

        except Exception:
            app.logger.exception(
                "Text extraction unavailable for %s",
                safe_name
            )

            processing_status = (
                "Document uploaded successfully. "
                "Text extraction is pending."
            )

        if extracted_text and extracted_text.strip():

            # Step 3: Translate text when possible

            if language == "english":
                english_text = extracted_text

            elif TRANSLATION_AVAILABLE:
                try:
                    lang_code = (
                        "kn-IN" if language == "kannada"
                        else "hi-IN"
                    )

                    english_text = translate_to_english(
                        extracted_text,
                        lang_code
                    )

                except Exception:
                    app.logger.exception(
                        "Medical document translation failed"
                    )

            # Step 4: Generate medical information and summary

            if english_text:
                try:
                    medical_info = extract_medical_info(
                        english_text
                    )

                    summary = generate_medical_summary(
                        medical_info
                    )

                    processing_status = "Text extracted successfully"

                except Exception:
                    app.logger.exception(
                        "Medical analysis failed"
                    )

                    processing_status = (
                        "Document uploaded. "
                        "AI analysis is pending."
                    )

            else:
                processing_status = (
                    "Document uploaded. "
                    "Translation is pending."
                )

        # Step 5: Save document details in PostgreSQL

        document_type = request.form.get("document_type") or None
        document_date = request.form.get("document_date") or None

        document_id = database.add_medical_document(
            patient_id,
            safe_name,
            document_type,
            storage_path,
            extracted_text,
            document_date
        )

        return jsonify({
            "message": "Medical document uploaded successfully",
            "document_id": document_id,
            "patient_id": patient_id,
            "file_name": safe_name,
            "language": language,
            "extracted_text": extracted_text,
            "english_text": english_text,
            "medical_info": medical_info,
            "summary": summary,
            "processing_status": processing_status,
            "review_status": "Pending doctor review"
        }), 201

    except Exception:

        if os.path.exists(file_path):
            os.remove(file_path)

        app.logger.exception(
            "Medical document upload failed"
        )

        return jsonify({
            "error": "Unable to save medical document. Please try again."
        }), 500



# ======================================
# GET PATIENT MEDICAL DOCUMENTS API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/documents",
    methods=["GET"]
)
@patient_or_doctor_required
def get_patient_documents(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    documents = database.get_medical_documents(patient_id)

    return jsonify({
        "patient_id": patient_id,
        "documents": documents
    }), 200


# ======================================
# VIEW / DOWNLOAD MEDICAL DOCUMENT
# DOCTOR ONLY
# ======================================


@app.route(
    "/api/documents/<int:document_id>/view",
    methods=["GET"]
)
def view_medical_document(document_id):

    # Check whether a patient or doctor is logged in
    doctor_email = session.get("doctor_email")
    patient_id = session.get("patient_id")

    if not doctor_email and not patient_id:
        return jsonify({
            "error": "Please login as a patient or doctor."
        }), 401

    document = None

    patients = database.get_patients()

    for patient in patients:

        documents = database.get_medical_documents(
            patient["id"]
        )

        for item in documents:

            if item["document_id"] == document_id:
                document = item
                break

        if document:
            break

    if document is None:
        return jsonify({
            "error": "Document not found"
        }), 404

    # Verify that the patient owns this document
    if not doctor_email and int(patient_id) != int(document["patient_id"]):
        return jsonify({
            "error": "You cannot access another patient's document."
        }), 403

        
    storage_path = document["file_path"]

    try:
        file_bytes = supabase.storage.from_("medical-documents").download(storage_path)

        mime_type = mimetypes.guess_type(storage_path)[0] or "application/octet-stream"

        return send_file(
            BytesIO(file_bytes),
            mimetype=mime_type,
            as_attachment=request.args.get("download") == "1",
            download_name=os.path.basename(storage_path).split("_", 1)[-1]
        )

    except Exception:
        app.logger.exception("Failed to retrieve document from Supabase Storage")
        return jsonify({"error": "Document could not be retrieved from storage."}), 404



# ======================================
# SAVE PATIENT CONSENT API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/consent",
    methods=["POST"]
)
@doctor_required
def save_patient_consent(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    data = request.get_json(silent=True) or {}

    consent_type = data.get("consent_type")
    consent_status = data.get("consent_status")

    if not isinstance(consent_type, str) or not consent_type.strip():
        return jsonify({
            "error": "Consent type is required"
        }), 400

    if consent_status not in [
        "Granted", "Denied", "Withdrawn"
    ]:
        return jsonify({
            "error": "Consent status must be Granted, Denied, or Withdrawn"
        }), 400

    consent_id = database.add_consent_record(
        patient_id,
        consent_type.strip(),
        consent_status
    )

    return jsonify({
        "message": "Patient consent saved successfully",
        "consent_id": consent_id,
        "patient_id": patient_id,
        "consent_type": consent_type.strip(),
        "consent_status": consent_status
    }), 201


# ======================================
# GET PATIENT CONSENT RECORDS API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/consent",
    methods=["GET"]
)
@doctor_required
def get_patient_consent(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    records = database.get_consent_records(patient_id)

    return jsonify({
        "patient_id": patient_id,
        "consent_records": records
    }), 200


# ======================================
# SAVE PATIENT TRIAGE ALERT API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/alerts",
    methods=["POST"]
)
@doctor_required
def save_patient_alert(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    data = request.get_json(silent=True) or {}

    history_id = data.get("history_id")
    alert_description = data.get("alert_description")
    priority = data.get("priority")

    if (
        not isinstance(alert_description, str)
        or not alert_description.strip()
    ):
        return jsonify({
            "error": "Alert description is required"
        }), 400

    if priority not in ["Low", "Medium", "High", "Critical"]:
        return jsonify({
            "error": "Invalid alert priority"
        }), 400

    if history_id is not None:

        try:
            history_id = int(history_id)

        except (ValueError, TypeError):
            return jsonify({
                "error": "Invalid history ID"
            }), 400

        histories = database.get_history(patient_id)

        if not any(
            h["history_id"] == history_id
            for h in histories
        ):
            return jsonify({
                "error": "Medical history not found for this patient"
            }), 404

    alert_id = database.add_triage_alert(
        patient_id,
        history_id,
        alert_description.strip(),
        priority
    )

    return jsonify({
        "message": "Patient alert saved successfully",
        "alert_id": alert_id,
        "patient_id": patient_id,
        "history_id": history_id,
        "priority": priority
    }), 201


# ======================================
# GET PATIENT TRIAGE ALERTS API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/alerts",
    methods=["GET"]
)
@doctor_required
def get_patient_alerts(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    alerts = database.get_triage_alerts(patient_id)

    return jsonify({
        "patient_id": patient_id,
        "alerts": alerts
    }), 200


# ======================================
# MULTILINGUAL VOICE RECOGNITION API
# ======================================

@app.route(
    "/api/patients/<int:patient_id>/voice",
    methods=["POST"]
)
@doctor_required
def process_patient_voice(patient_id):

    patient = database.get_patient(patient_id)

    if patient is None:
        return jsonify({
            "error": "Patient not found"
        }), 404

    # Check uploaded audio
    if "file" not in request.files:
        return jsonify({
            "error": "No audio file uploaded"
        }), 400

    file = request.files["file"]

    if not file or not file.filename:
        return jsonify({
            "error": "Please select an audio file"
        }), 400

    safe_name = secure_filename(file.filename)

    if "." not in safe_name:
        return jsonify({
            "error": "Invalid audio file type"
        }), 400

    extension = safe_name.rsplit(".", 1)[1].lower()

    allowed_audio = {"wav", "flac", "aiff", "aif"}

    if extension not in allowed_audio:
        return jsonify({
            "error": "Only WAV, FLAC and AIFF audio files are supported"
        }), 400

    # Validate language
    language = request.form.get(
        "language",
        "english"
    ).strip().lower()

    if language not in {"english", "kannada", "hindi"}:
        return jsonify({
            "error": "Unsupported audio language"
        }), 400

    if not AUDIO_PROCESSING_AVAILABLE:
        return jsonify({
            "error": "Audio processing is currently unavailable. "
                     "Required AI dependencies are missing."
        }), 503

    # Save audio temporarily
    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    file_path = os.path.join(UPLOAD_FOLDER, stored_name)

    file.save(file_path)

    try:

        # Step 1: Convert speech into text
        voice_result = process_audio(
            file_path,
            language
        )

        extracted_text = voice_result["extracted_text"]

        if not extracted_text or not extracted_text.strip():
            raise ValueError(
                "No speech could be recognized"
            )

        if (
            language in {"kannada", "hindi"}
            and not TRANSLATION_AVAILABLE
        ):
            return jsonify({
                "error": "Voice translation is currently unavailable. "
                         "Please use English or install the required AI dependencies."
            }), 503

        # Step 2: Translate into English
        if language == "english":
            english_text = extracted_text

        elif language == "kannada":
            english_text = translate_to_english(
                extracted_text,
                "kn-IN"
            )

        else:
            english_text = translate_to_english(
                extracted_text,
                "hi-IN"
            )

        if not english_text:
            raise ValueError(
                "Voice translation failed"
            )

        # Step 3: Extract medical information
        medical_info = extract_medical_info(english_text)

        # Step 4: Generate summary draft
        summary = generate_medical_summary(medical_info)

        return jsonify({
            "message": "Voice processed successfully",
            "patient_id": patient_id,
            "language": language,
            "extracted_text": extracted_text,
            "english_text": english_text,
            "medical_info": medical_info,
            "summary": summary,
            "review_status": "Pending doctor review"
        }), 200

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except RuntimeError as error:

        app.logger.exception(
            "Voice recognition service failed"
        )

        return jsonify({
            "error": str(error)
        }), 503

    except Exception:

        app.logger.exception(
            "Voice processing failed"
        )

        return jsonify({
            "error": "Unable to process audio file"
        }), 500

    finally:

        if os.path.exists(file_path):
            os.remove(file_path)


# ======================================
# DOCTOR LOGIN API
# ======================================

@app.route("/api/doctor/login", methods=["POST"])
def doctor_login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Email and password are required"
        }), 400

    if (
        email != DOCTOR_EMAIL
        or not check_password_hash(
            DOCTOR_PASSWORD_HASH,
            password
        )
    ):
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    # Clear any previous patient session
    session.pop("patient_id", None)
    session.pop("patient_name", None)

    session["doctor_email"] = email

    return jsonify({
        "message": "Doctor login successful",
        "doctor": {
            "name": "Demo Doctor",
            "email": email
        }
    }), 200


# ======================================
# DOCTOR LOGOUT API
# ======================================

@app.route("/api/doctor/logout", methods=["POST"])
@doctor_required
def doctor_logout():

    session.pop("doctor_email", None)

    return jsonify({
        "message": "Doctor logged out successfully"
    }), 200


# ======================================
# HELP AND SUPPORT API
# ======================================

@app.route("/api/support-requests", methods=["POST"])
def submit_support_request():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    category = data.get("category", "").strip()
    message = data.get("message", "").strip()

    # Validate required fields
    if not name or not email or not category or not message:
        return jsonify({
            "error": "All fields are required."
        }), 400

    # Validate email
    if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email):
        return jsonify({
            "error": "Please enter a valid email address."
        }), 400

    # Validate field lengths
    if len(name) > 100 or len(email) > 150:
        return jsonify({
            "error": "Name or email is too long."
        }), 400

    if len(category) > 100 or len(message) > 2000:
        return jsonify({
            "error": "Category or message is too long."
        }), 400

    try:
        request_id = database.add_support_request(
            name,
            email,
            category,
            message
        )

        return jsonify({
            "message": "Support request submitted successfully.",
            "request_id": request_id
        }), 201

    except Exception:
        app.logger.exception("Failed to save support request")

        return jsonify({
            "error": "Unable to submit your request. Please try again."
        }), 500

# ======================================
# RUN FLASK APPLICATION
# ======================================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)