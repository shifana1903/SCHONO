/* ==========================================================================
   SCHONO – Authentication Page Interactions (Frontend Demonstration Only)
   ========================================================================== */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const authPage = document.querySelector(".auth-page");
    if (!authPage) return;

    const switcher = document.getElementById("authSwitcher");
    const tabLoginBtn = document.getElementById("tabLoginBtn");
    const tabSignupBtn = document.getElementById("tabSignupBtn");
    const loginPane = document.getElementById("loginFormPane");
    const signupPane = document.getElementById("signupFormPane");
    const forgotPane = document.getElementById("forgotFormPane");
    const alertBox = document.getElementById("authAlert");

    function showAlert(message, type) {
      if (!alertBox) return;
      alertBox.className = "alert py-2 px-3 small mb-3 alert-" + (type === "error" ? "danger" : "success");
      alertBox.innerHTML =
        '<i class="bi ' + (type === "error" ? "bi-exclamation-triangle-fill" : "bi-check-circle-fill") + ' me-2"></i>' +
        window.SCHONO.escapeHtml(message);
      alertBox.classList.remove("d-none");
    }

    function clearAlert() {
      if (!alertBox) return;
      alertBox.classList.add("d-none");
    }

    function setMode(mode) {
      clearAlert();
      loginPane.classList.add("d-none");
      signupPane.classList.add("d-none");
      forgotPane.classList.add("d-none");

      if (mode === "signup") {
        switcher.classList.remove("d-none");
        signupPane.classList.remove("d-none");
        tabLoginBtn.classList.remove("active");
        tabSignupBtn.classList.add("active");
        tabLoginBtn.setAttribute("aria-selected", "false");
        tabSignupBtn.setAttribute("aria-selected", "true");
      } else if (mode === "forgot") {
        switcher.classList.add("d-none");
        forgotPane.classList.remove("d-none");
      } else {
        switcher.classList.remove("d-none");
        loginPane.classList.remove("d-none");
        tabLoginBtn.classList.add("active");
        tabSignupBtn.classList.remove("active");
        tabLoginBtn.setAttribute("aria-selected", "true");
        tabSignupBtn.setAttribute("aria-selected", "false");
      }
    }

    // Mode switching buttons
    tabLoginBtn.addEventListener("click", function () { setMode("login"); });
    tabSignupBtn.addEventListener("click", function () { setMode("signup"); });
    document.getElementById("goToSignupLink").addEventListener("click", function () { setMode("signup"); });
    document.getElementById("goToLoginLink").addEventListener("click", function () { setMode("login"); });
    document.getElementById("showForgotBtn").addEventListener("click", function () { setMode("forgot"); });
    document.getElementById("backToLoginBtn").addEventListener("click", function () { setMode("login"); });

    // Initial mode from Django context (/signup/ vs /login/)
    const initialMode = authPage.getAttribute("data-initial-mode") || "login";
    setMode(initialMode);

    // Password visibility toggles
    document.querySelectorAll(".js-toggle-password").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const input = document.getElementById(btn.getAttribute("data-target"));
        if (!input) return;
        const isPassword = input.type === "password";
        input.type = isPassword ? "text" : "password";
        btn.setAttribute("aria-label", isPassword ? "Hide password" : "Show password");
        btn.innerHTML = '<i class="bi ' + (isPassword ? "bi-eye-slash" : "bi-eye") + '"></i>';
      });
    });

    // Helper email regex
    const isValidEmail = function (v) {
      return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(v || "").trim());
    };

    // LOGIN form submit (frontend demo only)
    const loginForm = document.getElementById("loginForm");
    loginForm.addEventListener("submit", function (e) {
      e.preventDefault();
      clearAlert();
      const email = document.getElementById("loginEmail");
      const pwd = document.getElementById("loginPassword");
      const pwdErr = document.getElementById("loginPasswordError");

      let ok = true;
      if (!isValidEmail(email.value)) {
        email.classList.add("is-invalid");
        ok = false;
      } else {
        email.classList.remove("is-invalid");
      }

      if ((pwd.value || "").length < 6) {
        pwd.classList.add("is-invalid");
        pwdErr.classList.remove("d-none");
        ok = false;
      } else {
        pwd.classList.remove("is-invalid");
        pwdErr.classList.add("d-none");
      }

      if (!ok) {
        showAlert("Please enter a valid email address and a password with at least 6 characters.", "error");
        return;
      }

      try {
        window.localStorage.setItem(window.SCHONO.STORAGE_KEYS.authUser, JSON.stringify({
          email: email.value.trim(),
          remember: document.getElementById("rememberMe").checked,
          loggedInAt: new Date().toISOString()
        }));
      } catch (err) {
        // Ignore storage restrictions
      }

      showAlert("Demo login successful! Redirecting to your Student Dashboard...", "success");
      window.SCHONO.showToast("Signed in (demo mode).", "success");
      setTimeout(function () {
        window.location.href = (window.SCHONO_URLS && window.SCHONO_URLS.dashboard) || "/dashboard/";
      }, 850);
    });

    // SIGN UP form submit (frontend demo only)
    const signupForm = document.getElementById("signupForm");
    signupForm.addEventListener("submit", function (e) {
      e.preventDefault();
      clearAlert();

      const name = document.getElementById("signupName");
      const email = document.getElementById("signupEmail");
      const mobile = document.getElementById("signupMobile");
      const pwd = document.getElementById("signupPassword");
      const confirm = document.getElementById("signupConfirm");
      const terms = document.getElementById("acceptTerms");
      const pwdErr = document.getElementById("signupPasswordError");
      const confirmErr = document.getElementById("signupConfirmError");

      let ok = true;
      if (name.value.trim().length < 2) {
        name.classList.add("is-invalid");
        ok = false;
      } else {
        name.classList.remove("is-invalid");
      }

      if (!isValidEmail(email.value)) {
        email.classList.add("is-invalid");
        ok = false;
      } else {
        email.classList.remove("is-invalid");
      }

      if (!/^[0-9]{10}$/.test(mobile.value.trim())) {
        mobile.classList.add("is-invalid");
        ok = false;
      } else {
        mobile.classList.remove("is-invalid");
      }

      if ((pwd.value || "").length < 6) {
        pwd.classList.add("is-invalid");
        pwdErr.classList.remove("d-none");
        ok = false;
      } else {
        pwd.classList.remove("is-invalid");
        pwdErr.classList.add("d-none");
      }

      if (!confirm.value || confirm.value !== pwd.value) {
        confirm.classList.add("is-invalid");
        confirmErr.classList.remove("d-none");
        ok = false;
      } else {
        confirm.classList.remove("is-invalid");
        confirmErr.classList.add("d-none");
      }

      if (!terms.checked) {
        terms.classList.add("is-invalid");
        ok = false;
      } else {
        terms.classList.remove("is-invalid");
      }

      if (!ok) {
        showAlert("Please correct the highlighted fields to create your demo account.", "error");
        return;
      }

      // Persist basic student details into localStorage demo profile
      window.SCHONO.saveProfile({
        fullName: name.value.trim(),
        email: email.value.trim(),
        mobile: mobile.value.trim()
      });

      showAlert("Demo account created! Redirecting to Student Details & Document Upload...", "success");
      window.SCHONO.showToast("Account created (demo mode).", "success");
      setTimeout(function () {
        window.location.href = (window.SCHONO_URLS && window.SCHONO_URLS.studentDetails) || "/student-details/";
      }, 900);
    });

    // FORGOT PASSWORD form submit (frontend demo only)
    const forgotForm = document.getElementById("forgotForm");
    forgotForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const email = document.getElementById("forgotEmail");
      if (!isValidEmail(email.value)) {
        email.classList.add("is-invalid");
        showAlert("Please enter a valid registered email address.", "error");
        return;
      }
      email.classList.remove("is-invalid");
      showAlert("Simulated reset link sent to " + email.value.trim() + ". (No email is actually dispatched in demo mode.)", "success");
      window.SCHONO.showToast("Password reset link simulated.", "info");
    });
  });
})();
