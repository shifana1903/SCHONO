/* ==========================================================================
   SCHONO – Notifications & Application Tracking Page Script
   ========================================================================== */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const tabsRoot = document.getElementById("ntTabsRoot");
    if (!tabsRoot) return;

    // Notifications are server-rendered from Django; this script only handles the
    // tab switcher and the (separate) application tracking interface.
    const S = window.SCHONO;
    const tabNotifBtn = document.getElementById("tabNotificationsBtn");
    const tabTrackBtn = document.getElementById("tabTrackingBtn");
    const notifPane = document.getElementById("notificationsPane");
    const trackPane = document.getElementById("trackingPane");

    let activeTrackStatus = "all";

    function switchTab(tab) {
      const isTrack = tab === "tracking";
      tabNotifBtn.classList.toggle("active", !isTrack);
      tabTrackBtn.classList.toggle("active", isTrack);
      tabNotifBtn.setAttribute("aria-selected", String(!isTrack));
      tabTrackBtn.setAttribute("aria-selected", String(isTrack));
      notifPane.classList.toggle("d-none", isTrack);
      trackPane.classList.toggle("d-none", !isTrack);
    }

    tabNotifBtn.addEventListener("click", function () { switchTab("notifications"); });
    tabTrackBtn.addEventListener("click", function () { switchTab("tracking"); });

    /* ---- Application Tracking Rendering ---- */
    const statusBadgeMap = {
      "Draft": "badge-neutral-soft",
      "Submitted": "badge-info-soft",
      "Under Review": "badge-warning-soft",
      "Approved": "badge-success-soft",
      "Rejected": "badge-danger-soft"
    };

    const searchInput = document.getElementById("trackingSearchInput");
    const statusSelect = document.getElementById("trackingStatusSelect");
    const kpiRow = document.getElementById("trackingKpiRow");

    function updateKpis(apps) {
      document.getElementById("kpiAll").textContent = String(apps.length);
      document.getElementById("kpiDraft").textContent = String(apps.filter(function (a) { return a.status === "Draft"; }).length);
      document.getElementById("kpiSubmitted").textContent = String(apps.filter(function (a) { return a.status === "Submitted"; }).length);
      document.getElementById("kpiUnderReview").textContent = String(apps.filter(function (a) { return a.status === "Under Review"; }).length);
      document.getElementById("kpiApproved").textContent = String(apps.filter(function (a) { return a.status === "Approved"; }).length);
      document.getElementById("kpiRejected").textContent = String(apps.filter(function (a) { return a.status === "Rejected"; }).length);
    }

    function renderTracking() {
      const tableBody = document.getElementById("trackingTableBody");
      if (tableBody && tableBody.dataset.serverRendered === "1") return;
      const apps = S.getApplications();
      updateKpis(apps);
      const q = searchInput.value.trim().toLowerCase();

      const filtered = apps.filter(function (a) {
        if (activeTrackStatus !== "all" && a.status !== activeTrackStatus) return false;
        if (q) {
          const hay = (a.scholarshipName + " " + a.provider + " " + a.id + " " + a.status).toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const tbody = document.getElementById("trackingTableBody");
      const empty = document.getElementById("trackingEmptyState");
      if (!filtered.length) {
        tbody.innerHTML = "";
        empty.classList.remove("d-none");
        return;
      }
      empty.classList.add("d-none");

      tbody.innerHTML = filtered.map(function (a) {
        const badgeCls = statusBadgeMap[a.status] || "badge-neutral-soft";
        return (
          '<tr>' +
            '<td>' +
              '<div class="fw-semibold">' + S.escapeHtml(a.scholarshipName) + '</div>' +
              '<div class="text-muted-schono" style="font-size:0.78rem;">' + S.escapeHtml(a.provider) + ' &bull; ' + S.escapeHtml(a.id) + '</div>' +
            '</td>' +
            '<td class="text-nowrap">' + S.escapeHtml(S.formatDate(a.applicationDate)) + '</td>' +
            '<td><span class="schono-badge ' + badgeCls + '">' + S.escapeHtml(a.status) + '</span></td>' +
            '<td class="text-nowrap">' + S.escapeHtml(S.formatDate(a.deadline)) + '</td>' +
            '<td class="text-nowrap">' + S.escapeHtml(S.formatDate(a.lastUpdated)) + '</td>' +
            '<td class="text-end">' +
              '<button type="button" class="btn btn-schono-soft btn-sm py-1 px-2 js-app-details" data-id="' + S.escapeHtml(a.id) + '"><i class="bi bi-eye"></i> Details</button>' +
            '</td>' +
          '</tr>'
        );
      }).join("");
    }

    kpiRow.addEventListener("click", function (e) {
      const card = e.target.closest(".tracking-kpi");
      if (!card) return;
      activeTrackStatus = card.getAttribute("data-status");
      statusSelect.value = activeTrackStatus;
      kpiRow.querySelectorAll(".tracking-kpi").forEach(function (k) { k.classList.remove("active"); });
      card.classList.add("active");
      renderTracking();
    });

    statusSelect.addEventListener("change", function () {
      activeTrackStatus = statusSelect.value;
      kpiRow.querySelectorAll(".tracking-kpi").forEach(function (k) {
        k.classList.toggle("active", k.getAttribute("data-status") === activeTrackStatus);
      });
      renderTracking();
    });

    searchInput.addEventListener("input", renderTracking);

    document.getElementById("trackingResetBtn").addEventListener("click", function () {
      searchInput.value = "";
      activeTrackStatus = "all";
      statusSelect.value = "all";
      kpiRow.querySelectorAll(".tracking-kpi").forEach(function (k) {
        k.classList.toggle("active", k.getAttribute("data-status") === "all");
      });
      renderTracking();
    });

    // Application Details Timeline Modal
    document.getElementById("trackingTableBody").addEventListener("click", function (e) {
      const btn = e.target.closest(".js-app-details");
      if (!btn) return;
      const appId = btn.getAttribute("data-id");
      const app = S.getApplications().find(function (a) { return a.id === appId; });
      if (!app) return;

      document.getElementById("appTimelineModalLabel").textContent = app.scholarshipName;
      document.getElementById("appTimelineId").textContent = app.id + " • " + app.provider;
      document.getElementById("appTimelineViewSchLink").setAttribute("href", S.getScholarshipDetailUrl(app.scholarshipId));

      const steps = ["Draft", "Submitted", "Under Review", app.status === "Rejected" ? "Rejected" : "Approved"];
      const currentIdx = steps.indexOf(app.status);

      const timelineHtml = steps.map(function (st, idx) {
        let cls = "";
        let icon = String(idx + 1);
        if (st === "Rejected" && app.status === "Rejected") {
          cls = "rejected";
          icon = '<i class="bi bi-x"></i>';
        } else if (idx < currentIdx || (app.status === "Approved" && idx === 3)) {
          cls = "done";
          icon = '<i class="bi bi-check"></i>';
        } else if (idx === currentIdx) {
          cls = "current";
        }
        return (
          '<div class="status-step ' + cls + '">' +
            '<span class="status-step-dot">' + icon + '</span>' +
            '<div class="fw-semibold">' + st + '</div>' +
          '</div>'
        );
      }).join("");

      document.getElementById("appTimelineBody").innerHTML =
        '<div class="status-timeline mb-4">' + timelineHtml + '</div>' +
        '<div class="row g-3 small">' +
          '<div class="col-sm-4"><div class="p-3 bg-cream rounded-3 border" style="border-color:var(--schono-border)!important;"><div class="text-muted-schono">Application Date</div><div class="fw-bold">' + S.escapeHtml(S.formatDate(app.applicationDate)) + '</div></div></div>' +
          '<div class="col-sm-4"><div class="p-3 bg-cream rounded-3 border" style="border-color:var(--schono-border)!important;"><div class="text-muted-schono">Deadline</div><div class="fw-bold">' + S.escapeHtml(S.formatDate(app.deadline)) + '</div></div></div>' +
          '<div class="col-sm-4"><div class="p-3 bg-cream rounded-3 border" style="border-color:var(--schono-border)!important;"><div class="text-muted-schono">Last Updated</div><div class="fw-bold">' + S.escapeHtml(S.formatDate(app.lastUpdated)) + '</div></div></div>' +
        '</div>' +
        '<div class="demo-banner mt-3"><i class="bi bi-chat-left-text-fill"></i><span>' + S.escapeHtml(app.remarks || "No additional remarks.") + '</span></div>';

      new window.bootstrap.Modal(document.getElementById("appTimelineModal")).show();
    });

    // Initial tab from Django view context
    const initialTab = tabsRoot.getAttribute("data-initial-tab") || "notifications";
    switchTab(initialTab);
    renderTracking();
  });
})();
