
window.addEventListener("beforeunload", function () {
    console.log("MEDIKIOSK: PAGE RELOAD DETECTED");
});

console.log("MEDIKIOSK: Assistant script loaded");

const chatMessages = document.getElementById("chatMessages");
const userInput = document.getElementById("userInput");
const sendButton = document.getElementById("sendButton");

const inputArea = document.getElementById("inputArea");
const languageSelect = document.getElementById("languageSelect");

const progressBar = document.getElementById("progressBar");
const progressText = document.getElementById("progressText");
const progressPercent = document.getElementById("progressPercent");

const reviewSection = document.getElementById("reviewSection");
const reviewContent = document.getElementById("reviewContent");

const editButton = document.getElementById("editButton");
const confirmButton = document.getElementById("confirmButton");

const successSection = document.getElementById("successSection");

// ======================================
// QUESTIONS
// ======================================

const questions = {
    en: [
        "What symptoms are you currently experiencing? Please describe them.",
        "When did these symptoms start?",
        "How would you describe the severity of your symptoms? (Mild, Moderate or Severe)",
        "Do you have any existing medical conditions? If yes, please mention them. Otherwise type No.",
        "Are you currently taking any medicines? If yes, mention their names. Otherwise type No.",
        "Do you have any known allergies? If yes, mention them. Otherwise type No."
    ],

    kn: [
        "ನೀವು ಪ್ರಸ್ತುತ ಯಾವ ಆರೋಗ್ಯ ಸಮಸ್ಯೆಗಳನ್ನು ಅನುಭವಿಸುತ್ತಿದ್ದೀರಿ? ವಿವರಿಸಿ.",
        "ಈ ಲಕ್ಷಣಗಳು ಯಾವಾಗ ಪ್ರಾರಂಭವಾದವು?",
        "ನಿಮ್ಮ ಲಕ್ಷಣಗಳ ತೀವ್ರತೆ ಹೇಗಿದೆ? (ಕಡಿಮೆ, ಮಧ್ಯಮ ಅಥವಾ ಹೆಚ್ಚು)",
        "ನಿಮಗೆ ಈಗಾಗಲೇ ಯಾವುದಾದರೂ ಕಾಯಿಲೆಗಳಿವೆಯೇ? ಇದ್ದರೆ ವಿವರಿಸಿ. ಇಲ್ಲದಿದ್ದರೆ No ಎಂದು ಬರೆಯಿರಿ.",
        "ನೀವು ಪ್ರಸ್ತುತ ಯಾವುದಾದರೂ ಔಷಧಿಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳುತ್ತಿದ್ದೀರಾ? ಇದ್ದರೆ ಹೆಸರುಗಳನ್ನು ಬರೆಯಿರಿ. ಇಲ್ಲದಿದ್ದರೆ No ಎಂದು ಬರೆಯಿರಿ.",
        "ನಿಮಗೆ ಯಾವುದಾದರೂ ಅಲರ್ಜಿ ಇದೆಯೇ? ಇದ್ದರೆ ವಿವರಿಸಿ. ಇಲ್ಲದಿದ್ದರೆ No ಎಂದು ಬರೆಯಿರಿ."
    ],

    hi: [
        "आपको अभी कौन से लक्षण महसूस हो रहे हैं? कृपया बताएं।",
        "ये लक्षण कब शुरू हुए?",
        "आपके लक्षण कितने गंभीर हैं? (हल्के, मध्यम या गंभीर)",
        "क्या आपको पहले से कोई बीमारी है? यदि हाँ, तो बताएं। नहीं है तो No लिखें।",
        "क्या आप अभी कोई दवा ले रहे हैं? यदि हाँ, तो दवा का नाम बताएं। नहीं है तो No लिखें।",
        "क्या आपको कोई एलर्जी है? यदि हाँ, तो बताएं। नहीं है तो No लिखें।"
    ]
};

// ======================================
// LABELS
// ======================================

