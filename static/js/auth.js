/* ==========================================================================
   SCHONO — Authentication Page UI (real Django auth)
   - Handles tab/mode switching and password visibility.
   - Does NOT fake authentication; forms submit to Django via POST + CSRF.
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

    function clearAlert() {
      if (!alertBox) return;
      // Keep server-rendered alerts visible on initial load; clear only on user mode switch.
      alertBox.classList.add("d-none");
      alertBox.innerHTML = "";
    }

    function setMode(mode, opts) {
      const options = opts || {};
      if (options.clearAlert) clearAlert();
      if (loginPane) loginPane.classList.add("d-none");
      if (signupPane) signupPane.classList.add("d-none");
      if (forgotPane) forgotPane.classList.add("d-none");

      if (mode === "signup") {
        if (switcher) switcher.classList.remove("d-none");
        if (signupPane) signupPane.classList.remove("d-none");
        if (tabLoginBtn) { tabLoginBtn.classList.remove("active"); tabLoginBtn.setAttribute("aria-selected", "false"); }
        if (tabSignupBtn) { tabSignupBtn.classList.add("active"); tabSignupBtn.setAttribute("aria-selected", "true"); }
      } else if (mode === "forgot") {
        if (switcher) switcher.classList.add("d-none");
        if (forgotPane) forgotPane.classList.remove("d-none");
      } else {
        if (switcher) switcher.classList.remove("d-none");
        if (loginPane) loginPane.classList.remove("d-none");
        if (tabLoginBtn) { tabLoginBtn.classList.add("active"); tabLoginBtn.setAttribute("aria-selected", "true"); }
        if (tabSignupBtn) { tabSignupBtn.classList.remove("active"); tabSignupBtn.setAttribute("aria-selected", "false"); }
      }
    }

    // Mode switching buttons
    if (tabLoginBtn) tabLoginBtn.addEventListener("click", function () { setMode("login", { clearAlert: true }); });
    if (tabSignupBtn) tabSignupBtn.addEventListener("click", function () { setMode("signup", { clearAlert: true }); });

    const goToSignupLink = document.getElementById("goToSignupLink");
    const goToLoginLink = document.getElementById("goToLoginLink");
    const backToLoginBtn = document.getElementById("backToLoginBtn");
    if (goToSignupLink) goToSignupLink.addEventListener("click", function () { setMode("signup", { clearAlert: true }); });
    if (goToLoginLink) goToLoginLink.addEventListener("click", function () { setMode("login", { clearAlert: true }); });
    if (backToLoginBtn) backToLoginBtn.addEventListener("click", function () { setMode("login", { clearAlert: true }); });

    // "Forgot password" is a real link to Django password reset; keep inline-pane fallback if JS-only use is desired.
    const showForgotBtn = document.getElementById("showForgotBtn");
    if (showForgotBtn && showForgotBtn.tagName === "BUTTON") {
      showForgotBtn.addEventListener("click", function () { setMode("forgot", { clearAlert: true }); });
    }

    // Initial mode from server context (/signup/ vs /login/)
    const initialMode = authPage.getAttribute("data-initial-mode") || "login";
    setMode(initialMode, { clearAlert: false });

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
  });
})();
