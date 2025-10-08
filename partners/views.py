from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def partner_dashboard(request):
    return render(request, 'partners/dashboard.html')