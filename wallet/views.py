from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def wallet_detail(request):
    return render(request, 'wallet/detail.html')