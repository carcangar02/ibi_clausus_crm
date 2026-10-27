from django.urls import path
from . import views

app_name = 'tesoreria'

urlpatterns = [
    path('', views.panel_tesoreria, name='panel'),
    path('gasto/crear/', views.crear_gasto, name='crear_gasto'),
    path('cobro/<int:cobro_id>/toggle/', views.toggle_cobro_cliente, name='toggle_cobro'),
]
