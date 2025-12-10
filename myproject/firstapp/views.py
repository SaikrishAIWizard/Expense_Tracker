from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from .forms import (SignUpForm, OTPVerificationForm, TransactionForm,
                    CategoryForm, FamilyMemberForm, PaymentMethodForm,
                    TransactionTypeForm)
from .models import (OTP, Transaction, Category, FamilyMember,
                     PaymentMethod, TransactionType)
from .utils import create_and_send_otp
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Q

from django.db.models import Sum
from django.http import JsonResponse, HttpResponseForbidden
from django.db.models.functions import TruncMonth, TruncDay
import json
from collections import defaultdict


from django.views.decorators.csrf import csrf_exempt
from .models import UserProfile

@login_required
def get_balance(request):
    # Ensure profile exists
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return JsonResponse({'balance': float(profile.balance), 'debits': float(profile.debits)})

@csrf_exempt
@login_required
def update_balance(request):
    if request.method == "POST":
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        data = json.loads(request.body.decode())
        profile.balance = float(data.get('balance', profile.balance))
        profile.debits = float(data.get('debits', profile.debits))
        profile.save()
        return JsonResponse({"success": True})
    return HttpResponseForbidden()


def home(request):
    return render(request, 'home.html')

def forecast(request):
    return redirect('transaction_list')

# def model_graphs(request):
#     return redirect('transaction_list')


def aggregate_data(transactions):
    # Helper to convert queryset to label-value dict list
    def to_label_value_list(qs, label_field, value_field):
        return [{'label': getattr(item, label_field), 'value': getattr(item, value_field)} for item in qs]

    # Monthly Spending Trend — sum amount grouped by month (last 12 months)
    monthly_data_qs = transactions.annotate(month=TruncMonth('transaction_date')) \
        .values('month') \
        .annotate(amount=Sum('amount')) \
        .order_by('month')
    monthly_spending = [{'date': item['month'].strftime('%Y-%m'), 'amount': float(item['amount'])} for item in monthly_data_qs]

    # Daywise Spending Trend — sum amount grouped by day (last 30 days or full range)
    daywise_data_qs = transactions.annotate(day=TruncDay('transaction_date')) \
        .values('day') \
        .annotate(amount=Sum('amount')) \
        .order_by('day')
    daywise_spending = [{'date': item['day'].strftime('%Y-%m-%d'), 'amount': float(item['amount'])} for item in daywise_data_qs]

    # Transaction Types sum amount grouped by transaction_type__name
    type_data_qs = transactions.values('transaction_type__name') \
        .annotate(value=Sum('amount')) \
        .order_by('transaction_type__name')
    transaction_types = [{'label': item['transaction_type__name'], 'value': float(item['value'])} for item in type_data_qs]

    # Category-wise sum amount grouped by category__name
    category_data_qs = transactions.values('category__name') \
        .annotate(value=Sum('amount')) \
        .order_by('category__name')
    categories = [{'label': item['category__name'], 'value': float(item['value'])} for item in category_data_qs]

    # Family Member spending grouped by family_member__name and category__name (stacked bar chart)
    family_cat_qs = transactions.values('family_member__name', 'category__name') \
        .annotate(value=Sum('amount')) \
        .order_by('family_member__name', 'category__name')
    family_dict = defaultdict(list)
    for item in family_cat_qs:
        family_dict[item['family_member__name']].append({'label': item['category__name'], 'value': float(item['value'])})
    family_members = [{'label': k, 'data': v} for k, v in family_dict.items()]

    # Payment Method distribution
    payment_qs = transactions.values('payment_method__name') \
        .annotate(value=Sum('amount')) \
        .order_by('payment_method__name')
    payment_methods = [{'label': item['payment_method__name'], 'value': float(item['value'])} for item in payment_qs]

    # Status distribution (sum of amount per status)
    status_qs = transactions.values('status') \
        .annotate(value=Sum('amount')) \
        .order_by('status')
    status_map = dict(transactions.model.STATUS_CHOICES) if hasattr(transactions.model, 'STATUS_CHOICES') else {}
    status_distribution = [{'label': status_map.get(item['status'], item['status']), 'value': float(item['value'])} for item in status_qs]

    return {
        'monthly_spending': monthly_spending,
        'daywise_spending': daywise_spending,
        'transaction_types': transaction_types,
        'categories': categories,
        'family_members': family_members,
        'payment_methods': payment_methods,
        'status_distribution': status_distribution,
    }

