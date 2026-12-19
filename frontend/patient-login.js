
// ======================================
// MEDIKIOSK PATIENT LOGIN
// ======================================

const loginForm = document.getElementById("patientLoginForm");
const mobile = document.getElementById("phone");
const password = document.getElementById("password");
const loginError = document.getElementById("loginError");
const loginButton = document.getElementById("loginButton");

// ======================================
// 1. MOBILE NUMBER INPUT
// ======================================

mobile.addEventListener("input", function () {
    mobile.value = mobile.value.replace(/\D/g, "").slice(0, 10);
    loginError.textContent = "";
});

// ======================================
// 2. LOGIN FORM SUBMISSION
// ======================================

loginForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    loginError.textContent = "";

    const phone = mobile.value.trim();
    const patientPassword = password.value;

    if (!/^[6-9][0-9]{9}$/.test(phone)) {
        loginError.textContent =
            "Enter a valid 10-digit mobile number.";
        return;
    }

    if (!patientPassword) {
        loginError.textContent = "Please enter your password.";
        return;
    }

    loginButton.disabled = true;
    loginButton.textContent = "Logging in...";

    try {

        const response = await apiPost(
            "/api/patient/login",
            {
                phone: phone,
                password: patientPassword
            }
        );

        if (!response || !response.patient_id) {
            throw new Error("Login response is incomplete.");
        }

        // Store patient ID and name for frontend navigation.
        // Authentication is maintained by the Flask session cookie.

        // Clear old doctor session data
        sessionStorage.removeItem("doctor_email");
        sessionStorage.removeItem("selected_patient_id");

        // Store new patient details
        sessionStorage.setItem("patient_id", response.patient_id);
        sessionStorage.setItem("patient_name", response.name);

        window.location.href = "dashboard.html";

    } catch (error) {

        console.error("Patient login error:", error);

        loginError.textContent = error.message;

    } finally {

        loginButton.disabled = false;
        loginButton.innerHTML = 'Login <span>→</span>';

    }

});

const passwordInput = document.getElementById("password");
const togglePassword = document.getElementById("togglePassword");

togglePassword.addEventListener("click", function () {
    const isHidden = passwordInput.type === "password";

    passwordInput.type = isHidden ? "text" : "password";
    togglePassword.textContent = isHidden ? "Hide" : "Show";
});
