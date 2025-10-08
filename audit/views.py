from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def audit_log(request):
    return render(request, 'audit/log.html')