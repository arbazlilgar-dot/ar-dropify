from django.core.exceptions import PermissionDenied
from functools import wraps
from django.shortcuts import render, redirect
from django.core.exceptions import PermissionDenied
from django.urls import reverse

def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(reverse('dashboard_login'))
        if not (request.user.is_staff or request.user.is_superuser):
            return render(request, 'dashboard/403.html', status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped_view
