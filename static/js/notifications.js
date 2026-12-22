/* ==========================================================================
   SCHONO – Notifications & Application Tracking Page Script
   ========================================================================== */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const tabsRoot = document.getElementById("ntTabsRoot");
    if (!tabsRoot) return;

    const S = window.SCHONO;
    const tabNotifBtn = document.getElementById("tabNotificationsBtn");
    const tabTrackBtn = document.getElementById("tabTrackingBtn");
    const notifPane = document.getElementById("notificationsPane");
    const trackPane = document.getElementById("trackingPane");
    const tabUnreadBadge = document.getElementById("tabUnreadBadge");

    let activeNotifType = "all";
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

    /* ---- Notifications Rendering ---- */
    const typeMeta = {
      announcement: { icon: "bi-megaphone-fill", cls: "", label: "Announcement" },
      deadline: { icon: "bi-alarm-fill", cls: "deadline", label: "Deadline" },
      reminder: { icon: "bi-clock-history", cls: "reminder", label: "Reminder" },
      verification: { icon: "bi-patch-check-fill", cls: "verification", label: "Verification" },
      eligibility: { icon: "bi-clipboard2-check-fill", cls: "eligibility", label: "Eligibility" }
    };

    function renderNotifications() {
      const all = S.getNotifications();
      const unread = all.filter(function (n) { return !n.read; }).length;
      tabUnreadBadge.textContent = String(unread);
      tabUnreadBadge.style.display = unread > 0 ? "inline-block" : "none";

      const list = activeNotifType === "all" ? all : all.filter(function (n) { return n.type === activeNotifType; });
      const box = document.getElementById("notificationsList");
      if (!list.length) {
        box.innerHTML = '<div class="schono-card p-4 text-center text-muted-schono">No notifications found in this category.</div>';
        return;
      }

      box.innerHTML = list.map(function (n) {
        const meta = typeMeta[n.type] || typeMeta.announcement;
        return (
          '<article class="notif-card ' + (n.read ? "" : "unread") + '">' +
            '<div class="notif-type-icon ' + meta.cls + '"><i class="bi ' + meta.icon + '"></i></div>' +
            '<div class="flex-grow-1 min-w-0">' +
              '<div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-1">' +
                '<div class="d-flex align-items-center gap-2 flex-wrap">' +
                  '<h2 class="h6 fw-bold mb-0">' + S.escapeHtml(n.title) + '</h2>' +
                  '<span class="schono-badge badge-neutral-soft py-0">' + meta.label + '</span>' +
                  (n.read ? "" : '<span class="schono-badge badge-primary-soft py-0">Unread</span>') +
                '</div>' +
                '<span class="small text-muted-schono">' + S.escapeHtml(S.formatDate(n.date)) + '</span>' +
              '</div>' +
              '<p class="small text-muted-schono mb-2">' + S.escapeHtml(n.message) + '</p>' +
              '<div class="d-flex flex-wrap gap-2">' +
                (n.scholarshipId
                  ? '<a href="' + S.getScholarshipDetailUrl(n.scholarshipId) + '" class="btn btn-schono-soft btn-sm py-1 px-2">View Scholarship</a>'
                  : "") +
                (n.read
                  ? ""
                  : '<button type="button" class="btn btn-schono-ghost btn-sm py-1 px-2 js-mark-read" data-id="' + n.id + '"><i class="bi bi-check2"></i> Mark as read</button>') +
              '</div>' +
            '</div>' +
          '</article>'
        );
      }).join("");
    }

    document.getElementById("notifFilterPills").addEventListener("click", function (e) {
      const btn = e.target.closest(".notif-filter-pill");
      if (!btn) return;
      document.querySelectorAll(".notif-filter-pill").forEach(function (p) { p.classList.remove("active"); });
      btn.classList.add("active");
      activeNotifType = btn.getAttribute("data-type");
      renderNotifications();
    });

    document.getElementById("notificationsList").addEventListener("click", function (e) {
      const btn = e.target.closest(".js-mark-read");
      if (!btn) return;
      S.markNotificationRead(btn.getAttribute("data-id"));
      renderNotifications();
      S.showToast("Notification marked as read.", "success");
    });

    document.getElementById("markAllNotifsReadBtn").addEventListener("click", function () {
      S.markAllNotificationsRead();
      renderNotifications();
      S.showToast("All notifications marked as read.", "success");
    });

    document.addEventListener("schono:notifications-updated", renderNotifications);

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
    renderNotifications();
    renderTracking();
  });
})();
