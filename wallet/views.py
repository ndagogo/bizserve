from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Wallet, Transaction, WithdrawalRequest, WithdrawalMethod
from .forms import WithdrawalRequestForm, WithdrawalMethodForm
from django.utils import timezone


@login_required
def wallet_detail(request):
    """Display user's wallet and transaction history"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    transactions = wallet.transactions.all()[:20]  # Last 20 transactions
    
    context = {
        'wallet': wallet,
        'transactions': transactions,
    }
    return render(request, 'wallet/wallet_detail.html', context)

@login_required
def transaction_history(request):
    """Display full transaction history"""
    wallet = get_object_or_404(Wallet, user=request.user)
    transactions = wallet.transactions.all()
    
    context = {
        'wallet': wallet,
        'transactions': transactions,
    }
    return render(request, 'wallet/transaction_history.html', context)


@login_required
def wallet_detail(request):
    """Display user's wallet and transaction history"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    transactions = wallet.transactions.all()[:20]
    withdrawal_requests = wallet.user.withdrawals.all()[:5]
    
    # Calculate transaction counts
    credit_count = wallet.transactions.filter(transaction_type='credit').count()
    debit_count = wallet.transactions.filter(transaction_type='debit').count()
    
    context = {
        'wallet': wallet,
        'transactions': transactions,
        'withdrawal_requests': withdrawal_requests,
        'credit_count': credit_count,
        'debit_count': debit_count,
    }
    return render(request, 'wallet/wallet_detail.html', context)

@login_required
def withdrawal_request(request):
    """Handle withdrawal requests"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = WithdrawalRequestForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Create withdrawal request
                    withdrawal = form.save(commit=False)
                    withdrawal.user = request.user
                    
                    # Save method-specific details
                    method_type = withdrawal.withdrawal_method.withdrawal_type
                    if method_type == 'bank':
                        withdrawal.bank_name = form.cleaned_data['bank_name']
                        withdrawal.account_number = form.cleaned_data['account_number']
                        withdrawal.account_name = form.cleaned_data['account_name']
                    elif method_type == 'paypal':
                        withdrawal.paypal_email = form.cleaned_data['paypal_email']
                    elif method_type == 'crypto':
                        withdrawal.crypto_wallet = form.cleaned_data['crypto_wallet']
                    elif method_type == 'mobile_money':
                        withdrawal.mobile_number = form.cleaned_data['mobile_number']
                    
                    withdrawal.save()
                    
                    # Deduct amount from wallet immediately
                    wallet.debit(
                        amount=withdrawal.amount,
                        description=f"Withdrawal request #{withdrawal.id} - {withdrawal.withdrawal_method.name}",
                        task=None
                    )
                    
                    messages.success(
                        request, 
                        f"Withdrawal request submitted successfully! "
                        f"Net amount: ${withdrawal.net_amount} "
                        f"(Fee: ${withdrawal.fee})"
                    )
                    return redirect('wallet:wallet_detail')
                    
            except Exception as e:
                messages.error(request, f"Withdrawal failed: {str(e)}")
    else:
        form = WithdrawalRequestForm(user=request.user)
    
    # Get active withdrawal methods for display
    withdrawal_methods = WithdrawalMethod.objects.filter(is_active=True)
    
    context = {
        'form': form,
        'wallet': wallet,
        'withdrawal_methods': withdrawal_methods,
    }
    return render(request, 'wallet/withdrawal_request.html', context)

@login_required
def withdrawal_history(request):
    """Display user's withdrawal history"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    withdrawals = wallet.user.withdrawals.all()
    
    context = {
        'wallet': wallet,
        'withdrawals': withdrawals,
    }
    return render(request, 'wallet/withdrawal_history.html', context)

@login_required
def cancel_withdrawal(request, withdrawal_id):
    """Cancel a pending withdrawal request"""
    withdrawal = get_object_or_404(WithdrawalRequest, id=withdrawal_id, user=request.user)
    
    if not withdrawal.can_cancel():
        messages.error(request, "This withdrawal cannot be cancelled.")
        return redirect('wallet:withdrawal_history')
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Refund amount to wallet
                wallet, created = Wallet.objects.get_or_create(user=request.user)
                wallet.credit(
                    amount=withdrawal.amount,
                    description=f"Withdrawal cancellation #{withdrawal.id}",
                    task=None
                )
                
                # Update withdrawal status
                withdrawal.status = 'cancelled'
                withdrawal.save()
                
                messages.success(request, "Withdrawal cancelled successfully. Amount refunded to your wallet.")
                return redirect('wallet:withdrawal_history')
                
        except Exception as e:
            messages.error(request, f"Cancellation failed: {str(e)}")
    
    context = {'withdrawal': withdrawal}
    return render(request, 'wallet/cancel_withdrawal.html', context)

# Admin views for withdrawal management
@login_required
def admin_withdrawal_list(request):
    """Admin view to manage withdrawal requests"""
    if request.user.user_type not in ['super_admin', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('wallet:wallet_detail')
    
    withdrawals = WithdrawalRequest.objects.all()
    status_filter = request.GET.get('status')
    
    if status_filter:
        withdrawals = withdrawals.filter(status=status_filter)
    
    context = {
        'withdrawals': withdrawals,
        'current_status': status_filter,
    }
    return render(request, 'wallet/admin_withdrawal_list.html', context)

@login_required
def admin_withdrawal_detail(request, withdrawal_id):
    """Admin view for withdrawal request details"""
    if request.user.user_type not in ['super_admin', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('wallet:wallet_detail')
    
    withdrawal = get_object_or_404(WithdrawalRequest, id=withdrawal_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        admin_notes = request.POST.get('admin_notes', '')
        
        if new_status in dict(WithdrawalRequest.STATUS_CHOICES):
            withdrawal.status = new_status
            withdrawal.admin_notes = admin_notes
            
            if new_status == 'completed':
                withdrawal.processed_at = timezone.now()
            
            withdrawal.save()
            messages.success(request, f"Withdrawal status updated to {withdrawal.get_status_display()}.")
        
        return redirect('wallet:admin_withdrawal_detail', withdrawal_id=withdrawal.id)
    
    context = {'withdrawal': withdrawal}
    return render(request, 'wallet/admin_withdrawal_detail.html', context)

@login_required
def admin_withdrawal_methods(request):
    """Admin view to manage withdrawal methods"""
    if request.user.user_type not in ['super_admin', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('wallet:wallet_detail')
    
    methods = WithdrawalMethod.objects.all()
    
    if request.method == 'POST':
        form = WithdrawalMethodForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Withdrawal method created successfully.")
            return redirect('wallet:admin_withdrawal_methods')
    else:
        form = WithdrawalMethodForm()
    
    context = {
        'methods': methods,
        'form': form,
    }
    return render(request, 'wallet/admin_withdrawal_methods.html', context)

@login_required
def admin_edit_withdrawal_method(request, method_id):
    """Admin view to edit withdrawal methods"""
    if request.user.user_type not in ['super_admin', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('wallet:wallet_detail')
    
    method = get_object_or_404(WithdrawalMethod, id=method_id)
    
    if request.method == 'POST':
        form = WithdrawalMethodForm(request.POST, instance=method)
        if form.is_valid():
            form.save()
            messages.success(request, "Withdrawal method updated successfully.")
            return redirect('wallet:admin_withdrawal_methods')
    else:
        form = WithdrawalMethodForm(instance=method)
    
    context = {
        'method': method,
        'form': form,
    }
    return render(request, 'wallet/admin_edit_withdrawal_method.html', context)