from django.urls import path
from . import views

app_name = 'eventos'

urlpatterns = [
    path('', views.lista_eventos, name='lista'),
    path('crear/', views.crear_evento, name='crear'),
    path('<int:evento_id>/', views.detalle_evento, name='detalle'),
    path('<int:evento_id>/editar/', views.editar_evento, name='editar'),
    path('<int:evento_id>/recalcular-dietas/', views.recalcular_dietas, name='recalcular_dietas'),
    path('<int:evento_id>/agregar-musico/', views.agregar_musico, name='agregar_musico'),
    path('<int:evento_id>/agregar-transporte/', views.agregar_transporte, name='agregar_transporte'),
    path('<int:evento_id>/finalizar/', views.finalizar_evento, name='finalizar'),
    path('convocatoria/<int:convocatoria_id>/toggle-confirmacion/', views.toggle_confirmacion, name='toggle_confirmacion'),
    path('convocatoria/<int:convocatoria_id>/toggle-asistencia/', views.toggle_asistencia, name='toggle_asistencia'),
    path('convocatoria/<int:convocatoria_id>/toggle-pago/', views.toggle_pago_dieta, name='toggle_pago_dieta'),
    path('convocatoria/<int:convocatoria_id>/eliminar/', views.eliminar_convocatoria, name='eliminar_convocatoria'),
    path('convocatoria/<int:convocatoria_id>/editar/', views.editar_convocatoria, name='editar_convocatoria'),
    path('transporte/<int:transporte_id>/toggle-pago/', views.toggle_pago_transporte, name='toggle_pago_transporte'),
]
