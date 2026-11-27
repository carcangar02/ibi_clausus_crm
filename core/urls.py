from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include, re_path
from django.conf import settings
from django.views.static import serve
from . import views

urlpatterns = [
    # Autenticación
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Dashboard principal
    path('', views.dashboard, name='dashboard'),

    # Módulos del CRM
    path('eventos/', include('eventos.urls', namespace='eventos')),
    path('musicos/', include('personal.urls', namespace='personal')),
    path('clientes/', include('clientes.urls', namespace='clientes')),
    path('tesoreria/', include('tesoreria.urls', namespace='tesoreria')),
    path('documentos/', include('documentos.urls', namespace='documentos')),

    # Acceso administrativo base
    path('admin/', admin.site.urls),

    # Servir media y static tanto en desarrollo como en producción local/Tailscale
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
]

admin.site.site_header = "IBI CLAUSUS CRM — Dirección de Banda"
admin.site.site_title = "IBI CLAUSUS CRM"
admin.site.index_title = "Panel de Base de Datos"