const labels = {
    en: [
        "Current Symptoms",
        "Symptom Duration",
        "Symptom Severity",
        "Existing Medical Conditions",
        "Current Medications",
        "Known Allergies"
    ],

    kn: [
        "ಪ್ರಸ್ತುತ ಲಕ್ಷಣಗಳು",
        "ಲಕ್ಷಣಗಳ ಅವಧಿ",
        "ಲಕ್ಷಣಗಳ ತೀವ್ರತೆ",
        "ಹಿಂದಿನ ಕಾಯಿಲೆಗಳು",
        "ಪ್ರಸ್ತುತ ಔಷಧಿಗಳು",
        "ತಿಳಿದಿರುವ ಅಲರ್ಜಿಗಳು"
    ],

    hi: [
        "वर्तमान लक्षण",
        "लक्षणों की अवधि",
        "लक्षणों की गंभीरता",
        "पहले से मौजूद बीमारियाँ",
        "वर्तमान दवाइयाँ",
        "ज्ञात एलर्जी"
    ]
};

// ======================================
// LANGUAGE TRANSLATIONS
// ======================================

const translations = {
    en: {
        placeholder: "Type your answer here...",
        send: "Send →",
        question: "Question",
        of: "of",
        assistant: "Health Assistant",
        user: "You"
    },

    kn: {
        placeholder: "ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಇಲ್ಲಿ ಬರೆಯಿರಿ...",
        send: "ಕಳುಹಿಸಿ →",
        question: "ಪ್ರಶ್ನೆ",
        of: "ರಲ್ಲಿ",
        assistant: "ಆರೋಗ್ಯ ಸಹಾಯಕ",
        user: "ನೀವು"
    },

    hi: {
        placeholder: "अपना उत्तर यहाँ लिखें...",
        send: "भेजें →",
        question: "प्रश्न",
        of: "में से",
        assistant: "स्वास्थ्य सहायक",
        user: "आप"
    }
};

let currentQuestion = 0;
let answers = ["", "", "", "", "", ""];
let conversationFinished = false;

// ======================================
// ADD MESSAGE TO CHAT
// ======================================

function addMessage(text, sender) {

    const message = document.createElement("div");

    message.className = "message " +
        (sender === "user" ? "user-message" : "bot-message");

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = sender === "user" ? "P" : "✚";

    const content = document.createElement("div");
    content.className = "message-content";

    const paragraph = document.createElement("p");
    paragraph.textContent = text;

    const time = document.createElement("span");
    time.className = "message-time";

    const language = languageSelect.value;

    time.textContent = sender === "user"
        ? translations[language].user
        : translations[language].assistant;

    content.appendChild(paragraph);
    content.appendChild(time);

    message.appendChild(avatar);
    message.appendChild(content);

    chatMessages.appendChild(message);

    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ======================================
// TEXT TO SPEECH
// ======================================

let currentKannadaAudio = null;
let currentKannadaAudioUrl = null;

function stopSpeech() {

    window.speechSynthesis.cancel();

    if (currentKannadaAudio) {
        currentKannadaAudio.pause();
        currentKannadaAudio = null;
    }

    if (currentKannadaAudioUrl) {
        URL.revokeObjectURL(currentKannadaAudioUrl);
        currentKannadaAudioUrl = null;
    }
}

async function speakText(text) {

    stopSpeech();

    // Capture language before starting speech.
    const language = languageSelect.value;

    // Kannada uses Edge TTS.
    if (language === "kn") {

        try {

            const response = await fetch(
                "http://127.0.0.1:5000/api/tts",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    credentials: "include",

                    body: JSON.stringify({
                        text: text,
                        language: "kn"
                    })
                }
            );

            if (!response.ok) {
                throw new Error("Kannada speech generation failed.");
            }

            // Do not play outdated audio if the user changed language.
            if (languageSelect.value !== "kn") {
                return;
            }

            const audioBlob = await response.blob();

            currentKannadaAudioUrl =
                URL.createObjectURL(audioBlob);

            currentKannadaAudio =
                new Audio(currentKannadaAudioUrl);

            currentKannadaAudio.onended = function () {
                stopSpeech();
            };

            await currentKannadaAudio.play();

        } catch (error) {

            console.error("Kannada TTS error:", error);

        }

        return;
    }

    // English and Hindi use browser speech.
    const languageCodes = {
        en: "en-IN",
        hi: "hi-IN"
    };

    const speech = new SpeechSynthesisUtterance(text);

    speech.lang = languageCodes[language] || "en-IN";
    speech.rate = 0.85;
    speech.pitch = 1;

    const voices = window.speechSynthesis.getVoices();

    const selectedVoice = voices.find(voice =>
        voice.lang.toLowerCase().startsWith(language)
    );

    if (selectedVoice) {
        speech.voice = selectedVoice;
    }

    speech.onerror = function (event) {
        console.log("Speech error:", event.error);
    };

    window.speechSynthesis.speak(speech);
}

