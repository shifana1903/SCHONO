/* ==========================================================================
   SCHONO – Student Details Multi-Step Form & Certificate Verification
   ========================================================================== */

(function () {
  "use strict";

  const TOTAL_STEPS = 5;
  const ALLOWED_EXTENSIONS = ["pdf", "jpg", "jpeg", "png"];
  const MAX_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB
  const DOC_KEYS = ["income", "community", "academic", "other"];
  const SERVER_DOC_STATUSES = {};
  const SERVER_DOC_LABELS = {};

  document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("studentDetailsForm");
    if (!form) return;

    const params = new URLSearchParams(window.location.search);
    let currentStep = Math.min(TOTAL_STEPS, Math.max(1, Number(params.get("step")) || 1));

    const prevBtn = document.getElementById("prevStepBtn");
    const nextBtn = document.getElementById("nextStepBtn");
    const finishBtn = document.getElementById("finishDetailsBtn");
    const progressLabel = document.getElementById("stepProgressLabel");
    const docGrid = document.getElementById("docUploadGrid");
    const summaryBar = document.getElementById("verificationSummaryBar");
    const summaryIcon = document.getElementById("verificationSummaryIcon");
    const summaryText = document.getElementById("verificationSummaryText");

    docGrid.querySelectorAll("[data-doc-key]").forEach(function (card) {
      const key = card.getAttribute("data-doc-key");
      const badge = card.querySelector(".schono-badge");
      SERVER_DOC_LABELS[key] = card.querySelector(".fw-bold") ? card.querySelector(".fw-bold").textContent.trim() : key;
      SERVER_DOC_STATUSES[key] = badge ? badge.textContent.trim() : "";
    });

    function serverDocStatus(key) {
      const text = (SERVER_DOC_STATUSES[key] || "").toLowerCase();
      if (text.indexOf("approved") >= 0) return "valid";
      if (text.indexOf("rejected") >= 0) return "invalid";
      if (text.indexOf("pending") >= 0 || text.indexOf("upload") >= 0) return "pending";
      return "pending";
    }

    /* ---- Pre-populate form fields from localStorage demo profile ---- */
    const fieldMap = {
      sdFullName: "fullName",
      sdDob: "dob",
      sdGender: "gender",
      sdEmail: "email",
      sdMobile: "mobile",
      sdAddress: "address",
      sdDistrict: "district",
      sdState: "state",
      sdPinCode: "pinCode",
      sdInstitution: "institution",
      sdCollegeType: "collegeType",
      sdEducationLevel: "educationLevel",
      sdCourse: "course",
      sdDepartment: "department",
      sdAcademicYear: "academicYear",
      sdAdmissionYear: "admissionYear",
      sdPercentage: "percentage",
      sdCgpa: "cgpa",
      sdSchoolBackground: "schoolBackground",
      sdSchoolInfo: "schoolInfo",
      sdAnnualIncome: "annualIncome",
      sdParentOccupation: "parentOccupation",
      sdIncomeCategory: "incomeCategory",
      sdCommunity: "community",
      sdDisability: "disabilityStatus",
      sdOtherInfo: "otherInfo"
    };

    function applySelectedOptions() {
      document.querySelectorAll("select[data-selected]").forEach(function (el) {
        const val = el.getAttribute("data-selected");
        if (val) el.value = val;
      });
    }

    function populateForm() {
      // Server-rendered values take precedence (Phase 3). Only use localStorage draft
      // when the server did not provide a value.
      applySelectedOptions();
      const profile = window.SCHONO.getProfile();
      Object.keys(fieldMap).forEach(function (id) {
        const el = document.getElementById(id);
        const key = fieldMap[id];
        if (el && (el.value === "" || el.value === null) && profile[key] !== undefined && profile[key] !== null && profile[key] !== "") {
          el.value = profile[key];
        }
      });
    }

    function collectProfileFromForm() {
      const data = {};
      Object.keys(fieldMap).forEach(function (id) {
        const el = document.getElementById(id);
        if (el) data[fieldMap[id]] = el.value.trim();
      });
      return data;
    }

    /* ---- Step Navigation & Validation ---- */
    function validateCurrentStep() {
      // Step 5 documents are uploaded via separate server-side forms; do not block profile save.
      if (currentStep === 5) return true;
      const pane = form.querySelector('.form-step-pane[data-step-pane="' + currentStep + '"]');
      if (!pane) return true;
      let valid = true;
      pane.querySelectorAll("input, select, textarea").forEach(function (el) {
        if (!el.checkValidity()) {
          el.classList.add("is-invalid");
          valid = false;
        } else {
          el.classList.remove("is-invalid");
        }
      });
      if (!valid) {
        window.SCHONO.showToast("Please complete all required fields in this step.", "warning");
      }
      return valid;
    }

    function validateAllProfileSteps() {
      let valid = true;
      let firstInvalidStep = null;
      for (let step = 1; step <= 4; step++) {
        const pane = form.querySelector('.form-step-pane[data-step-pane="' + step + '"]');
        if (!pane) continue;
        pane.querySelectorAll("input, select, textarea").forEach(function (el) {
          if (!el.checkValidity()) {
            el.classList.add("is-invalid");
            valid = false;
            if (firstInvalidStep === null) firstInvalidStep = step;
          } else {
            el.classList.remove("is-invalid");
          }
        });
      }
      if (!valid && firstInvalidStep !== null) {
        currentStep = firstInvalidStep;
        updateStepUI();
        window.SCHONO.showToast("Please complete the required profile fields before saving.", "warning");
      }
      return valid;
    }

    function updateStepUI() {
      form.querySelectorAll(".form-step-pane").forEach(function (pane) {
        pane.classList.toggle("active", Number(pane.getAttribute("data-step-pane")) === currentStep);
      });
      document.querySelectorAll(".step-node").forEach(function (node) {
        const stepNum = Number(node.getAttribute("data-step"));
        node.classList.toggle("active", stepNum === currentStep);
        node.classList.toggle("completed", stepNum < currentStep);
      });

      progressLabel.textContent = "Step " + currentStep + " of " + TOTAL_STEPS;
      prevBtn.disabled = currentStep === 1;
      prevBtn.classList.toggle("invisible", currentStep === 1);

      if (currentStep === TOTAL_STEPS) {
        nextBtn.classList.add("d-none");
        finishBtn.classList.remove("d-none");
        updateVerificationSummary();
      } else {
        nextBtn.classList.remove("d-none");
        finishBtn.classList.add("d-none");
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    /* ---- Document Verification Workflow (Phase 4: real server status) ---- */
    function checkRequiredDocsValid() {
      return ["income", "community", "academic"].every(function (k) {
        return serverDocStatus(k) === "valid";
      });
    }

    function updateVerificationSummary() {
      const hasInvalid = DOC_KEYS.some(function (k) { return serverDocStatus(k) === "invalid"; });
      const allReqValid = checkRequiredDocsValid();
      finishBtn.disabled = false; // profile save is allowed; dashboard gate is enforced server-side

      if (hasInvalid) {
        summaryBar.style.background = "var(--schono-danger-bg)";
        summaryBar.style.borderColor = "#E3A0A9";
        summaryIcon.className = "bi bi-exclamation-octagon-fill fs-5 text-danger";
        summaryText.textContent = "One or more required certificates were rejected. Replace the rejected file to return it to Pending review.";
      } else if (allReqValid) {
        summaryBar.style.background = "var(--schono-success-bg)";
        summaryBar.style.borderColor = "#9DD4B8";
        summaryIcon.className = "bi bi-check-circle-fill fs-5 text-success";
        summaryText.textContent = "All required certificates are approved. You can continue to the dashboard.";
      } else {
        summaryBar.style.background = "var(--schono-warning-bg)";
        summaryBar.style.borderColor = "#F0CFA0";
        summaryIcon.className = "bi bi-info-circle-fill fs-5 text-warning";
        summaryText.textContent = "Upload required certificates and wait for admin approval to unlock the dashboard. You can still save your profile now.";
      }
    }

    function renderDocCards() {
      // Phase 4: document cards and statuses are rendered server-side in the existing layout.
      updateVerificationSummary();
    }

    docGrid.addEventListener("change", async function (event) {
      const input = event.target.closest(".js-doc-input");
      if (!input || !input.files || !input.files[0]) return;
      const docKey = input.getAttribute("data-doc-key");
      const uploadUrl = docGrid.getAttribute("data-upload-url");
      const formData = new FormData();
      formData.append("document_type", docKey);
      formData.append("document", input.files[0]);
      const csrfInput = document.querySelector("[name=csrfmiddlewaretoken]");
      if (csrfInput) formData.append("csrfmiddlewaretoken", csrfInput.value);
      try {
        const response = await fetch(uploadUrl, { method: "POST", body: formData, credentials: "same-origin" });
        if (response.redirected) { window.location.href = response.url; return; }
        if (!response.ok) throw new Error("Upload failed.");
        window.location.reload();
      } catch (err) {
        window.SCHONO.showToast("Document upload failed. Please try again.", "error");
      }
    });

    /* ---- Buttons & Stepper Clicks ---- */
    prevBtn.addEventListener("click", function () {
      if (currentStep > 1) {
        window.SCHONO.saveProfile(collectProfileFromForm());
        currentStep -= 1;
        updateStepUI();
      }
    });

    nextBtn.addEventListener("click", function () {
      if (!validateCurrentStep()) return;
      window.SCHONO.saveProfile(collectProfileFromForm());
      if (currentStep < TOTAL_STEPS) {
        currentStep += 1;
        updateStepUI();
      }
    });

    document.querySelectorAll(".step-node").forEach(function (node) {
      node.addEventListener("click", function () {
        const target = Number(node.getAttribute("data-step"));
        if (target < currentStep || validateCurrentStep()) {
          window.SCHONO.saveProfile(collectProfileFromForm());
          currentStep = target;
          updateStepUI();
        }
      });
    });

    form.addEventListener("submit", function (e) {
      // Real Django POST (Phase 3). Validate profile fields client-side; let server persist.
      if (!validateAllProfileSteps()) {
        e.preventDefault();
        return;
      }
      // Keep a local draft copy for convenience (non-authoritative).
      try { window.SCHONO.saveProfile(collectProfileFromForm()); } catch (err) {}
      // Allow normal form submission to Django.
    });

    populateForm();
    renderDocCards();
    updateStepUI();
  });
})();
