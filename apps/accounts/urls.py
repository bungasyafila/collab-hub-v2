from django.urls import path

from .admin_views import user_management, user_management_detail, user_management_edit
from .views import SignInView, SignOutView, SignUpView

urlpatterns = [
    path("register/", SignUpView.as_view(), name="register"),
    path("login/", SignInView.as_view(), name="login"),
    path("logout/", SignOutView.as_view(), name="logout"),
    path("manage/", user_management, name="user-management"),
    path("manage/<int:user_id>/", user_management_detail, name="user-management-detail"),
    path("manage/<int:user_id>/edit/", user_management_edit, name="user-management-edit"),
]
