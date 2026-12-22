/* ==========================================================================
   SCHONO – Scholarship Search, Details/Eligibility, AI Recommendations & Saved
   ========================================================================== */

(function () {
  "use strict";

  const S = function () { return window.SCHONO; };

  /* ---- PAGE 6: Scholarship Search ---- */
  function initSearch() {
    const grid = document.getElementById("scholarshipSearchGrid");
    if (!grid || grid.dataset.serverRendered === '1' || grid.querySelector('.scholarship-card')) return;

    const searchInput = document.getElementById("schSearchInput");
    const catSelect = document.getElementById("schCategoryFilter");
    const stateSelect = document.getElementById("schStateFilter");
    const levelSelect = document.getElementById("schLevelFilter");
    const incomeSelect = document.getElementById("schIncomeFilter");
    const deadlineSelect = document.getElementById("schDeadlineFilter");
    const sortSelect = document.getElementById("schSortSelect");
    const govtCheck = document.getElementById("filterGovt");
    const privCheck = document.getElementById("filterPrivate");
    const chipsBox = document.getElementById("activeFilterChips");
    const countLabel = document.getElementById("searchResultsCount");
    const emptyState = document.getElementById("searchEmptyState");

    // Read ?q= query string passed from topbar search
    const params = new URLSearchParams(window.location.search);
    if (params.get("q")) {
      searchInput.value = params.get("q");
      const topInput = document.getElementById("topbarSearchInput");
      if (topInput) topInput.value = params.get("q");
    }

    function resetAll() {
      searchInput.value = "";
      catSelect.value = "";
      stateSelect.value = "";
      levelSelect.value = "";
      incomeSelect.value = "";
      deadlineSelect.value = "";
      sortSelect.value = "deadline";
      govtCheck.checked = true;
      privCheck.checked = true;
      render();
    }

    function renderChips() {
      const chips = [];
      if (searchInput.value.trim()) chips.push({ label: 'Search: "' + searchInput.value.trim() + '"', clear: function () { searchInput.value = ""; } });
      if (catSelect.value) chips.push({ label: "Category: " + catSelect.value, clear: function () { catSelect.value = ""; } });
      if (stateSelect.value) chips.push({ label: "State: " + stateSelect.value, clear: function () { stateSelect.value = ""; } });
      if (levelSelect.value) chips.push({ label: "Level: " + levelSelect.value, clear: function () { levelSelect.value = ""; } });
      if (incomeSelect.value) chips.push({ label: "Income ≤ " + S().formatCurrency(incomeSelect.value), clear: function () { incomeSelect.value = ""; } });
      if (deadlineSelect.value) chips.push({ label: "Due ≤ " + deadlineSelect.value + " days", clear: function () { deadlineSelect.value = ""; } });
      if (!govtCheck.checked) chips.push({ label: "Excluding Government", clear: function () { govtCheck.checked = true; } });
      if (!privCheck.checked) chips.push({ label: "Excluding Private", clear: function () { privCheck.checked = true; } });

      chipsBox.innerHTML = chips.map(function (c, i) {
        return '<span class="filter-chip">' + S().escapeHtml(c.label) + ' <button type="button" data-chip-idx="' + i + '" aria-label="Remove filter"><i class="bi bi-x"></i></button></span>';
      }).join("");

      chipsBox.querySelectorAll("button[data-chip-idx]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          chips[Number(btn.getAttribute("data-chip-idx"))].clear();
          render();
        });
      });
    }

    function render() {
      const q = searchInput.value.trim().toLowerCase();
      const cat = catSelect.value;
      const state = stateSelect.value;
      const level = levelSelect.value;
      const maxInc = incomeSelect.value ? Number(incomeSelect.value) : null;
      const maxDays = deadlineSelect.value ? Number(deadlineSelect.value) : null;

      let list = S().SCHOLARSHIPS.filter(function (sch) {
        if (sch.providerType === "Government" && !govtCheck.checked) return false;
        if (sch.providerType === "Private" && !privCheck.checked) return false;
        if (cat && sch.category !== cat) return false;
        if (state && sch.state !== state && sch.state !== "All India") return false;
        if (state === "Tamil Nadu" && sch.state !== "Tamil Nadu") return false;
        if (level && !sch.educationLevels.includes(level)) return false;
        if (maxInc !== null && sch.maxIncome > maxInc) return false;
        if (maxDays !== null) {
          const days = S().daysUntil(sch.deadline);
          if (days === null || days < 0 || days > maxDays) return false;
        }
        if (q) {
          const hay = (sch.name + " " + sch.provider + " " + sch.category + " " + sch.description + " " + sch.eligibilitySummary + " " + sch.state).toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const sortBy = sortSelect.value;
      list.sort(function (a, b) {
        if (sortBy === "amount") return b.amountNumeric - a.amountNumeric;
        if (sortBy === "match") return b.matchScore - a.matchScore;
        if (sortBy === "name") return a.name.localeCompare(b.name);
        return new Date(a.deadline) - new Date(b.deadline);
      });

      renderChips();
      countLabel.textContent = "Showing " + list.length + " scholarship" + (list.length === 1 ? "" : "s");
      emptyState.classList.toggle("d-none", list.length > 0);
      grid.innerHTML = list.map(function (sch) {
        return '<div class="col-md-6 col-xl-4">' + S().renderScholarshipCard(sch) + '</div>';
      }).join("");
    }

    [searchInput, catSelect, stateSelect, levelSelect, incomeSelect, deadlineSelect, sortSelect, govtCheck, privCheck].forEach(function (el) {
      el.addEventListener("input", render);
      el.addEventListener("change", render);
    });
    document.getElementById("resetFiltersBtn").addEventListener("click", resetAll);
    document.getElementById("emptyResetBtn").addEventListener("click", resetAll);

    render();
  }

  /* ---- PAGE 7: Scholarship Details & Eligibility Checker ---- */
  function initDetails() {
    const root = document.getElementById("scholarshipDetailsRoot");
    if (!root || root.dataset.serverRendered === '1') return;

    const params = new URLSearchParams(window.location.search);
    const attrId = root.getAttribute("data-scholarship-id");
    let schId = Number(attrId || params.get("id") || 0);
    if (!schId) {
      const m = window.location.pathname.match(/\/scholarships\/(\d+)\/?/);
      if (m) schId = Number(m[1]);
    }
    const sch = S().getScholarshipById(schId) || S().SCHOLARSHIPS[0];

    document.getElementById("detailIcon").className = "bi " + (sch.icon || "bi-award-fill");
    document.getElementById("detailProviderType").textContent = sch.providerType;
    document.getElementById("detailCategory").textContent = sch.category;
    document.getElementById("detailTitle").textContent = sch.name;
    document.getElementById("detailProvider").innerHTML = '<i class="bi bi-building me-1"></i>' + S().escapeHtml(sch.provider);
    document.getElementById("detailDescription").textContent = sch.description;
    document.getElementById("detailAmount").textContent = sch.amount;
    document.getElementById("detailDeadline").textContent = S().formatDate(sch.deadline);
    document.getElementById("detailState").textContent = sch.state;
    document.getElementById("detailLevels").textContent = sch.educationLevels.join(", ");
    document.getElementById("detailAcademicReq").textContent = sch.academicReq;
    document.getElementById("detailIncomeReq").textContent = sch.incomeReq;

    document.getElementById("detailBenefits").innerHTML = sch.benefits.map(function (b) {
      return '<li class="small">' + S().escapeHtml(b) + '</li>';
    }).join("");

    document.getElementById("detailDocsList").innerHTML = sch.requiredDocs.map(function (doc) {
      return (
        '<div class="col-md-6">' +
          '<div class="d-flex align-items-center gap-2 p-2 px-3 rounded-3 bg-cream border small" style="border-color:var(--schono-border)!important;">' +
            '<i class="bi bi-file-earmark-check text-primary-schono"></i>' +
            '<span>' + S().escapeHtml(doc) + '</span>' +
          '</div>' +
        '</div>'
      );
    }).join("");

    document.getElementById("detailProcedure").innerHTML = sch.procedureSteps.map(function (step, idx) {
      return (
        '<div class="procedure-step">' +
          '<span class="procedure-num">' + (idx + 1) + '</span>' +
          '<div class="small pt-1">' + S().escapeHtml(step) + '</div>' +
        '</div>'
      );
    }).join("");

    // Save button sync
    const saveBtn = document.getElementById("detailSaveBtn");
    const saved = S().isSaved(sch.id);
    saveBtn.setAttribute("data-id", String(sch.id));
    saveBtn.classList.toggle("saved", saved);
    saveBtn.setAttribute("aria-pressed", String(saved));
    saveBtn.innerHTML = '<i class="bi ' + (saved ? "bi-bookmark-fill" : "bi-bookmark") + '"></i> <span>' + (saved ? "Saved" : "Save Scholarship") + '</span>';

    // Apply Now Demo Action
    document.getElementById("applyNowBtn").addEventListener("click", function () {
      const entry = S().addOrUpdateApplication(
        sch.id,
        "Submitted",
        "Demo record: Submitted via Scholarship Details page on " + S().formatDate(new Date().toISOString().slice(0, 10)) + "."
      );
      S().showToast('Demo application recorded for "' + sch.name + '" (' + (entry ? entry.id : "DEMO") + ').', "success");
      const trackUrl = (window.SCHONO_URLS && window.SCHONO_URLS.applicationTracking) || "/application-tracking/";
      const box = document.getElementById("eligibilityResultBox");
      box.classList.remove("d-none");
      box.innerHTML =
        '<div class="eligibility-result-box eligible">' +
          '<div class="fw-bold small"><i class="bi bi-check-circle-fill me-1"></i> Application Added (Demo)</div>' +
          '<div class="small mt-1 text-dark">Tracked as <strong>Submitted</strong> in Application Tracking.</div>' +
          '<a href="' + trackUrl + '" class="btn btn-sm btn-schono-primary mt-2 w-100">View Application Tracking</a>' +
        '</div>';
    });

    // Pre-fill Eligibility Checker from Student Profile
    const p = S().getProfile();
    document.getElementById("ecState").value = p.state || "";
    document.getElementById("ecLevel").value = p.educationLevel || "";
    document.getElementById("ecPercentage").value = p.percentage || "";
    document.getElementById("ecIncome").value = p.annualIncome || "";
    document.getElementById("ecCommunity").value = p.community === "MBC" ? "MBC" : (p.community || "");
    document.getElementById("ecGender").value = p.gender || "";
    document.getElementById("ecDisability").value = p.disabilityStatus || "";

    document.getElementById("eligibilityCheckerForm").addEventListener("submit", function (e) {
      e.preventDefault();
      const state = document.getElementById("ecState").value;
      const level = document.getElementById("ecLevel").value;
      const pctRaw = document.getElementById("ecPercentage").value;
      const incRaw = document.getElementById("ecIncome").value;
      const comm = document.getElementById("ecCommunity").value;
      const gender = document.getElementById("ecGender").value;
      const dis = document.getElementById("ecDisability").value;

      const checks = [];
      let missing = false;
      let failed = false;

      if (!state || !level || pctRaw === "" || incRaw === "") missing = true;

      // State check
      if (sch.state !== "All India") {
        if (!state) checks.push({ ok: null, text: "State information required (" + sch.state + ")." });
        else if (state === sch.state) checks.push({ ok: true, text: "State matches " + sch.state + "." });
        else { checks.push({ ok: false, text: "Requires " + sch.state + " domicile." }); failed = true; }
      } else {
        checks.push({ ok: true, text: "Open to students across All India." });
      }

      // Level check
      if (!level) checks.push({ ok: null, text: "Select your education level." });
      else if (sch.educationLevels.includes(level)) checks.push({ ok: true, text: "Education level (" + level + ") matches." });
      else { checks.push({ ok: false, text: "Applicable to: " + sch.educationLevels.join(", ") + "." }); failed = true; }

      // Percentage check
      const pct = Number(pctRaw);
      if (pctRaw === "") checks.push({ ok: null, text: "Enter previous academic score (%)." });
      else if (pct >= sch.minPercentage) checks.push({ ok: true, text: "Score " + pct + "% meets minimum " + sch.minPercentage + "%." });
      else { checks.push({ ok: false, text: "Score " + pct + "% is below minimum " + sch.minPercentage + "%." }); failed = true; }

      // Income check
      const inc = Number(incRaw);
      if (incRaw === "") checks.push({ ok: null, text: "Enter annual family income." });
      else if (inc <= sch.maxIncome) checks.push({ ok: true, text: "Income " + S().formatCurrency(inc) + " is within limit (" + S().formatCurrency(sch.maxIncome) + ")." });
      else { checks.push({ ok: false, text: "Income exceeds demo threshold of " + S().formatCurrency(sch.maxIncome) + "." }); failed = true; }

      // Gender rule
      if (sch.gender !== "All") {
        if (!gender) { missing = true; checks.push({ ok: null, text: "Gender info needed (restricted to " + sch.gender + ")." }); }
        else if (gender === sch.gender) checks.push({ ok: true, text: "Gender requirement satisfied." });
        else { checks.push({ ok: false, text: "Open only to " + sch.gender + " applicants." }); failed = true; }
      }

      // Community rule
      if (!sch.communities.includes("All")) {
        if (!comm) { missing = true; checks.push({ ok: null, text: "Community info needed (" + sch.communities.join("/") + ")." }); }
        else if (sch.communities.includes(comm)) checks.push({ ok: true, text: "Community (" + comm + ") matches." });
        else { checks.push({ ok: false, text: "Reserved for " + sch.communities.join(" / ") + " communities." }); failed = true; }
      }

      // Disability rule for Saksham
      if (sch.id === 10) {
        if (!dis) { missing = true; checks.push({ ok: null, text: "Disability status required for this scheme." }); }
        else if (dis === "Yes") checks.push({ ok: true, text: "Disability criterion indicated." });
        else { checks.push({ ok: false, text: "Requires ≥40% disability certificate." }); failed = true; }
      }

      let outcomeClass = "eligible";
      let outcomeTitle = "Eligible (Sample Rule)";
      let outcomeIcon = "bi-check-circle-fill";
      let outcomeDesc = "Based on the sample frontend rules, you appear eligible to apply for this scholarship.";

      if (failed) {
        outcomeClass = "not-eligible";
        outcomeTitle = "Not Eligible (Sample Rule)";
        outcomeIcon = "bi-x-circle-fill";
        outcomeDesc = "One or more sample criteria were not met. Review the breakdown below.";
      } else if (missing) {
        outcomeClass = "more-info";
        outcomeTitle = "More Information Required";
        outcomeIcon = "bi-exclamation-triangle-fill";
        outcomeDesc = "Fill in the remaining fields to complete this sample eligibility check.";
      }

      const listHtml = checks.map(function (c) {
        const ic = c.ok === true ? "bi-check-circle-fill text-success" : c.ok === false ? "bi-x-circle-fill text-danger" : "bi-question-circle-fill text-warning";
        return '<li><i class="bi ' + ic + ' mt-1 flex-shrink-0"></i><span>' + S().escapeHtml(c.text) + '</span></li>';
      }).join("");

      const box = document.getElementById("eligibilityResultBox");
      box.classList.remove("d-none");
      box.innerHTML =
        '<div class="eligibility-result-box ' + outcomeClass + '">' +
          '<div class="fw-bold"><i class="bi ' + outcomeIcon + ' me-1"></i> ' + outcomeTitle + '</div>' +
          '<div class="small text-dark mt-1">' + outcomeDesc + '</div>' +
          '<ul class="criteria-check-list">' + listHtml + '</ul>' +
        '</div>';
    });
  }

  /* ---- PAGE 8: AI Recommendations ---- */
  function initRecommendations() {
    const listEl = document.getElementById("recommendationsList");
    if (!listEl) return;

    const sortSelect = document.getElementById("recSortSelect");
    const profile = S().getProfile();
    document.getElementById("recProfileSummary").textContent =
      (profile.course || "Student") + " • " + (profile.percentage || "—") + "% • " +
      S().formatCurrency(profile.annualIncome || 0) + "/yr • " + (profile.community || "OC");

    function render() {
      const sortBy = sortSelect.value;
      const items = S().SCHOLARSHIPS.slice().sort(function (a, b) {
        if (sortBy === "amount") return b.amountNumeric - a.amountNumeric;
        if (sortBy === "deadline") return new Date(a.deadline) - new Date(b.deadline);
        return b.matchScore - a.matchScore;
      });

      listEl.innerHTML = items.map(function (sch, idx) {
        const rank = idx + 1;
        const saved = S().isSaved(sch.id);
        const statusBadge = sch.matchScore >= 85
          ? '<span class="schono-badge badge-success-soft"><i class="bi bi-check-circle-fill"></i> Likely Eligible (Demo)</span>'
          : sch.matchScore >= 75
            ? '<span class="schono-badge badge-warning-soft"><i class="bi bi-info-circle-fill"></i> Check Criteria</span>'
            : '<span class="schono-badge badge-neutral-soft"><i class="bi bi-clipboard"></i> Special Category</span>';

        const factorsHtml = (sch.matchFactors || []).map(function (f) {
          return '<span class="factor-pill"><i class="bi bi-check2"></i> ' + S().escapeHtml(f) + '</span>';
        }).join("");

        return (
          '<article class="rec-card ' + (rank <= 3 ? "top-rank" : "") + '">' +
            '<div class="d-flex flex-column flex-md-row gap-3 gap-md-4 align-items-md-center">' +
              '<div class="d-flex align-items-center gap-3 flex-shrink-0">' +
                '<div class="match-ring" style="--match-pct:' + sch.matchScore + '%;">' +
                  '<div class="match-ring-inner">' +
                    '<span class="match-ring-value">' + sch.matchScore + '%</span>' +
                    '<span class="match-ring-label">Match</span>' +
                  '</div>' +
                '</div>' +
              '</div>' +

              '<div class="flex-grow-1 min-w-0">' +
                '<div class="d-flex flex-wrap align-items-center gap-2 mb-2">' +
                  '<span class="rank-badge ' + (rank <= 3 ? "" : "secondary") + '">#' + rank + '</span>' +
                  statusBadge +
                  '<span class="schono-badge badge-primary-soft">' + S().escapeHtml(sch.providerType) + '</span>' +
                  '<span class="small text-muted-schono ms-md-auto"><i class="bi bi-calendar-event me-1"></i>Due ' + S().escapeHtml(S().formatDate(sch.deadline)) + '</span>' +
                '</div>' +
                '<h2 class="h5 fw-bold mb-1">' + S().escapeHtml(sch.name) + '</h2>' +
                '<div class="small text-muted-schono mb-2">' + S().escapeHtml(sch.provider) + ' &bull; <strong class="text-primary-schono">' + S().escapeHtml(sch.amount) + '</strong></div>' +
                '<div class="rec-explanation mb-2"><i class="bi bi-lightbulb-fill text-primary-schono me-1"></i> ' + S().escapeHtml(sch.matchReason) + '</div>' +
                '<div class="d-flex flex-wrap gap-2 mb-3">' + factorsHtml + '</div>' +
                '<div class="d-flex flex-wrap gap-2">' +
                  '<a href="' + S().getScholarshipDetailUrl(sch.id) + '" class="btn btn-schono-primary btn-sm"><i class="bi bi-eye"></i> View Details</a>' +
                  '<button type="button" class="btn-save-toggle js-save-scholarship ' + (saved ? "saved" : "") + '" data-id="' + sch.id + '" aria-pressed="' + saved + '">' +
                    '<i class="bi ' + (saved ? "bi-bookmark-fill" : "bi-bookmark") + '"></i> <span>' + (saved ? "Saved" : "Save Scholarship") + '</span>' +
                  '</button>' +
                '</div>' +
              '</div>' +
            '</div>' +
          '</article>'
        );
      }).join("");
    }

    sortSelect.addEventListener("change", render);
    render();
  }

  /* ---- PAGE 9: Saved Scholarships ---- */
  function initSaved() {
    const grid = document.getElementById("savedScholarshipsGrid");
    if (!grid || grid.dataset.serverRendered === '1' || grid.querySelector('.scholarship-card')) return;

    const searchInput = document.getElementById("savedSearchInput");
    const countLabel = document.getElementById("savedCountLabel");
    const emptyState = document.getElementById("savedEmptyState");
    const emptyMsg = document.getElementById("savedEmptyMessage");
    const confirmModalEl = document.getElementById("confirmRemoveSavedModal");
    const confirmModal = new window.bootstrap.Modal(confirmModalEl);
    let pendingRemoveId = null;

    function render() {
      const q = searchInput.value.trim().toLowerCase();
      const ids = S().getSavedIds();
      const allSaved = ids.map(function (id) { return S().getScholarshipById(id); }).filter(Boolean);
      const filtered = allSaved.filter(function (sch) {
        if (!q) return true;
        return (sch.name + " " + sch.provider + " " + sch.category).toLowerCase().includes(q);
      });

      countLabel.textContent = allSaved.length + " saved scholarship" + (allSaved.length === 1 ? "" : "s");
      if (!filtered.length) {
        grid.innerHTML = "";
        emptyState.classList.remove("d-none");
        emptyMsg.textContent = q && allSaved.length
          ? 'No saved scholarships match "' + searchInput.value.trim() + '".'
          : "Bookmark scholarships while searching or browsing recommendations to keep track of them here.";
        return;
      }

      emptyState.classList.add("d-none");
      grid.innerHTML = filtered.map(function (sch) {
        return (
          '<div class="col-md-6 col-xl-4">' +
            '<article class="scholarship-card">' +
              '<div class="d-flex align-items-start justify-content-between gap-2 mb-3">' +
                '<div class="scholarship-icon-box"><i class="bi ' + S().escapeHtml(sch.icon || "bi-award") + '"></i></div>' +
                '<span class="schono-badge badge-warning-soft"><i class="bi bi-calendar-event"></i> ' + S().escapeHtml(S().formatDate(sch.deadline)) + '</span>' +
              '</div>' +
              '<h2 class="h6 fw-bold mb-1">' + S().escapeHtml(sch.name) + '</h2>' +
              '<div class="small text-muted-schono mb-2">' + S().escapeHtml(sch.provider) + '</div>' +
              '<div class="bg-cream rounded-3 p-2 px-3 mb-3 border" style="border-color:var(--schono-border)!important;">' +
                '<div class="scholarship-amount mb-1">' + S().escapeHtml(sch.amount) + '</div>' +
                '<div class="text-muted-schono" style="font-size:0.78rem;">' + S().escapeHtml(sch.eligibilitySummary) + '</div>' +
              '</div>' +
              '<div class="d-flex flex-wrap gap-2 mt-auto">' +
                '<a href="' + S().getScholarshipDetailUrl(sch.id) + '" class="btn btn-schono-primary btn-sm flex-grow-1"><i class="bi bi-eye"></i> View Details</a>' +
                '<button type="button" class="btn btn-outline-danger btn-sm js-remove-saved" data-id="' + sch.id + '"><i class="bi bi-trash"></i> Remove</button>' +
              '</div>' +
            '</article>' +
          '</div>'
        );
      }).join("");
    }

    grid.addEventListener("click", function (event) {
      const btn = event.target.closest(".js-remove-saved");
      if (!btn) return;
      pendingRemoveId = Number(btn.getAttribute("data-id"));
      const sch = S().getScholarshipById(pendingRemoveId);
      document.getElementById("removeScholarshipName").textContent = sch ? sch.name : "this scholarship";
      confirmModal.show();
    });

    document.getElementById("confirmRemoveSavedBtn").addEventListener("click", function () {
      if (pendingRemoveId !== null) {
        const sch = S().getScholarshipById(pendingRemoveId);
        S().removeSaved(pendingRemoveId);
        confirmModal.hide();
        S().showToast('Removed "' + (sch ? sch.name : "scholarship") + '" from Saved Scholarships.', "info");
        pendingRemoveId = null;
        render();
      }
    });

    searchInput.addEventListener("input", render);
    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initSearch();
    initDetails();
    initRecommendations();
    initSaved();
  });
})();
