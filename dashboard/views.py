from django.shortcuts import render
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required

def home(request):
    """Redirect to appropriate dashboard based on user role"""
    if request.user.is_authenticated:
        return HttpResponseRedirect('/dashboard/')
    else:
        return HttpResponseRedirect('/accounts/login/')

@login_required
def dashboard(request):
    """Premium dashboard view with role-based content"""
    user = request.user
    context = {
        'user': user,
    }
    
    # Add role-specific context
    if user.user_type == 'super_admin':
        context.update({
            'dashboard_type': 'super_admin',
            'dashboard_title': 'Super Admin Dashboard',
        })
    elif user.user_type == 'admin':
        context.update({
            'dashboard_type': 'admin', 
            'dashboard_title': 'Admin Dashboard',
        })
    elif user.user_type == 'staff':
        context.update({
            'dashboard_type': 'staff',
            'dashboard_title': 'Staff Dashboard',
        })
    elif user.user_type == 'partner':
        context.update({
            'dashboard_type': 'partner',
            'dashboard_title': 'Partner Portal',
        })
    
    return render(request, 'dashboard/premium.html', context)