// ======================================
// SHOW CURRENT QUESTION
// ======================================

function askQuestion() {

    const language = languageSelect.value;

    if (currentQuestion < questions[language].length) {

        const question = questions[language][currentQuestion];

        addMessage(question, "bot");

        // Read question in the selected language.
        speakText(question);

        updateProgress();

        userInput.focus();
    }
}

// ======================================
// UPDATE PROGRESS
// ======================================

function updateProgress() {

    const total = questions.en.length;

    const percentage = Math.round(
        (currentQuestion / total) * 100
    );

    progressBar.style.width = percentage + "%";

    progressText.textContent =
        translations[languageSelect.value].question +
        " " + Math.min(currentQuestion + 1, total) +
        " " + translations[languageSelect.value].of +
        " " + total;

    progressPercent.textContent = percentage + "%";
}

// ======================================
// SEND ANSWER
// ======================================

function sendAnswer() {

    if (conversationFinished) return;

    const answer = userInput.value.trim();

    if (answer === "") {

        alert("Please enter your answer before sending.");

        userInput.focus();

        return;
    }

    if (currentQuestion >= questions.en.length) return;

    addMessage(answer, "user");

    answers[currentQuestion] = answer;

    userInput.value = "";

    currentQuestion++;

    if (currentQuestion < questions.en.length) {

        setTimeout(() => {
            askQuestion();
        }, 400);

    } else {

        setTimeout(() => {

            addMessage(
                "Thank you! We have collected your answers. Please review them before confirming.",
                "bot"
            );

            updateProgress();

            showReview();

        }, 400);
    }
}

// ======================================
// DISPLAY REVIEW
// ======================================

function showReview() {

    inputArea.hidden = true;

    reviewSection.hidden = false;

    reviewContent.replaceChildren();

    const language = languageSelect.value;

    answers.forEach((answer, index) => {

        const item = document.createElement("div");

        item.className = "review-item";

        const title = document.createElement("strong");

        title.textContent = labels[language][index];

        const value = document.createElement("p");

        value.textContent = answer;

        item.appendChild(title);

        item.appendChild(value);

        reviewContent.appendChild(item);
    });

    reviewSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}

// ======================================
// EDIT ANSWERS
// ======================================

editButton.addEventListener("click", function () {

    reviewSection.hidden = true;

    inputArea.hidden = false;

    chatMessages.replaceChildren();

    addMessage(
        "Let's review your answers again. You can update each answer.",
        "bot"
    );

    currentQuestion = 0;

    conversationFinished = false;

    updateProgress();

    askQuestion();
});

// ======================================
// CONFIRM ANSWERS AND SAVE TO BACKEND
// ======================================

confirmButton.addEventListener("click", async function () {

    const patientId = sessionStorage.getItem("patient_id");

    const assistantError =
        document.getElementById("assistantError");

    assistantError.textContent = "";

    if (!patientId) {

        assistantError.textContent =
            "Patient ID not found. Please register the patient first.";

        return;
    }

    const language = languageSelect.value;

    // Save the selected language.
    sessionStorage.setItem("assistant_language", language);

    const historyText = answers.map((answer, index) => {

        return `${labels[language][index]}: ${answer}`;

    }).join("\n");

    confirmButton.disabled = true;

    const originalText = confirmButton.textContent;

    confirmButton.textContent = "Saving...";

    try {

        const response = await apiPost(
            `/api/patients/${encodeURIComponent(patientId)}/history`,
            {
                history_text: historyText
            }
        );

        if (response.history_id) {

            sessionStorage.setItem(
                "history_id",
                response.history_id
            );
        }

        // Mark conversation as completed.
        conversationFinished = true;

        sessionStorage.setItem(
            "assistant_submission_success",
            "true"
        );

        // Hide review and display success section.
        reviewSection.hidden = true;

        successSection.hidden = false;

        successSection.style.display = "block";

        // Hide previous conversation interface.
        chatMessages.hidden = true;

        inputArea.hidden = true;

        document.querySelector(".chat-footer").hidden = true;

        document.querySelector(".language-area").hidden = true;

        document.querySelector(".progress-area").hidden = true;

        // Update progress.
        progressBar.style.width = "100%";

        progressPercent.textContent = "100%";

        successSection.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });

    } catch (error) {

        assistantError.textContent =
            error.message ||
            "Unable to save your answers. Please try again.";

    } finally {

        confirmButton.disabled = false;

        confirmButton.textContent = originalText;
    }
});

