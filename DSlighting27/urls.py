from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from core import views
from core import views_karyawan
from core.reports import report_preview

urlpatterns = [
    # ============================================================================
    # CUSTOM ADMIN URLs - MUST BE BEFORE admin.site.urls
    # ============================================================================
    # Admin report URLs (must be above admin/ to avoid catch-all pattern)
    path('admin/reports/preview/', report_preview, name='report_preview'),
    
    # ============================================================================
    # STANDARD ADMIN URL
    # ============================================================================
    path('admin/', admin.site.urls),
    
    # ============================================================================
    # OPERATIONAL STAFF URLs
    # ============================================================================
    path('operasional/login/', views_karyawan.karyawan_login, name='karyawan_login'),
    path('operasional/dashboard/', views_karyawan.karyawan_dashboard, name='karyawan_dashboard'),
    path('operasional/update-status/<int:penyewaan_id>/', views_karyawan.karyawan_update_status, name='karyawan_update_status'),
    path('operasional/logout/', views_karyawan.karyawan_logout, name='karyawan_logout'),
    
    # ============================================================================
    # FRONTEND URLs
    # ============================================================================
    path('', views.landing_page, name='landing_page'),
    path('login/', views.login_view, name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='landing_page'), name='logout'),
    path('register/', views.register_view, name='register'),
    path('dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('profile/update/', views.update_profile_view, name='update_profile'), 
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('booking/<int:paket_id>/', views.booking_view, name='booking'),
    path('upload-payment/<int:penyewaan_id>/', views.upload_payment_view, name='upload_payment'),
    
    # ============================================================================
    # API URLs
    # ============================================================================
    path('api/notifications/', views.notifications_api, name='notifications_api'),
    path('api/notifications/<int:notification_id>/mark-as-read/', views.mark_notification_as_read, name='mark_notification_as_read'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)