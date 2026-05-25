from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Sum
from django.utils.html import format_html

from .models import Booking, Event, User


admin.site.site_header = 'BookMyEvent Administration'
admin.site.site_title = 'BookMyEvent Admin'
admin.site.index_title = 'Manage Events, Bookings, and Users'


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = [
        'username',
        'email',
        'phone',
        'role',
        'is_staff',
        'is_active',
        'date_joined',
    ]
    list_filter = ['role', 'is_staff', 'is_active', 'date_joined']
    search_fields = ['username', 'email', 'phone', 'first_name', 'last_name']
    ordering = ['username']
    list_per_page = 25
    readonly_fields = ['date_joined', 'last_login', 'profile_image_preview']

    fieldsets = UserAdmin.fieldsets + (
        (
            'BookMyEvent Profile',
            {
                'fields': (
                    'phone',
                    'address',
                    'profile_image',
                    'profile_image_preview',
                    'role',
                )
            },
        ),
    )

    def profile_image_preview(self, obj):
        if obj.profile_image:
            return format_html(
                '<img src="{}" style="width:80px;height:80px;object-fit:cover;border-radius:6px;" />',
                obj.profile_image.url,
            )
        return 'No profile image'

    profile_image_preview.short_description = 'Profile image preview'


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'category',
        'venue',
        'date',
        'time',
        'price',
        'available_seats',
        'total_bookings',
        'total_tickets_booked',
        'image_preview',
        'organizer',
    ]
    list_filter = ['category', 'date', 'venue', 'created_at']
    search_fields = [
        'title',
        'slug',
        'venue',
        'category',
        'organizer__username',
        'organizer__email',
    ]
    ordering = ['date', 'time']
    list_per_page = 20
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = [
        'created_at',
        'image_preview',
        'total_bookings',
        'total_tickets_booked',
        'total_revenue',
    ]
    date_hierarchy = 'date'

    fieldsets = (
        (
            'Basic Event Details',
            {
                'fields': (
                    'title',
                    'slug',
                    'description',
                    'category',
                    'organizer',
                )
            },
        ),
        (
            'Schedule and Venue',
            {
                'fields': (
                    'venue',
                    'date',
                    'time',
                )
            },
        ),
        (
            'Seats and Pricing',
            {
                'fields': (
                    'total_seats',
                    'available_seats',
                    'price',
                )
            },
        ),
        (
            'Image',
            {
                'fields': (
                    'image',
                    'image_preview',
                )
            },
        ),
        (
            'Booking Statistics',
            {
                'fields': (
                    'total_bookings',
                    'total_tickets_booked',
                    'total_revenue',
                )
            },
        ),
        (
            'System Information',
            {
                'fields': ('created_at',),
                'classes': ('collapse',),
            },
        ),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('organizer').prefetch_related('bookings')

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width:90px;height:60px;object-fit:cover;border-radius:6px;" />',
                obj.image.url,
            )
        return 'No image'

    def total_bookings(self, obj):
        return obj.bookings.count()

    def total_tickets_booked(self, obj):
        return obj.bookings.aggregate(total=Sum('tickets'))['total'] or 0

    def total_revenue(self, obj):
        return obj.bookings.aggregate(total=Sum('total_price'))['total'] or 0

    image_preview.short_description = 'Image'
    total_bookings.short_description = 'Bookings'
    total_tickets_booked.short_description = 'Tickets booked'
    total_revenue.short_description = 'Revenue'


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'user',
        'event',
        'tickets',
        'total_price',
        'booking_status',
        'booking_date',
    ]
    list_filter = ['booking_status', 'booking_date', 'event__category', 'event__date']
    search_fields = [
        'user__username',
        'user__email',
        'event__title',
        'event__venue',
    ]
    ordering = ['-booking_date']
    list_per_page = 25
    readonly_fields = ['total_price', 'booking_date']
    date_hierarchy = 'booking_date'
    autocomplete_fields = ['user', 'event']

    fieldsets = (
        (
            'Booking Details',
            {
                'fields': (
                    'user',
                    'event',
                    'tickets',
                    'booking_status',
                )
            },
        ),
        (
            'Payment and Date',
            {
                'fields': (
                    'total_price',
                    'booking_date',
                )
            },
        ),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('user', 'event')
