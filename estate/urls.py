from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import AdminAuthenticationForm


app_name = "estate"

urlpatterns = [
    path("media/<path:path>", views.serve_media, name="media"),
    path("", views.home, name="home"),
    path(
        "admin4111/login/",
        auth_views.LoginView.as_view(
            template_name="estate/login.html",
            authentication_form=AdminAuthenticationForm,
            redirect_authenticated_user=True,
        ),
        name="admin-login",
    ),
    path("admin4111/logout/", auth_views.LogoutView.as_view(), name="admin-logout"),
    path("admin4111/", views.admin_dashboard, name="admin-dashboard"),
    path("api/public-data/", views.public_data, name="public-data"),
    path("api/admin/listings/", views.admin_listings, name="admin-listings"),
    path(
        "api/admin/listings/<int:listing_id>/",
        views.admin_listing_detail,
        name="admin-listing-detail",
    ),
    path(
        "api/admin/listings/<int:listing_id>/status/",
        views.admin_listing_status,
        name="admin-listing-status",
    ),
    path(
        "api/admin/listings/<int:listing_id>/delete/",
        views.admin_listing_delete,
        name="admin-listing-delete",
    ),
    path(
        "api/admin/settings/",
        views.admin_settings,
        name="admin-settings",
    ),
]
