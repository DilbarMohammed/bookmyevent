from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


class User(AbstractUser):
    ROLE_CHOICES = (
        ('user', 'User'),
        ('organizer', 'Organizer'),
        ('admin', 'Admin'),
    )

    # Stores the user's contact number.
    phone = models.CharField(max_length=15, blank=True)

    # Stores the user's address for contact or ticketing records.
    address = models.TextField(blank=True)

    # Stores an optional profile photo uploaded by the user.
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)

    # Controls what features the user can access in the system.
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['username']

    def __str__(self):
        return self.username


class Event(models.Model):
    CATEGORY_CHOICES = (
        ('conference', 'Conference'),
        ('concert', 'Concert'),
        ('workshop', 'Workshop'),
        ('sports', 'Sports'),
        ('festival', 'Festival'),
        ('other', 'Other'),
    )

    # Main event name shown to users.
    title = models.CharField(max_length=200)

    # URL-friendly version of the title, generated automatically if empty.
    slug = models.SlugField(max_length=220, unique=True, blank=True, null=True)

    # Full details about the event.
    description = models.TextField()

    # Groups events so users can browse by type.
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='other')

    # Physical or online location of the event.
    venue = models.CharField(max_length=200)

    # Calendar date when the event happens.
    date = models.DateField()

    # Start time of the event.
    time = models.TimeField()

    # Maximum number of tickets available for this event.
    total_seats = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    # Number of tickets still available for booking.
    available_seats = models.PositiveIntegerField(validators=[MinValueValidator(0)])

    # Price for one ticket.
    price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])

    # Optional event image displayed on event pages.
    image = models.ImageField(upload_to='events/', blank=True, null=True)

    # User who created or manages the event.
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events')

    # Timestamp for when this event was added.
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ['date', 'time']
        verbose_name = 'Event'
        verbose_name_plural = 'Events'
        indexes = [
            models.Index(fields=['date', 'category']),
            models.Index(fields=['slug']),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('event:event_detail', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        super().save(*args, **kwargs)

    def clean(self):
        if self.available_seats > self.total_seats:
            raise ValidationError('Available seats cannot be greater than total seats.')

    @property
    def is_available(self):
        return self.available_seats > 0

    def can_book(self, tickets):
        return tickets > 0 and self.available_seats >= tickets

    def reduce_available_seats(self, tickets):
        if not self.can_book(tickets):
            raise ValidationError('Not enough seats are available for this event.')
        self.available_seats -= tickets
        self.save(update_fields=['available_seats'])

    def restore_available_seats(self, tickets):
        self.available_seats = min(self.total_seats, self.available_seats + tickets)
        self.save(update_fields=['available_seats'])

    def _generate_unique_slug(self):
        base_slug = slugify(self.title) or 'event'
        slug = base_slug
        counter = 1

        while Event.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            counter += 1
            slug = f'{base_slug}-{counter}'

        return slug


class Booking(models.Model):
    ACTIVE_STATUSES = ('pending', 'confirmed')

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    )

    # User who booked the event.
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')

    # Event that was booked.
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='bookings')

    # Number of tickets booked by the user.
    tickets = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    # Final booking amount, calculated from tickets and event price.
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    # Current state of the booking.
    booking_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')

    # Timestamp for when this booking was created.
    booking_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-booking_date']
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'
        indexes = [
            models.Index(fields=['booking_status', 'booking_date']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.event.title}"

    @property
    def is_active(self):
        return self.booking_status in self.ACTIVE_STATUSES

    @property
    def can_cancel(self):
        return self.booking_status != 'cancelled'

    def cancel(self):
        self.booking_status = 'cancelled'
        self.save(update_fields=['booking_status'])

    def save(self, *args, **kwargs):
        if self.event_id and self.tickets:
            self.total_price = self.tickets * self.event.price
        super().save(*args, **kwargs)
