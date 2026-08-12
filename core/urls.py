from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('message/<int:msg_id>/', views.view_message, name='view_message'),
    path('message/<int:msg_id>/delete/', views.delete_message, name='delete_message'),
    path('profile/', views.update_profile, name='update_profile'),
]
