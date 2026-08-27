"""
core/decorators.py
Reusable role-based access control decorators.
"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def _get_profile(user):
    try:
        return user.profile
    except Exception:
        return None


def teacher_required(view_func):
    """Allow only authenticated teachers. Redirect students to student dashboard."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        profile = _get_profile(request.user)
        if profile and profile.is_teacher:
            return view_func(request, *args, **kwargs)
        messages.error(request, 'This section is for teachers only.')
        return redirect('student_dashboard')
    return wrapper


def student_required(view_func):
    """Allow only authenticated students. Redirect teachers to their dashboard."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        profile = _get_profile(request.user)
        if profile and profile.is_student:
            return view_func(request, *args, **kwargs)
        messages.error(request, 'This section is for students only.')
        return redirect('teacher_dashboard')
    return wrapper


def login_and_role_required(view_func):
    """Any authenticated user (student or teacher)."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper
