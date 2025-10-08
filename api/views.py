from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

@login_required
def task_list_api(request):
    return JsonResponse({'message': 'API endpoint - will implement later'})