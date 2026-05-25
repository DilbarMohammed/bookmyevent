from django.urls import path

from . import views

app_name = 'event'

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('events/', views.event_list, name='event_list'),
    path('events/create/', views.create_event, name='create_event'),
    path('events/<slug:slug>/', views.event_detail, name='event_detail'),
    path('events/<slug:slug>/book/', views.book_event, name='book_event'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/bookings/', views.dashboard_bookings, name='dashboard_bookings'),
    path('dashboard/profile/edit/', views.edit_profile, name='edit_profile'),
    path('organizer/dashboard/', views.organizer_dashboard, name='organizer_dashboard'),
    path('organizer/events/add/', views.organizer_event_create, name='organizer_event_create'),
    path('organizer/events/<slug:slug>/edit/', views.organizer_event_edit, name='organizer_event_edit'),
    path('organizer/events/<slug:slug>/delete/', views.organizer_event_delete, name='organizer_event_delete'),
    path('organizer/bookings/', views.organizer_bookings, name='organizer_bookings'),
    path('organizer/profile/', views.organizer_profile, name='organizer_profile'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('bookings/<int:booking_id>/confirmation/', views.booking_confirmation, name='booking_confirmation'),
    path('bookings/<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('profile/', views.profile, name='profile'),
]
