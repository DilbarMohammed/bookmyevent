from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import organizer_required
from .forms import (
    BookingForm,
    EventFilterForm,
    EventForm,
    UserLoginForm,
    UserProfileForm,
    UserRegistrationForm,
)
from .models import Booking, Event


def get_safe_redirect_url(request):
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return None


def home(request):
    events = Event.objects.select_related('organizer').filter(date__gte=timezone.localdate())
    featured_events = events.order_by('-created_at')[:3]
    upcoming_events = events.order_by('date', 'time')[:6]
    context = {
        'featured_events': featured_events,
        'upcoming_events': upcoming_events,
    }
    return render(request, 'event/home.html', context)


def event_list(request):
    events = Event.objects.select_related('organizer').filter(date__gte=timezone.localdate())
    filter_form = EventFilterForm(request.GET)

    if filter_form.is_valid():
        query = filter_form.cleaned_data.get('q')
        category = filter_form.cleaned_data.get('category')

        if query:
            events = events.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(venue__icontains=query)
                | Q(organizer__username__icontains=query)
            )

        if category:
            events = events.filter(category=category)

    paginator = Paginator(events.order_by('date', 'time'), 6)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'events': page_obj,
        'page_obj': page_obj,
        'filter_form': filter_form,
        'selected_category': request.GET.get('category', ''),
        'search_query': request.GET.get('q', ''),
    }
    return render(request, 'event/event_list.html', context)


def event_detail(request, slug):
    event = get_object_or_404(Event.objects.select_related('organizer'), slug=slug)
    form = BookingForm(event=event)
    existing_booking = None

    if request.user.is_authenticated:
        existing_booking = Booking.objects.filter(
            user=request.user,
            event=event,
            booking_status__in=Booking.ACTIVE_STATUSES,
        ).first()

    context = {
        'event': event,
        'form': form,
        'existing_booking': existing_booking,
    }
    return render(request, 'event/event_detail.html', context)


def login_view(request):
    if request.user.is_authenticated:
        messages.info(request, 'You are already logged in.')
        return redirect('event:event_list')

    redirect_url = get_safe_redirect_url(request)

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data['remember_me']
            user = authenticate(request, username=username, password=password)

            if user is not None:
                login(request, user)
                if remember_me:
                    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
                else:
                    request.session.set_expiry(0)

                messages.success(request, 'You have logged in successfully.')
                return redirect(redirect_url or 'event:event_list')

            messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm()

    return render(request, 'event/login.html', {'form': form, 'next': redirect_url or ''})


def register(request):
    if request.user.is_authenticated:
        messages.info(request, 'You are already logged in.')
        return redirect('event:event_list')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            request.session.set_expiry(0)
            messages.success(request, 'Your account has been created successfully.')
            return redirect('event:event_list')
    else:
        form = UserRegistrationForm()

    return render(request, 'event/register.html', {'form': form})


@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You have logged out successfully.')
    return redirect('event:home')


@login_required
@require_POST
def book_event(request, slug):
    event = get_object_or_404(Event.objects.select_related('organizer'), slug=slug)

    form = BookingForm(request.POST, event=event)
    if not form.is_valid():
        return render(request, 'event/event_detail.html', {'event': event, 'form': form})

    tickets = form.cleaned_data['tickets']
    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=event.pk)

        already_booked = Booking.objects.select_for_update().filter(
            user=request.user,
            event=event,
            booking_status__in=Booking.ACTIVE_STATUSES,
        ).exists()
        if already_booked:
            messages.error(request, 'You already have an active booking for this event.')
            return redirect(event)

        if not event.can_book(tickets):
            messages.error(request, 'Sorry, those seats were just booked by someone else.')
            return redirect(event)

        booking = Booking.objects.create(user=request.user, event=event, tickets=tickets)
        event.reduce_available_seats(tickets)

    messages.success(request, 'Your booking has been confirmed.')
    return redirect('event:booking_confirmation', booking_id=booking.id)


@login_required
def my_bookings(request):
    bookings = Booking.objects.select_related('event', 'event__organizer').filter(user=request.user)
    return render(request, 'event/my_bookings.html', {'bookings': bookings})


@login_required
def dashboard(request):
    bookings = Booking.objects.select_related('event', 'event__organizer').filter(user=request.user)
    booking_totals = bookings.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(booking_status__in=Booking.ACTIVE_STATUSES)),
        cancelled=Count('id', filter=Q(booking_status='cancelled')),
    )
    upcoming_bookings = bookings.filter(
        booking_status__in=Booking.ACTIVE_STATUSES,
        event__date__gte=timezone.localdate(),
    ).order_by('event__date', 'event__time')[:5]

    context = {
        'total_bookings': booking_totals['total'] or 0,
        'active_bookings': booking_totals['active'] or 0,
        'cancelled_bookings': booking_totals['cancelled'] or 0,
        'upcoming_bookings': upcoming_bookings,
    }
    return render(request, 'event/dashboard/dashboard.html', context)