def model_graphs(request):
    transactions = Transaction.objects.all()
    data_overall = aggregate_data(transactions)

    # Filter for current month
    today = timezone.now().date()
    start_of_month = today.replace(day=1)
    # Filter transactions with transaction_date >= start_of_month and < next month
    # To get next month, increment month safely
    if start_of_month.month == 12:
        next_month = start_of_month.replace(year=start_of_month.year + 1, month=1)
    else:
        next_month = start_of_month.replace(month=start_of_month.month + 1)

    transactions_month = Transaction.objects.filter(
        transaction_date__gte=start_of_month,
        transaction_date__lt=next_month,
    ).order_by('-transaction_date')
    data_month = aggregate_data(transactions_month)

    context = {
        # Overall
        'monthly_spending_json_overall': json.dumps(data_overall['monthly_spending']),
        'transaction_types_json_overall': json.dumps(data_overall['transaction_types']),
        'categories_json_overall': json.dumps(data_overall['categories']),
        'family_members_json_overall': json.dumps(data_overall['family_members']),
        'payment_methods_json_overall': json.dumps(data_overall['payment_methods']),
        'status_distribution_json_overall': json.dumps(data_overall['status_distribution']),
        # This month
        'monthly_spending_json_month': json.dumps(data_month['daywise_spending']),
        'transaction_types_json_month': json.dumps(data_month['transaction_types']),
        'categories_json_month': json.dumps(data_month['categories']),
        'family_members_json_month': json.dumps(data_month['family_members']),
        'payment_methods_json_month': json.dumps(data_month['payment_methods']),
        'status_distribution_json_month': json.dumps(data_month['status_distribution']),
    }

    return render(request, 'firstapp/graph_page.html', context)



def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # Deactivate until OTP verification
            user.save()
            create_and_send_otp(user.email)
            messages.success(request, 'Signup successful. OTP sent to your email. Please verify to activate your account.')
            return redirect('verify_otp')
        else:
            messages.error(request, 'Form is not valid')
    else:
        form = SignUpForm()
    return render(request, 'firstapp/signup.html', {'form': form})


