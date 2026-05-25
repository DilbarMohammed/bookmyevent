from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def organizer_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'organizer':
            messages.error(request, 'Only organizers can access the organizer dashboard.')
            return redirect('event:dashboard')
        return view_func(request, *args, **kwargs)

    return wrapper
