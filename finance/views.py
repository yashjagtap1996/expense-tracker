from django.shortcuts import render, redirect, HttpResponse, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.core.paginator import Paginator

from finance.forms import RegisterForm, TransactionForm, GoalForm
from .models import Transaction, Goal
from .admin import TransactionResource


# 🔐 Register
def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully!")
            return redirect('dashboard')
    else:
        form = RegisterForm()

    return render(request, 'finance/register.html', {'form': form})


# 📊 Dashboard
@login_required
def dashboard_view(request):

    # 📌 Get user data
    transactions = Transaction.objects.filter(user=request.user)
    goals = Goal.objects.filter(user=request.user)

    # 💰 Income & Expense Summary
    summary = transactions.values('transaction_type').annotate(total=Sum('amount'))

    total_income = sum(item['total'] for item in summary if item['transaction_type'] == 'Income')
    total_expense = sum(item['total'] for item in summary if item['transaction_type'] == 'Expense')

    net_savings = total_income - total_expense
    remaining_savings = net_savings

    # 🎯 Goal Progress Calculation
    goal_progress = []

    for goal in goals:
        if remaining_savings >= goal.target_amount:
            goal_progress.append({'goal': goal, 'progress': 100})
            remaining_savings -= goal.target_amount

        elif remaining_savings > 0:
            progress = (remaining_savings / goal.target_amount) * 100
            goal_progress.append({'goal': goal, 'progress': progress})
            remaining_savings = 0

        else:
            goal_progress.append({'goal': goal, 'progress': 0})

    # 🧠 Insight Message
    if total_expense > total_income:
        insight = "⚠️ You are spending more than earning!"
    else:
        insight = "✅ Good job! You are saving money."

    # 📊 Category Analytics (Expenses only)
    category_data = (
        Transaction.objects
        .filter(user=request.user, transaction_type='Expense')
        .values('category')
        .annotate(total=Sum('amount'))
    )

    categories = [item['category'] for item in category_data]
    category_totals = [float(item['total']) for item in category_data]

    # 🔥 Top Category
    top_category = None
    if category_data:
        top_category = max(category_data, key=lambda x: x['total'])['category']

    # 📦 Final Context (FIXED)
    context = {
        'transactions': transactions,
        'total_income': total_income,
        'total_expense': total_expense,
        'net_savings': net_savings,
        'goal_progress': goal_progress,
        'insight': insight,
        'categories': categories,
        'category_totals': category_totals,
        'top_category': top_category,
    }

    return render(request, 'finance/dashboard.html', context)
# ➕ Add Transaction
@login_required
def transaction_create(request):
    if request.method == "POST":
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user = request.user
            transaction.save()
            messages.success(request, "Transaction added successfully!")
            return redirect('dashboard')
    else:
        form = TransactionForm()

    return render(request, 'finance/transaction_form.html', {'form': form})


# 📋 Transaction List + Filters + Pagination
@login_required
def transaction_list(request):
    transactions = Transaction.objects.filter(user=request.user)

    # 🔍 Search
    search_query = request.GET.get('search', '')
    if search_query:
        transactions = transactions.filter(title__icontains=search_query)

    # 🎯 Type Filter
    transaction_type = request.GET.get('type', '')
    if transaction_type:
        transactions = transactions.filter(transaction_type=transaction_type)

    # 📄 Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(transactions, 5)
    page_number = request.GET.get('page')
    transactions = paginator.get_page(page_number)

    context = {
        'transactions': transactions,
        'search_query': search_query,
        'selected_type': transaction_type,
    }

    return render(request, 'finance/transaction_list.html', context)
# ✏️ Edit Transaction
@login_required
def transaction_update(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, user=request.user)

    if request.method == "POST":
        form = TransactionForm(request.POST, instance=transaction)
        if form.is_valid():
            form.save()
            messages.success(request, "Transaction updated!")
            return redirect('transaction_list')
    else:
        form = TransactionForm(instance=transaction)

    return render(request, 'finance/transaction_form.html', {'form': form})

# ❌ Delete Transaction
@login_required
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, user=request.user)
    transaction.delete()
    messages.success(request, "Transaction deleted!")
    return redirect('transaction_list')


# 🎯 Add Goal
@login_required
def goal_create(request):
    if request.method == "POST":
        form = GoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, "Goal created successfully!")
            return redirect('dashboard')
    else:
        form = GoalForm()

    return render(request, 'finance/goal_form.html', {'form': form})


# 📥 Export Excel
@login_required
def export_transactions(request):
    user_transactions = Transaction.objects.filter(user=request.user)

    resource = TransactionResource()
    dataset = resource.export(queryset=user_transactions)

    response = HttpResponse(
        dataset.export('xlsx'),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=transactions.xlsx'

    return response


from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from .models import Transaction


from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.shortcuts import render
from django.db.models import Sum
from .models import Transaction


@staff_member_required
def admin_dashboard(request):

    # 👥 Total Users
    total_users = User.objects.count()

    # 💰 All Transactions
    transactions = Transaction.objects.all()

    total_income = transactions.filter(
        transaction_type='Income'
    ).aggregate(total=Sum('amount'))['total'] or 0

    total_expense = transactions.filter(
        transaction_type='Expense'
    ).aggregate(total=Sum('amount'))['total'] or 0

    # 📊 Category Analytics (Expenses)
    category_data = (
        transactions
        .filter(transaction_type='Expense')
        .values('category')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    categories = [item['category'] for item in category_data]
    category_totals = [float(item['total']) for item in category_data]

    # 🔥 Top Users by Spending
    top_users_data = (
        transactions
        .filter(transaction_type='Expense')
        .values('user__username')
        .annotate(total=Sum('amount'))
        .order_by('-total')[:5]
    )

    top_users = [item['user__username'] for item in top_users_data]
    top_user_totals = [float(item['total']) for item in top_users_data]

    # 📦 FINAL CONTEXT
    context = {
        'total_users': total_users,
        'total_income': total_income,
        'total_expense': total_expense,
        'categories': categories,
        'category_totals': category_totals,
        'top_users': top_users,
        'top_user_totals': top_user_totals,
    }

    return render(request, 'finance/admin_dashboard.html', context)