/* ==========================================================================
   SCHONO – Dashboard & Student Profile Page Scripts
   ========================================================================== */

(function () {
  "use strict";

  /* ---- PAGE 4: Student Dashboard ---- */
  function initDashboard() {
    const recGrid = document.getElementById("dashboardRecommendedGrid");
    if (!recGrid || recGrid.dataset.serverRendered === '1' || recGrid.querySelector('.scholarship-card')) return;

    const S = window.SCHONO;
    const profile = S.getProfile();
    const docs = S.getDocuments();
    const savedIds = S.getSavedIds();
    const apps = S.getApplications();
    const notifications = S.getNotifications();

    // Stats Cards
    const srv = window.SCHONO_DASHBOARD || null;
    document.getElementById("statMatchingCount").textContent = String(srv ? srv.scholarshipCount : S.SCHOLARSHIPS.length);
    document.getElementById("statSavedCount").textContent = String(srv ? srv.savedCount : savedIds.length);
    const soonCount = S.SCHOLARSHIPS.filter(function (sch) {
      const d = S.daysUntil(sch.deadline);
      return d !== null && d >= 0 && d <= 60;
    }).length;
    document.getElementById("statDeadlineCount").textContent = String(srv && typeof srv.upcomingDeadlineCount === 'number' ? srv.upcomingDeadlineCount : soonCount);
    document.getElementById("statActiveApps").textContent = String(srv ? srv.applicationCount : apps.length);

    // Profile Summary Readiness
    const checkFields = [
      profile.fullName, profile.dob, profile.email, profile.mobile,
      profile.institution, profile.course, profile.percentage, profile.annualIncome
    ];
    const filledFields = checkFields.filter(function (v) { return String(v || "").trim().length > 0; }).length;
    const validReqDocs = ["income", "community", "academic"].filter(function (k) {
      return docs[k] && docs[k].status === "valid";
    }).length;
    const readiness = Math.round(((filledFields + validReqDocs) / (checkFields.length + 3)) * 100);

    document.getElementById("dashProfileMeta").textContent = (profile.district || "Coimbatore") + ", " + (profile.state || "Tamil Nadu");
    document.getElementById("dashProfilePct").textContent = readiness + "%";
    document.getElementById("dashProfileBar").style.width = readiness + "%";
    document.getElementById("dashCourse").textContent = profile.course || "—";
    document.getElementById("dashScore").textContent = profile.percentage ? profile.percentage + "%" : "—";
    document.getElementById("dashIncome").textContent = profile.annualIncome ? S.formatCurrency(profile.annualIncome) : "—";

    const docBadge = document.getElementById("dashDocStatus");
    docBadge.textContent = validReqDocs + "/3 Valid";
    docBadge.className = "schono-badge py-0 " + (validReqDocs === 3 ? "badge-success-soft" : "badge-warning-soft");

    // Top Recommended Scholarships (top 2 compact cards)
    const topRecs = S.SCHOLARSHIPS.slice().sort(function (a, b) { return b.matchScore - a.matchScore; }).slice(0, 4);
    recGrid.innerHTML = topRecs.map(function (sch) {
      return '<div class="col-md-6">' + S.renderScholarshipCard(sch, { compact: true }) + '</div>';
    }).join("");

    // Application Status Overview Bars
    const statusOrder = [
      { key: "Draft", color: "#8C8282" },
      { key: "Submitted", color: "#2C5E8A" },
      { key: "Under Review", color: "#A8640A" },
      { key: "Approved", color: "#1E7A50" },
      { key: "Rejected", color: "#B42336" }
    ];
    const totalApps = Math.max(1, apps.length);
    document.getElementById("dashboardStatusOverview").innerHTML = statusOrder.map(function (st) {
      const count = apps.filter(function (a) { return a.status === st.key; }).length;
      const pct = Math.round((count / totalApps) * 100);
      return (
        '<div class="status-row">' +
          '<span class="small fw-semibold" style="width: 112px;">' + st.key + '</span>' +
          '<div class="status-bar-track">' +
            '<div class="status-bar-fill" style="width:' + pct + '%;background:' + st.color + ';"></div>' +
          '</div>' +
          '<span class="small fw-bold text-end" style="width: 30px;">' + count + '</span>' +
        '</div>'
      );
    }).join("");

    // Upcoming Deadlines
    const upcoming = S.SCHOLARSHIPS.slice().sort(function (a, b) {
      return new Date(a.deadline) - new Date(b.deadline);
    }).slice(0, 4);

    document.getElementById("dashboardDeadlinesList").innerHTML = upcoming.map(function (sch) {
      const d = new Date(sch.deadline + "T00:00:00");
      const day = String(d.getDate()).padStart(2, "0");
      const month = d.toLocaleDateString("en-IN", { month: "short" });
      return (
        '<div class="deadline-item">' +
          '<div class="deadline-date-box">' +
            '<span class="day">' + day + '</span>' +
            '<span class="month">' + month + '</span>' +
          '</div>' +
          '<div class="min-w-0 flex-grow-1">' +
            '<a href="' + S.getScholarshipDetailUrl(sch.id) + '" class="fw-semibold small text-dark d-block text-truncate">' + S.escapeHtml(sch.name) + '</a>' +
            '<div class="text-muted-schono" style="font-size:0.76rem;">' + S.escapeHtml(sch.amount) + ' &bull; ' + S.escapeHtml(sch.providerType) + '</div>' +
          '</div>' +
        '</div>'
      );
    }).join("");

    // Recent Notifications
    const notifIcons = {
      deadline: "bi-alarm",
      announcement: "bi-megaphone",
      verification: "bi-patch-check",
      eligibility: "bi-clipboard-check",
      reminder: "bi-clock-history"
    };
    document.getElementById("dashboardNotificationsList").innerHTML = notifications.slice(0, 3).map(function (n) {
      return (
        '<div class="notif-mini-item">' +
          '<div class="notif-mini-icon"><i class="bi ' + (notifIcons[n.type] || "bi-bell") + '"></i></div>' +
          '<div class="min-w-0">' +
            '<div class="small fw-semibold">' + S.escapeHtml(n.title) + '</div>' +
            '<div class="text-muted-schono" style="font-size:0.76rem;">' + S.escapeHtml(S.formatDate(n.date)) + '</div>' +
          '</div>' +
        '</div>'
      );
    }).join("");

    document.addEventListener("schono:saved-updated", function () {
      document.getElementById("statSavedCount").textContent = String(S.getSavedIds().length);
    });
  }

  /* ---- PAGE 5: Student Profile ---- */
  function initProfile() {
    const form = document.getElementById("profileForm");
    if (!form) return;

    const S = window.SCHONO;
    const editBtn = document.getElementById("editProfileBtn");
    const cancelBtn = document.getElementById("cancelEditProfileBtn");
    const saveBtn = document.getElementById("saveProfileBtn");
    const banner = document.getElementById("editModeBanner");
    const avatarInput = document.getElementById("profileImageInput");

    const map = {
      pfFullName: "fullName",
      pfDob: "dob",
      pfGender: "gender",
      pfMobile: "mobile",
      pfEmail: "email",
      pfAddress: "address",
      pfDistrict: "district",
      pfState: "state",
      pfInstitution: "institution",
      pfCourse: "course",
      pfEducationLevel: "educationLevel",
      pfDepartment: "department",
      pfAcademicYear: "academicYear",
      pfPercentage: "percentage",
      pfSchoolInfo: "schoolInfo",
      pfAnnualIncome: "annualIncome",
      pfParentOccupation: "parentOccupation",
      pfIncomeCategory: "incomeCategory",
      pfCommunity: "community",
      pfDisability: "disabilityStatus",
      pfOtherInfo: "otherInfo"
    };

    function fillFields() {
      const p = S.getProfile();
      Object.keys(map).forEach(function (id) {
        const el = document.getElementById(id);
        if (el) el.value = p[map[id]] || "";
      });
      document.getElementById("profileHeroName").textContent = p.fullName || "Student";
      document.getElementById("profileHeroSubtitle").textContent = (p.course || "Course") + " • " + (p.institution || "Institution");
      document.getElementById("profileHeroLocation").textContent = (p.district || "District") + ", " + (p.state || "Tamil Nadu");

      const docs = S.getDocuments();
      const validReq = ["income", "community", "academic"].filter(function (k) { return docs[k] && docs[k].status === "valid"; }).length;
      document.getElementById("profileHeroDocsBadge").textContent = validReq === 3 ? "Docs Verified (Demo)" : validReq + "/3 Docs Valid (Demo)";
    }

    function renderDocs() {
      const docs = S.getDocuments();
      const container = document.getElementById("profileDocsList");
      container.innerHTML = Object.keys(docs).map(function (key) {
        const d = docs[key];
        let badge = '<span class="schono-badge badge-neutral-soft">Pending</span>';
        if (d.status === "valid") badge = '<span class="schono-badge badge-success-soft"><i class="bi bi-check-circle-fill"></i> Valid (Demo)</span>';
        if (d.status === "invalid") badge = '<span class="schono-badge badge-danger-soft"><i class="bi bi-x-circle-fill"></i> Invalid</span>';
        return (
          '<div class="profile-doc-item">' +
            '<div class="d-flex align-items-center gap-3 min-w-0">' +
              '<div class="profile-doc-icon"><i class="bi bi-file-earmark-check"></i></div>' +
              '<div class="min-w-0">' +
                '<div class="fw-semibold small text-truncate">' + S.escapeHtml(d.label) + '</div>' +
                '<div class="text-muted-schono text-truncate" style="font-size:0.76rem;">' + S.escapeHtml(d.fileName || "No file uploaded") + (d.fileSize ? " • " + S.escapeHtml(d.fileSize) : "") + '</div>' +
              '</div>' +
            '</div>' +
            badge +
          '</div>'
        );
      }).join("");
    }

    function setEditMode(editing) {
      form.querySelectorAll(".js-profile-field").forEach(function (el) {
        el.disabled = !editing;
      });
      editBtn.classList.toggle("d-none", editing);
      cancelBtn.classList.toggle("d-none", !editing);
      saveBtn.classList.toggle("d-none", !editing);
      banner.classList.toggle("d-none", !editing);
    }

    editBtn.addEventListener("click", function () {
      setEditMode(true);
      document.getElementById("pfFullName").focus();
    });

    cancelBtn.addEventListener("click", function () {
      fillFields();
      setEditMode(false);
      S.showToast("Changes discarded.", "info");
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.checkValidity()) {
        S.showToast("Please enter valid values for required profile fields.", "error");
        return;
      }
      const next = {};
      Object.keys(map).forEach(function (id) {
        const el = document.getElementById(id);
        if (el) next[map[id]] = el.value.trim();
      });
      S.saveProfile(next);
      fillFields();
      setEditMode(false);
      S.showToast("Profile updated and saved in browser demo storage!", "success");
    });

    if (avatarInput) {
      avatarInput.addEventListener("change", function () {
        const file = avatarInput.files && avatarInput.files[0];
        if (!file || !file.type.startsWith("image/")) {
          S.showToast("Please select a valid image file (JPG, PNG, or WebP).", "warning");
          return;
        }
        const reader = new FileReader();
        reader.onload = function (ev) {
          S.saveProfile({ avatarDataUrl: ev.target.result });
          S.showToast("Profile image updated (local preview).", "success");
        };
        reader.readAsDataURL(file);
      });
    }

    fillFields();
    renderDocs();
    setEditMode(false);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initDashboard();
    initProfile();
  });
})();
