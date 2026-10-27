from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import views

urlpatterns = [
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
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

admin.site.site_header = "IBI CLAUSUS CRM — Dirección de Banda"
admin.site.site_title = "IBI CLAUSUS CRM"
admin.site.index_title = "Panel de Base de Datos"
