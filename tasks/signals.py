from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib import messages
from .models import Task
from wallet.models import Wallet

@receiver(post_save, sender=Task)
def handle_task_approval_payment(sender, instance, created, **kwargs):
    """Automatically credit staff wallet when task is approved"""
    if not created and instance.status == 'approved':
        # Check if this is a status change to approved
        try:
            old_task = Task.objects.get(id=instance.id)
            if old_task.status != 'approved':  # Only process if status changed to approved
                credit_staff_wallet(instance)
        except Task.DoesNotExist:
            pass

def credit_staff_wallet(task):
    """Credit staff wallet for approved task"""
    try:
        staff_wallet, created = Wallet.objects.get_or_create(user=task.assigned_to)
        
        if task.amount > 0:
            description = f"Payment for completed task: {task.title}"
            staff_wallet.credit(task.amount, description, task)
            
            # Add system note to task
            from .models import TaskComment
            TaskComment.objects.create(
                task=task,
                user=task.assigned_to,
                comment=f"💰 Payment of ${task.amount} credited to {task.assigned_to.get_full_name()}'s wallet for task completion",
                is_system_note=True
            )
            
            return True
    except Exception as e:
        # Log error but don't break the application
        print(f"Error crediting wallet: {e}")
        return False