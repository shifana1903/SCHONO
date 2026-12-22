from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.views import (
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from .forms import EmailAuthenticationForm, SchonoPasswordResetForm, StudentRegistrationForm


def _auth_context(*, initial_mode="login", login_form=None, signup_form=None):
    return {
        "page_id": "login",
        "page_title": "Login & Sign Up — SCHONO",
        "active_nav": "login",
        "initial_auth_mode": initial_mode,
        "login_form": login_form or EmailAuthenticationForm(),
        "signup_form": signup_form or StudentRegistrationForm(),
    }


def login_view(request):
    """Display and process the login form (real Django authentication)."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = EmailAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            next_url = request.POST.get("next") or request.GET.get("next")
            return redirect(next_url or "dashboard")
        messages.error(request, "Please correct the login details below.")
        context = _auth_context(initial_mode="login", login_form=form)
        return render(request, "login.html", context, status=200)

    context = _auth_context(initial_mode="login")
    context["next"] = request.GET.get("next", "")
    return render(request, "login.html", context)


def signup_view(request):
    """Display and process the student registration form."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully. Welcome to SCHONO!")
            return redirect("student_details")
        messages.error(request, "Please correct the highlighted fields to create your account.")
        context = _auth_context(initial_mode="signup", signup_form=form)
        return render(request, "login.html", context, status=200)

    context = _auth_context(initial_mode="signup")
    return render(request, "login.html", context)


@require_POST
def logout_view(request):
    """Log out the current user (POST-only for CSRF safety)."""
    logout(request)
    messages.info(request, "You have been logged out safely.")
    return redirect("home")


class SchonoPasswordResetView(PasswordResetView):
    template_name = "registration/password_reset_form.html"
    email_template_name = "registration/password_reset_email.txt"
    subject_template_name = "registration/password_reset_subject.txt"
    success_url = reverse_lazy("password_reset_done")
    form_class = SchonoPasswordResetForm

    def form_valid(self, form):
        messages.success(self.request, "If an account exists for that email, a password reset link has been generated.")
        return super().form_valid(form)


class SchonoPasswordResetDoneView(PasswordResetDoneView):
    template_name = "registration/password_reset_done.html"


class SchonoPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("password_reset_complete")


class SchonoPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "registration/password_reset_complete.html"
