/* ==========================================================================
   SCHONO – Dashboard & Student Profile Page Scripts
   ==========================================================================
   Dashboard statistics, profile fields, and document statuses are rendered
   authoritatively by Django. This script only provides harmless local visual
   interactions (avatar preview) and never persists student profile data to
   localStorage or intercepts profile form submission.
   */

(function () {
  "use strict";

  /* ---- PAGE 5: Student Profile (local visual preview only) ---- */
  function initProfile() {
    const avatarInput = document.getElementById("profileImageInput");
    const avatar = document.getElementById("profileAvatarLarge");
    if (!avatarInput || !avatar) return;

    avatarInput.addEventListener("change", function () {
      const file = avatarInput.files && avatarInput.files[0];
      if (!file || !file.type.startsWith("image/")) {
        window.SCHONO.showToast("Please select a valid image file (JPG, PNG, or WebP).", "warning");
        return;
      }
      const reader = new FileReader();
      reader.onload = function (ev) {
        avatar.textContent = "";
        avatar.style.backgroundImage = "url('" + ev.target.result + "')";
        avatar.style.backgroundSize = "cover";
        avatar.style.backgroundPosition = "center";
        window.SCHONO.showToast("Profile image updated (local preview).", "success");
      };
      reader.readAsDataURL(file);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initProfile();
  });
})();
