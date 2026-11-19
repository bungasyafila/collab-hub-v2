from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from .admin_views import user_management, user_management_detail, user_management_edit
from .views import SignInView, SignOutView, SignUpView

urlpatterns = [
    path("register/", SignUpView.as_view(), name="register"),
    path("login/", SignInView.as_view(), name="login"),
    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="accounts/password_reset.html",
        email_template_name="accounts/password_reset_email.html",
        subject_template_name="accounts/password_reset_subject.txt",
        success_url=reverse_lazy("password-reset-done"),
    ), name="password-reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/password_reset_done.html",
    ), name="password-reset-done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/password_reset_confirm.html",
        success_url=reverse_lazy("password-reset-complete"),
    ), name="password-reset-confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(
        template_name="accounts/password_reset_complete.html",
    ), name="password-reset-complete"),
    path("logout/", SignOutView.as_view(), name="logout"),
    path("manage/", user_management, name="user-management"),
    path("manage/<int:user_id>/", user_management_detail, name="user-management-detail"),
    path("manage/<int:user_id>/edit/", user_management_edit, name="user-management-edit"),
]
