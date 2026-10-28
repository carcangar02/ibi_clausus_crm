from django.urls import path
from . import views

app_name = 'documentos'

urlpatterns = [
    path('archivo/', views.archivo_documental, name='archivo'),
    path('evento/<int:evento_id>/convocatoria.pdf', views.descargar_pdf_convocatoria, name='pdf_convocatoria'),
    path('evento/<int:evento_id>/memoria.pdf', views.descargar_pdf_memoria, name='pdf_memoria_evento'),
]
