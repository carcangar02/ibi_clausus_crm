from django.urls import path
from . import views

app_name = 'personal'

urlpatterns = [
    path('', views.lista_musicos, name='lista'),
    path('crear/', views.crear_musico, name='crear'),
    path('<int:musico_id>/liquidar/', views.liquidar_musico, name='liquidar'),
]
