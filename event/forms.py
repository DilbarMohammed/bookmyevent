from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Booking, Event, User


class UserRegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'address', 'profile_image', 'password1', 'password2']
        labels = {
            'username': 'Username',
            'email': 'Email address',
            'phone': 'Phone number',
            'address': 'Address',
            'profile_image': 'Profile image',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class UserLoginForm(forms.Form):
    username = forms.CharField(
        label='Username',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your username',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        }),
    )
    remember_me = forms.BooleanField(
        label='Remember me',
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'address', 'profile_image']
        labels = {
            'first_name': 'First name',
            'last_name': 'Last name',
            'email': 'Email address',
            'phone': 'Phone number',
            'address': 'Address',
            'profile_image': 'Profile image',
        }
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class EventFilterForm(forms.Form):
    q = forms.CharField(
        label='Search',
        required=False,
        widget=forms.SearchInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by title, venue, organizer',
        }),
    )
    category = forms.ChoiceField(
        label='Category',
        required=False,
        choices=[('', 'All categories')] + list(Event.CATEGORY_CHOICES),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            'title',
            'description',
            'category',
            'venue',
            'date',
            'time',
            'total_seats',
            'available_seats',
            'price',
            'image',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()
        total_seats = cleaned_data.get('total_seats')
        available_seats = cleaned_data.get('available_seats')

        if total_seats is not None and available_seats is not None:
            if available_seats > total_seats:
                raise forms.ValidationError('Available seats cannot be greater than total seats.')

        return cleaned_data


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['tickets']
        labels = {
            'tickets': 'Number of tickets',
        }
        widgets = {
            'tickets': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'placeholder': 'Enter ticket quantity',
            }),
        }

    def __init__(self, *args, event=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.event = event
        if event:
            self.fields['tickets'].widget.attrs.update({'max': event.available_seats})

    def clean_tickets(self):
        tickets = self.cleaned_data['tickets']
        if self.event and not self.event.can_book(tickets):
            raise forms.ValidationError('Not enough seats are available for this event.')
        return tickets