// ======================================
// SEND BUTTON
// ======================================

sendButton.addEventListener("click", sendAnswer);

// ======================================
// ENTER KEY SENDS ANSWER
// ======================================

userInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendAnswer();
    }
});

// ======================================
// LANGUAGE SELECTION
// ======================================

languageSelect.addEventListener("change", function () {

    stopSpeech();

    const language = languageSelect.value;

    // IMPORTANT: Save language immediately.
    // This keeps the selection when the page is reopened.
    sessionStorage.setItem("assistant_language", language);

    userInput.placeholder =
        translations[language].placeholder;

    sendButton.textContent =
        translations[language].send;

    if (
        !conversationFinished &&
        currentQuestion < questions.en.length
    ) {

        const lastBotMessage = chatMessages.querySelector(
            ".bot-message:last-of-type .message-content p"
        );

        if (lastBotMessage) {

            lastBotMessage.textContent =
                questions[language][currentQuestion];

            speakText(questions[language][currentQuestion]);
        }
    }

    if (reviewSection.hidden === false) {
        showReview();
    }

    updateProgress();
});

// ======================================
// INITIAL SETUP
// ======================================

// Restore previously selected language.
const savedLanguage =
    sessionStorage.getItem("assistant_language");

if (savedLanguage && questions[savedLanguage]) {

    languageSelect.value = savedLanguage;
}

// Make sure the selected language is valid.
if (!questions[languageSelect.value]) {

    languageSelect.value = "en";
}

const initialLanguage = languageSelect.value;

userInput.placeholder =
    translations[initialLanguage].placeholder;

sendButton.textContent =
    translations[initialLanguage].send;

// ======================================
// CHECK PREVIOUS SUBMISSION
// ======================================

if (
    sessionStorage.getItem("assistant_submission_success") === "true"
) {

    conversationFinished = true;

    reviewSection.hidden = true;

    successSection.hidden = false;

    successSection.style.display = "block";

    chatMessages.hidden = true;

    inputArea.hidden = true;

    document.querySelector(".chat-footer").hidden = true;

    document.querySelector(".language-area").hidden = true;

    document.querySelector(".progress-area").hidden = true;

    progressBar.style.width = "100%";

    progressPercent.textContent = "100%";

} else {

    updateProgress();

    askQuestion();
}

// ======================================
// MEDIKIOSK - VOICE INPUT
// ======================================

const micButton = document.getElementById("micButton");

const voiceStatus = document.getElementById("voiceStatus");

const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

let recognition = null;

let isListening = false;

if (!SpeechRecognition) {

    micButton.disabled = true;

    voiceStatus.textContent =
        "Voice input is not supported in this browser. Please use Chrome or Edge.";

} else {

    recognition = new SpeechRecognition();

    recognition.continuous = false;

    recognition.interimResults = false;

    micButton.addEventListener("click", function () {

        if (isListening) {

            recognition.stop();

            return;
        }

        const selectedLanguage =
            document.getElementById("languageSelect").value;

        const languageCodes = {
            en: "en-IN",
            kn: "kn-IN",
            hi: "hi-IN"
        };

        recognition.lang =
            languageCodes[selectedLanguage] || "en-IN";

        try {

            recognition.start();

            isListening = true;

            micButton.textContent = "⏹️";

            voiceStatus.textContent = "Listening... Speak now.";

        } catch (error) {

            voiceStatus.textContent =
                "Could not start voice input. Please try again.";
        }
    });

    recognition.onresult = function (event) {

        const spokenText = event.results[0][0].transcript;

        userInput.value = userInput.value
            ? userInput.value + " " + spokenText
            : spokenText;

        voiceStatus.textContent =
            "Voice input added. You can edit it before sending.";
    };

    recognition.onerror = function (event) {

        const messages = {
            "not-allowed": "Please allow microphone access in your browser.",
            "no-speech": "No speech detected. Please try again.",
            "network": "Voice recognition needs a working internet connection."
        };

        voiceStatus.textContent =
            messages[event.error] ||
            "Voice input failed. Please try again.";
    };

    recognition.onend = function () {

        isListening = false;

        micButton.textContent = "🎤";
    };
}