@login_required
def dashboard_bookings(request):
    bookings = Booking.objects.select_related('event', 'event__organizer').filter(user=request.user)
    return render(request, 'event/dashboard/bookings.html', {'bookings': bookings})


@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('event:dashboard')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'event/dashboard/edit_profile.html', {'form': form})


@login_required
def booking_confirmation(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related('event', 'event__organizer'),
        id=booking_id,
        user=request.user,
    )
    return render(request, 'event/booking_confirmation.html', {'booking': booking})


@login_required
@require_POST
def cancel_booking(request, booking_id):
    with transaction.atomic():
        booking = get_object_or_404(
            Booking.objects.select_for_update().select_related('event'),
            id=booking_id,
            user=request.user,
        )

        if not booking.can_cancel:
            messages.error(request, 'This booking is already cancelled.')
            return redirect('event:dashboard_bookings')

        event = Event.objects.select_for_update().get(pk=booking.event.pk)
        event.restore_available_seats(booking.tickets)
        booking.cancel()

    messages.success(request, 'Your booking has been cancelled and seats were restored.')
    return redirect('event:dashboard_bookings')


@login_required
def profile(request):
    bookings_count = request.user.bookings.count()
    organized_events_count = request.user.organized_events.count()
    context = {
        'bookings_count': bookings_count,
        'organized_events_count': organized_events_count,
    }
    return render(request, 'event/profile.html', context)


@login_required
def create_event(request):
    return organizer_event_create(request)


@organizer_required
def organizer_dashboard(request):
    organizer_events = Event.objects.filter(organizer=request.user)
    organizer_bookings = Booking.objects.select_related('event', 'user').filter(event__organizer=request.user)
    event_totals = organizer_events.aggregate(
        total=Count('id'),
        upcoming=Count('id', filter=Q(date__gte=timezone.localdate())),
    )
    booking_totals = organizer_bookings.aggregate(
        total=Count('id'),
        confirmed=Count('id', filter=Q(booking_status='confirmed')),
        tickets=Sum('tickets', filter=Q(booking_status='confirmed')),
        revenue=Sum('total_price', filter=Q(booking_status='confirmed')),
    )
    upcoming_events = organizer_events.filter(date__gte=timezone.localdate()).order_by('date', 'time')[:5]
    recent_bookings = organizer_bookings.order_by('-booking_date')[:6]

    context = {
        'total_events': event_totals['total'] or 0,
        'upcoming_events_count': event_totals['upcoming'] or 0,
        'total_bookings': booking_totals['total'] or 0,
        'confirmed_bookings': booking_totals['confirmed'] or 0,
        'tickets_sold': booking_totals['tickets'] or 0,
        'total_revenue': booking_totals['revenue'] or 0,
        'upcoming_events': upcoming_events,
        'recent_bookings': recent_bookings,
    }
    return render(request, 'event/organizer/dashboard.html', context)


@organizer_required
def organizer_event_create(request):
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.organizer = request.user
            event.save()
            messages.success(request, 'Event created successfully.')
            return redirect('event:organizer_dashboard')
    else:
        form = EventForm()

    return render(request, 'event/organizer/event_form.html', {'form': form, 'title': 'Add Event'})


@organizer_required
def organizer_event_edit(request, slug):
    event = get_object_or_404(Event, slug=slug, organizer=request.user)

    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, 'Event updated successfully.')
            return redirect('event:organizer_dashboard')
    else:
        form = EventForm(instance=event)

    return render(request, 'event/organizer/event_form.html', {'form': form, 'event': event, 'title': 'Edit Event'})


@organizer_required
def organizer_event_delete(request, slug):
    event = get_object_or_404(Event, slug=slug, organizer=request.user)
    active_bookings = event.bookings.filter(booking_status__in=Booking.ACTIVE_STATUSES).count()

    if request.method == 'POST':
        if active_bookings:
            messages.error(request, 'This event has active bookings and cannot be deleted.')
            return redirect('event:organizer_dashboard')

        event.delete()
        messages.success(request, 'Event deleted successfully.')
        return redirect('event:organizer_dashboard')

    return render(
        request,
        'event/organizer/event_confirm_delete.html',
        {'event': event, 'active_bookings': active_bookings},
    )


@organizer_required
def organizer_bookings(request):
    bookings = Booking.objects.select_related('event', 'user').filter(event__organizer=request.user)
    event_stats = Event.objects.filter(organizer=request.user).annotate(
        booking_count=Count('bookings', filter=Q(bookings__booking_status='confirmed')),
        tickets_sold=Sum('bookings__tickets', filter=Q(bookings__booking_status='confirmed')),
        revenue=Sum('bookings__total_price', filter=Q(bookings__booking_status='confirmed')),
    )
    context = {
        'bookings': bookings,
        'event_stats': event_stats,
        'total_revenue': bookings.filter(booking_status='confirmed').aggregate(total=Sum('total_price'))['total'] or 0,
    }
    return render(request, 'event/organizer/bookings.html', context)


@organizer_required
def organizer_profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Organizer profile updated successfully.')
            return redirect('event:organizer_profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'event/organizer/profile.html', {'form': form})
