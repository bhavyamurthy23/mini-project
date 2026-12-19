
// ======================================
// MEDIKIOSK PATIENT REGISTRATION
// BACKEND API INTEGRATION
// ======================================
console.log("REGISTER.JS IS RUNNING");
const registrationForm = document.getElementById("registrationForm");

const fullName = document.getElementById("fullName");
const dob = document.getElementById("dob");
const age = document.getElementById("age");
const mobile = document.getElementById("mobile");
const consent = document.getElementById("consent");

const password = document.getElementById("password");
const confirmPassword = document.getElementById("confirmPassword");

const successMessage = document.getElementById("successMessage");
const successText = document.getElementById("successText");
const registrationError = document.getElementById("registrationError");

const submitButton = registrationForm.querySelector(
    'button[type="submit"]'
);

// ======================================
// 1. PREVENT FUTURE DATE OF BIRTH
// ======================================

const today = new Date();

const localToday = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0")
].join("-");

dob.max = localToday;

// ======================================
// 2. AUTOMATIC AGE CALCULATION
// ======================================

dob.addEventListener("change", function () {

    age.value = "";

    const birthDate = new Date(dob.value + "T00:00:00");

    if (!dob.value || dob.value > localToday) {
        document.getElementById("dobError").textContent =
            "Please select a valid date of birth.";
        return;
    }

    const currentDate = new Date();

    let calculatedAge =
        currentDate.getFullYear() - birthDate.getFullYear();

    const monthDifference =
        currentDate.getMonth() - birthDate.getMonth();

    if (
        monthDifference < 0 ||
        (monthDifference === 0 &&
            currentDate.getDate() < birthDate.getDate())
    ) {
        calculatedAge--;
    }

    age.value = calculatedAge + " years";

    document.getElementById("dobError").textContent = "";
});

// ======================================
// 3. MOBILE NUMBER INPUT
// ======================================

mobile.addEventListener("input", function () {

    mobile.value = mobile.value.replace(/\D/g, "").slice(0, 10);

    document.getElementById("mobileError").textContent = "";
});

// ======================================
// 4. PASSWORD INPUT VALIDATION
// ======================================

password.addEventListener("input", function () {
    document.getElementById("passwordError").textContent = "";
    document.getElementById("confirmPasswordError").textContent = "";
});

confirmPassword.addEventListener("input", function () {
    document.getElementById("confirmPasswordError").textContent = "";
});

// ======================================
// 5. REGISTRATION FORM SUBMISSION
// ======================================

registrationForm.addEventListener("submit", async function (event) {

    event.preventDefault();
    console.log("FORM SUBMISSION STARTED");

    window.addEventListener("beforeunload", function () {
        console.log("REGISTRATION PAGE IS RELOADING");
    });

    // Clear previous errors

    document.getElementById("nameError").textContent = "";
    document.getElementById("dobError").textContent = "";
    document.getElementById("mobileError").textContent = "";
    document.getElementById("consentError").textContent = "";
    document.getElementById("passwordError").textContent = "";
    document.getElementById("confirmPasswordError").textContent = "";

    registrationError.textContent = "";

    let isValid = true;

    // Validate name

    const namePattern = /^[\p{L}][\p{L}\p{M} .'-]*$/u;

    if (
        fullName.value.trim().length < 2 ||
        !namePattern.test(fullName.value.trim())
    ) {
        document.getElementById("nameError").textContent =
            "Please enter a valid full name.";

        isValid = false;
    }

    // Validate date of birth

    if (!dob.value || dob.value > localToday) {
        document.getElementById("dobError").textContent =
            "Please select a valid date of birth.";

        isValid = false;
    }

    // Validate mobile number

    const mobilePattern = /^[6-9][0-9]{9}$/;

    if (!mobilePattern.test(mobile.value)) {
        document.getElementById("mobileError").textContent =
            "Enter a valid 10-digit Indian mobile number.";

        isValid = false;
    }

    // Validate password

    if (password.value.length < 8) {
        document.getElementById("passwordError").textContent =
            "Password must contain at least 8 characters.";

        isValid = false;
    }

    // Validate confirm password

    if (password.value !== confirmPassword.value) {
        document.getElementById("confirmPasswordError").textContent =
            "Passwords do not match.";

        isValid = false;
    }

    // Validate required fields

    if (!registrationForm.checkValidity()) {
        registrationForm.reportValidity();
        isValid = false;
    }

    // Validate consent

    if (!consent.checked) {
        document.getElementById("consentError").textContent =
            "Please provide your consent before continuing.";

        isValid = false;
    }

    if (!isValid) {
        return;
    }

    // ======================================
    // 6. PREPARE BACKEND DATA
    // ======================================

    const patientData = {
        name: fullName.value.trim(),
        dob: dob.value,
        gender: document.getElementById("gender").value,
        phone: mobile.value.trim(),
        email: document.getElementById("email").value.trim(),
        language: document.getElementById("language").value,
        address: document.getElementById("address").value.trim(),
        consent: consent.checked,
        password: password.value
    };

    // ======================================
    // 7. SEND DATA TO FLASK BACKEND
    // ======================================

    submitButton.disabled = true;
    submitButton.textContent = "Registering...";

    try {

        const response = await apiPost(
            "/api/patients",
            patientData
        );

        if (!response || !response.patient_id) {
            throw new Error(
                "Registration response is incomplete. Please try again."
            );
        }

       // Registration successful
        console.log("Patient registered successfully.");

        // Clear password fields
        password.value = "";
        confirmPassword.value = "";

        // Redirect to patient login
        window.location.replace(
            "/mini-project/frontend/patient-login.html"
        );

        return;
        
    } catch (error) {

        console.error("Registration error:", error);

        registrationError.textContent = error.message;

    } finally {

    if (!successMessage.hidden) {
        submitButton.disabled = true;
    } else {
        submitButton.disabled = false;
        submitButton.innerHTML =
            'Create Patient Profile <span>→</span>';
    }

}

});

// ======================================
// SHOW / HIDE PASSWORD
// ======================================

function setupPasswordToggle(inputId, buttonId) {
    const passwordInput = document.getElementById(inputId);
    const toggleButton = document.getElementById(buttonId);

    if (!passwordInput || !toggleButton) return;

    toggleButton.addEventListener("click", function () {
        const isHidden = passwordInput.type === "password";

        passwordInput.type = isHidden ? "text" : "password";
        toggleButton.textContent = isHidden ? "Hide" : "Show";
    });
}

setupPasswordToggle("password", "togglePassword");
setupPasswordToggle("confirmPassword", "toggleConfirmPassword");
