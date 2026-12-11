from django.urls import path

from . import views

urlpatterns = [
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("forgot-password", views.forgot_password, name="forgot_password"),
    path("reset-password/<uidb64>/<token>", views.reset_password, name="password_reset"),
    path("settings", views.settings_page, name="settings"),
    path("settings/profile", views.update_profile, name="settings_profile"),
    path("settings/email", views.update_email, name="settings_email"),
    path("settings/password", views.update_password, name="settings_password"),
    path("settings/session", views.update_session_timeout, name="settings_session"),
    path("settings/users", views.create_user, name="settings_create_user"),
    path(
        "settings/users/<uuid:pk>/password",
        views.reset_user_password,
        name="settings_reset_password",
    ),
    path(
        "settings/devices/<int:pk>/signout", views.sign_out_device, name="settings_device_signout"
    ),
    path(
        "settings/devices/signout-others",
        views.sign_out_other_devices,
        name="settings_devices_signout",
    ),
    path("notifications/subscribe", views.push_subscribe, name="push_subscribe"),
    path("notifications/unsubscribe", views.push_unsubscribe, name="push_unsubscribe"),
    path("notifications/test", views.push_test, name="push_test"),
]