def verify_otp_view(request):
    if request.method == 'POST':
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            otp_code = form.cleaned_data['otp']
            try:
                otp_record = OTP.objects.filter(email=email, code=otp_code, is_verified=False).latest('created_at')
                if otp_record.is_expired():
                    messages.error(request, 'OTP expired. Please request a new OTP by signing up again.')
                else:
                    otp_record.is_verified = True
                    otp_record.save()
                    user = User.objects.get(email=email)
                    user.is_active = True
                    user.save()
                    messages.success(request, 'OTP verified successfully. You can now log in.')
                    return redirect('login')
            except OTP.DoesNotExist:
                messages.error(request, 'Invalid OTP. Please try again.')
    else:
        form = OTPVerificationForm()
    return render(request, 'firstapp/verify_otp.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'firstapp/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def add_transaction(request):
    if request.method == 'POST':
        form = TransactionForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('transaction_list')
    else:
        form = TransactionForm(user=request.user)
    return render(request, 'firstapp/add_transaction.html', {'form': form})

@login_required
def add_transaction(request):
    if request.method == 'POST':
        form = TransactionForm(request.POST, user=request.user)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user = request.user  # assign user if needed
            transaction.save()

            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            amount = transaction.amount
            # assuming transaction_type is 'credit' or 'debit'
            print("transaction.transaction_type",transaction.transaction_type)
            if (str(transaction.transaction_type)).strip() == 'Credit':
                print("check1")
                profile.balance += amount
            else:  # debit transaction
                new_balance = profile.balance - amount
                print('check2')
                if new_balance < 0:
                    profile.debits += -new_balance  # add negative balance to debits
                    profile.balance = 0
                    print("check3")
                else:
                    profile.balance = new_balance
                    print("check4")
            profile.save()

            return redirect('transaction_list')
    else:
        form = TransactionForm(user=request.user)
    return render(request, 'firstapp/add_transaction.html', {'form': form})


#@login_required
# def transaction_list(request):
#     transactions = Transaction.objects.all().order_by('-transaction_date')
#     return render(request, 'firstapp/transaction_list.html', {'transactions': transactions})

@login_required
def transaction_list(request):
    today = timezone.now().date()
    start_of_month = today.replace(day=1)
    # Filter transactions with transaction_date >= start_of_month and < next month
    # To get next month, increment month safely
    if start_of_month.month == 12:
        next_month = start_of_month.replace(year=start_of_month.year + 1, month=1)
    else:
        next_month = start_of_month.replace(month=start_of_month.month + 1)

    transactions = Transaction.objects.filter(
        transaction_date__gte=start_of_month,
        transaction_date__lt=next_month,
    ).order_by('-transaction_date')
    
    return render(request, 'firstapp/transaction_list.html', {'transactions': transactions})


@login_required
def edit_transaction(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk)
    if request.method == 'POST':
        form = TransactionForm(request.POST, instance=transaction, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('transaction_list')
    else:
        form = TransactionForm(instance=transaction, user=request.user)
    return render(request, 'firstapp/edit_transaction.html', {'form': form})


@login_required
def delete_transaction(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk)
    if request.method == 'POST':
        transaction.delete()
        return redirect('transaction_list')
    return render(request, 'firstapp/delete_transaction.html', {'transaction': transaction})


# CRUD views for Category

@login_required
def category_list(request):
    categories = Category.objects.filter(user=request.user)
    return render(request, 'options/category_list.html', {'categories': categories})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('category_list')
    else:
        form = CategoryForm(user=request.user)
    return render(request, 'options/category_form.html', {'form': form})


@login_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category, user=request.user)
    return render(request, 'options/category_form.html', {'form': form})


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        category.delete()
        return redirect('category_list')
    return render(request, 'options/category_confirm_delete.html', {'category': category})


# CRUD views for FamilyMember

@login_required
def familymember_list(request):
    family_members = FamilyMember.objects.filter(user=request.user)
    return render(request, 'options/familymember_list.html', {'family_members': family_members})


@login_required
def familymember_create(request):
    if request.method == 'POST':
        form = FamilyMemberForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('familymember_list')
    else:
        form = FamilyMemberForm(user=request.user)
    return render(request, 'options/familymember_form.html', {'form': form})


@login_required
def familymember_edit(request, pk):
    family_member = get_object_or_404(FamilyMember, pk=pk, user=request.user)
    if request.method == 'POST':
        form = FamilyMemberForm(request.POST, instance=family_member, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('familymember_list')
    else:
        form = FamilyMemberForm(instance=family_member, user=request.user)
    return render(request, 'options/familymember_form.html', {'form': form})


@login_required
def familymember_delete(request, pk):
    family_member = get_object_or_404(FamilyMember, pk=pk, user=request.user)
    if request.method == 'POST':
        family_member.delete()
        return redirect('familymember_list')
    return render(request, 'options/familymember_confirm_delete.html', {'family_member': family_member})


# CRUD views for PaymentMethod

@login_required
def paymentmethod_list(request):
    payment_methods = PaymentMethod.objects.filter(user=request.user)
    return render(request, 'options/paymentmethod_list.html', {'payment_methods': payment_methods})


@login_required
def paymentmethod_create(request):
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('paymentmethod_list')
    else:
        form = PaymentMethodForm(user=request.user)
    return render(request, 'options/paymentmethod_form.html', {'form': form})


@login_required
def paymentmethod_edit(request, pk):
    payment_method = get_object_or_404(PaymentMethod, pk=pk, user=request.user)
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST, instance=payment_method, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('paymentmethod_list')
    else:
        form = PaymentMethodForm(instance=payment_method, user=request.user)
    return render(request, 'options/paymentmethod_form.html', {'form': form})


@login_required
def paymentmethod_delete(request, pk):
    payment_method = get_object_or_404(PaymentMethod, pk=pk, user=request.user)
    if request.method == 'POST':
        payment_method.delete()
        return redirect('paymentmethod_list')
    return render(request, 'options/paymentmethod_confirm_delete.html', {'payment_method': payment_method})


# CRUD views for TransactionType

@login_required
def transactiontype_list(request):
    transaction_types = TransactionType.objects.filter(user=request.user)
    return render(request, 'options/transactiontype_list.html', {'transaction_types': transaction_types})


@login_required
def transactiontype_create(request):
    if request.method == 'POST':
        form = TransactionTypeForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('transactiontype_list')
    else:
        form = TransactionTypeForm(user=request.user)
    return render(request, 'options/transactiontype_form.html', {'form': form})


@login_required
def transactiontype_edit(request, pk):
    transaction_type = get_object_or_404(TransactionType, pk=pk, user=request.user)
    if request.method == 'POST':
        form = TransactionTypeForm(request.POST, instance=transaction_type, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('transactiontype_list')
    else:
        form = TransactionTypeForm(instance=transaction_type, user=request.user)
    return render(request, 'options/transactiontype_form.html', {'form': form})


@login_required
def transactiontype_delete(request, pk):
    transaction_type = get_object_or_404(TransactionType, pk=pk, user=request.user)
    if request.method == 'POST':
        transaction_type.delete()
        return redirect('transactiontype_list')
    return render(request, 'options/transactiontype_confirm_delete.html', {'transaction_type': transaction_type})
