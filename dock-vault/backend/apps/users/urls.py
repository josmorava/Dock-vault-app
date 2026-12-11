from django.urls import path

from . import views, views_account, views_admin, views_data, views_two_factor

urlpatterns = [
    path("login", views.login_view, name="login"),
    path("login/two-factor", views_two_factor.challenge, name="two_factor"),
    path("register", views.register, name="register"),
    path("logout", views.logout_view, name="logout"),
    path("forgot-password", views.forgot_password, name="forgot_password"),
    path("reset-password/<uidb64>/<token>", views.reset_password, name="password_reset"),
    path("settings", views.settings_page, name="settings"),
    path("settings/profile", views.update_profile, name="settings_profile"),
    path("settings/email", views.update_email, name="settings_email"),
    path("settings/password", views.update_password, name="settings_password"),
    path("settings/session", views.update_session_timeout, name="settings_session"),
    path("settings/signup", views.update_signup, name="settings_signup"),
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
    path("settings/two-factor/start", views_two_factor.setup_start, name="two_factor_start"),
    path("settings/two-factor/cancel", views_two_factor.setup_cancel, name="two_factor_cancel"),
    path("settings/two-factor/enable", views_two_factor.setup_confirm, name="two_factor_enable"),
    path("settings/two-factor/disable", views_two_factor.disable, name="two_factor_disable"),
    path(
        "settings/two-factor/recovery", views_two_factor.renew_recovery, name="two_factor_recovery"
    ),
    path("settings/export", views_data.export_data, name="settings_export"),
    path("settings/account/delete", views_data.delete_account, name="settings_delete_account"),
    path("admin-panel/", views_admin.overview, name="admin_panel"),
    path("admin-panel/activity", views_admin.activity_page, name="admin_activity"),
    path("admin-panel/activity.csv", views_admin.activity_csv, name="admin_activity_csv"),
    path("admin-panel/users/<uuid:pk>/suspend", views_admin.set_suspended, name="admin_suspend"),
    path("admin-panel/users/<uuid:pk>/role", views_admin.set_role, name="admin_role"),
    path(
        "admin-panel/users/<uuid:pk>/signout", views_admin.sign_out_everywhere, name="admin_signout"
    ),
    path(
        "admin-panel/users/<uuid:pk>/two-factor",
        views_admin.reset_two_factor,
        name="admin_two_factor",
    ),
    path("admin-panel/users/<uuid:pk>/removal", views_admin.schedule_removal, name="admin_removal"),
    path("terms", views_account.terms_page, name="terms"),
    path("privacy", views_account.privacy_page, name="privacy"),
    path("verify-email", views_account.verify_email, name="verify_email"),
    path(
        "verify-email/<str:token>", views_account.verify_email_confirm, name="verify_email_confirm"
    ),
    path(
        "settings/email/confirm/<str:token>",
        views_account.email_change_confirm,
        name="email_change_confirm",
    ),
    path("settings/email/pending", views_account.email_change_cancel, name="email_change_cancel"),
    path("settings/alerts", views_account.update_alerts, name="settings_alerts"),
    path("security/done/<str:kind>", views_account.security_done, name="security_done"),
    path("security/<str:mode>/<str:token>", views_account.device_alert, name="device_alert"),
    path("notifications/subscribe", views.push_subscribe, name="push_subscribe"),
    path("notifications/unsubscribe", views.push_unsubscribe, name="push_unsubscribe"),
    path("notifications/test", views.push_test, name="push_test"),
]
