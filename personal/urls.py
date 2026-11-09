from django.urls import path
from . import views

app_name = 'personal'

urlpatterns = [
    path('', views.lista_musicos, name='lista'),
    path('crear/', views.crear_musico, name='crear'),
    path('importar-whatsapp/', views.importar_whatsapp, name='importar_whatsapp'),
    path('<int:musico_id>/liquidar/', views.liquidar_musico, name='liquidar'),
    path('<int:musico_id>/subir-justificante/', views.subir_justificante_musico, name='subir_justificante'),
    path('<int:musico_id>/eliminar/', views.eliminar_musico, name='eliminar'),
]
