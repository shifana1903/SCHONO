/* ==========================================================================
   SCHONO – Student Details Multi-Step Form & Simulated Certificate Verification
   ========================================================================== */

(function () {
  "use strict";

  const TOTAL_STEPS = 5;
  const ALLOWED_EXTENSIONS = ["pdf", "jpg", "jpeg", "png"];
  const MAX_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB
  const DOC_KEYS = ["income", "community", "academic", "other"];

  const previewUrls = {};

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

    let docsState = window.SCHONO.getDocuments();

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
      sdInstitution: "institution",
      sdEducationLevel: "educationLevel",
      sdCourse: "course",
      sdDepartment: "department",
      sdAcademicYear: "academicYear",
      sdPercentage: "percentage",
      sdSchoolInfo: "schoolInfo",
      sdAnnualIncome: "annualIncome",
      sdParentOccupation: "parentOccupation",
      sdIncomeCategory: "incomeCategory",
      sdCommunity: "community",
      sdDisability: "disabilityStatus",
      sdOtherInfo: "otherInfo"
    };

    function populateForm() {
      const profile = window.SCHONO.getProfile();
      Object.keys(fieldMap).forEach(function (id) {
        const el = document.getElementById(id);
        const key = fieldMap[id];
        if (el && profile[key] !== undefined && profile[key] !== null) {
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
      if (currentStep === 5) return checkRequiredDocsValid();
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

    /* ---- Document Verification Workflow ---- */
    function checkRequiredDocsValid() {
      return ["income", "community", "academic"].every(function (k) {
        return docsState[k] && docsState[k].status === "valid";
      });
    }

    function updateVerificationSummary() {
      const hasInvalid = DOC_KEYS.some(function (k) { return docsState[k] && docsState[k].status === "invalid"; });
      const hasVerifying = DOC_KEYS.some(function (k) { return docsState[k] && docsState[k].status === "verifying"; });
      const allReqValid = checkRequiredDocsValid();

      if (hasVerifying) {
        summaryBar.style.background = "var(--schono-accent-soft)";
        summaryBar.style.borderColor = "var(--schono-secondary)";
        summaryIcon.className = "bi bi-hourglass-split fs-5 text-primary-schono";
        summaryText.textContent = "Running simulated verification checks on uploaded certificates...";
        finishBtn.disabled = true;
      } else if (hasInvalid) {
        summaryBar.style.background = "var(--schono-danger-bg)";
        summaryBar.style.borderColor = "#E3A0A9";
        summaryIcon.className = "bi bi-exclamation-octagon-fill fs-5 text-danger";
        summaryText.textContent = "One or more certificates failed simulated validation. Replace invalid files to continue.";
        finishBtn.disabled = true;
      } else if (allReqValid) {
        summaryBar.style.background = "var(--schono-success-bg)";
        summaryBar.style.borderColor = "#9DD4B8";
        summaryIcon.className = "bi bi-check-circle-fill fs-5 text-success";
        summaryText.textContent = "All required certificates passed simulated checks (demo only). You can continue to Dashboard.";
        finishBtn.disabled = false;
      } else {
        summaryBar.style.background = "var(--schono-warning-bg)";
        summaryBar.style.borderColor = "#F0CFA0";
        summaryIcon.className = "bi bi-info-circle-fill fs-5 text-warning";
        summaryText.textContent = "Please upload all 3 required certificates (Income, Community, Academic) to continue.";
        finishBtn.disabled = true;
      }
    }

    function renderDocCards() {
      docGrid.innerHTML = DOC_KEYS.map(function (key) {
        const doc = docsState[key] || { label: key, required: key !== "other", status: "pending", fileName: "", fileSize: "", message: "" };
        const statusClass = doc.status === "valid" ? "status-valid" : doc.status === "invalid" ? "status-invalid" : doc.status === "verifying" ? "status-verifying" : "";
        let badgeHtml = '<span class="schono-badge badge-neutral-soft"><i class="bi bi-cloud-upload"></i> Pending Upload</span>';
        if (doc.status === "valid") badgeHtml = '<span class="schono-badge badge-success-soft"><i class="bi bi-check-circle-fill"></i> Valid (Simulated)</span>';
        if (doc.status === "invalid") badgeHtml = '<span class="schono-badge badge-danger-soft"><i class="bi bi-x-circle-fill"></i> Invalid (Error)</span>';
        if (doc.status === "verifying") badgeHtml = '<span class="schono-badge badge-primary-soft"><i class="bi bi-arrow-repeat"></i> Verifying...</span>';

        const previewThumb = previewUrls[key] && doc.isImage
          ? '<img src="' + previewUrls[key] + '" alt="' + window.SCHONO.escapeHtml(doc.fileName) + '">'
          : '<i class="bi ' + (doc.status === "invalid" ? "bi-file-earmark-x" : "bi-file-earmark-pdf") + '"></i>';

        return (
          '<div class="col-md-6">' +
            '<div class="doc-upload-card ' + statusClass + '" data-doc-key="' + key + '">' +
              '<div class="d-flex align-items-start justify-content-between gap-2 mb-2">' +
                '<div>' +
                  '<div class="fw-bold small">' + window.SCHONO.escapeHtml(doc.label) + (doc.required ? ' <span class="text-danger">*</span>' : ' <span class="text-muted-schono fw-normal">(Optional)</span>') + '</div>' +
                  '<div class="text-muted-schono" style="font-size:0.75rem;">PDF, JPG, or PNG &bull; Max 5 MB</div>' +
                '</div>' +
                badgeHtml +
              '</div>' +
              '<div class="mt-2">' +
                '<input type="file" class="form-control form-control-sm js-doc-input" data-doc-key="' + key + '" accept=".pdf,.jpg,.jpeg,.png" aria-label="Upload ' + window.SCHONO.escapeHtml(doc.label) + '">' +
              '</div>' +
              (doc.fileName
                ? '<div class="doc-preview-box">' +
                    '<div class="doc-preview-thumb">' + previewThumb + '</div>' +
                    '<div class="doc-file-meta">' +
                      '<div class="doc-file-name" title="' + window.SCHONO.escapeHtml(doc.fileName) + '">' + window.SCHONO.escapeHtml(doc.fileName) + '</div>' +
                      '<div class="doc-file-size">' + window.SCHONO.escapeHtml(doc.fileSize || "Demo file") + '</div>' +
                    '</div>' +
                    '<button type="button" class="btn btn-schono-ghost btn-sm py-1 px-2 js-preview-doc" data-doc-key="' + key + '" title="Preview document"><i class="bi bi-eye"></i></button>' +
                  '</div>'
                : '') +
              (doc.message
                ? '<div class="mt-2 small ' + (doc.status === "invalid" ? "text-danger fw-medium" : doc.status === "valid" ? "text-success" : "text-muted-schono") + '" style="font-size:0.78rem;">' + window.SCHONO.escapeHtml(doc.message) + '</div>'
                : '') +
            '</div>' +
          '</div>'
        );
      }).join("");
      updateVerificationSummary();
    }

    function simulateVerifyFile(key, file) {
      const name = file.name || "document";
      const ext = name.includes(".") ? name.split(".").pop().toLowerCase() : "";
      const sizeKb = Math.max(1, Math.round(file.size / 1024));
      const sizeLabel = sizeKb >= 1024 ? (sizeKb / 1024).toFixed(2) + " MB" : sizeKb + " KB";
      const isImage = ["jpg", "jpeg", "png"].includes(ext);

      if (previewUrls[key]) {
        URL.revokeObjectURL(previewUrls[key]);
        delete previewUrls[key];
      }
      if (isImage || ext === "pdf") {
        try {
          previewUrls[key] = URL.createObjectURL(file);
        } catch (err) {
          // Ignore object URL error
        }
      }

      docsState[key] = Object.assign({}, docsState[key], {
        fileName: name,
        fileSize: sizeLabel,
        isImage: isImage,
        ext: ext,
        status: "verifying",
        message: "Running simulated format and readability check...",
        updatedAt: new Date().toISOString().slice(0, 10)
      });
      renderDocCards();

      setTimeout(function () {
        const lowerName = name.toLowerCase();
        let errorMsg = "";
        if (!ALLOWED_EXTENSIONS.includes(ext)) {
          errorMsg = "Unsupported format (." + (ext || "unknown") + "). Please upload PDF, JPG, or PNG.";
        } else if (file.size > MAX_SIZE_BYTES) {
          errorMsg = "File size (" + sizeLabel + ") exceeds the 5 MB limit.";
        } else if (/invalid|fake|corrupt|error|test_fail/.test(lowerName)) {
          errorMsg = "Simulated check failed: certificate flagged as unreadable/invalid. Upload a valid file to continue.";
        }

        if (errorMsg) {
          docsState[key].status = "invalid";
          docsState[key].message = errorMsg;
          window.SCHONO.showToast(docsState[key].label + " failed simulated verification.", "error");
        } else {
          docsState[key].status = "valid";
          docsState[key].message = "Simulated check passed: format valid and size within limit (demo only).";
          window.SCHONO.showToast(docsState[key].label + " passed simulated check.", "success");
        }
        window.SCHONO.saveDocuments(docsState);
        renderDocCards();
      }, 650);
    }

    docGrid.addEventListener("change", function (event) {
      const input = event.target.closest(".js-doc-input");
      if (!input || !input.files || !input.files[0]) return;
      const key = input.getAttribute("data-doc-key");
      simulateVerifyFile(key, input.files[0]);
    });

    docGrid.addEventListener("click", function (event) {
      const btn = event.target.closest(".js-preview-doc");
      if (!btn) return;
      const key = btn.getAttribute("data-doc-key");
      const doc = docsState[key];
      if (!doc) return;
      const titleEl = document.getElementById("docPreviewModalLabel");
      const bodyEl = document.getElementById("docPreviewModalBody");
      titleEl.textContent = doc.label + " — " + doc.fileName;

      if (previewUrls[key] && doc.isImage) {
        bodyEl.innerHTML = '<img src="' + previewUrls[key] + '" alt="' + window.SCHONO.escapeHtml(doc.fileName) + '" class="img-fluid rounded border">';
      } else if (previewUrls[key] && doc.ext === "pdf") {
        bodyEl.innerHTML = '<iframe src="' + previewUrls[key] + '" title="PDF Preview" style="width:100%;height:420px;border:1px solid var(--schono-border);border-radius:10px;"></iframe>';
      } else {
        bodyEl.innerHTML =
          '<div class="py-4">' +
            '<i class="bi bi-file-earmark-text display-3 text-primary-schono"></i>' +
            '<h6 class="fw-bold mt-3 mb-1">' + window.SCHONO.escapeHtml(doc.fileName) + '</h6>' +
            '<p class="small text-muted-schono mb-0">Live inline preview is available for newly uploaded images and PDFs. Demo status: <strong>' + window.SCHONO.escapeHtml(doc.status.toUpperCase()) + '</strong>.</p>' +
          '</div>';
      }
      new window.bootstrap.Modal(document.getElementById("docPreviewModal")).show();
    });

    document.getElementById("loadSampleDocsBtn").addEventListener("click", function () {
      window.localStorage.removeItem(window.SCHONO.STORAGE_KEYS.docs);
      docsState = window.SCHONO.getDocuments();
      renderDocCards();
      window.SCHONO.showToast("Valid demonstration certificates restored.", "success");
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
      e.preventDefault();
      if (!checkRequiredDocsValid()) {
        window.SCHONO.showToast("Please resolve invalid or missing required certificates before continuing.", "error");
        return;
      }
      window.SCHONO.saveProfile(collectProfileFromForm());
      window.SCHONO.saveDocuments(docsState);
      window.SCHONO.showToast("Student details saved! Opening your Dashboard...", "success");
      setTimeout(function () {
        window.location.href = (window.SCHONO_URLS && window.SCHONO_URLS.dashboard) || "/dashboard/";
      }, 700);
    });

    populateForm();
    renderDocCards();
    updateStepUI();
  });
})();
