"""Registro central de todos os modelos ORM para descoberta do Alembic."""

from app.modules.accounts.models import Account
from app.modules.cards.models import CardEntry, CardStatementPayment, CreditCard
from app.modules.categories.models import Category
from app.modules.dashboards.models import Dashboard, DashboardWidget
from app.modules.planning.models import ExternalRevenue, MonthlyCommitment, SalaryProfile
from app.modules.transactions.models import Transaction

__all__ = [
    "Account",
    "CardEntry",
    "CardStatementPayment",
    "Category",
    "CreditCard",
    "Dashboard",
    "DashboardWidget",
    "ExternalRevenue",
    "MonthlyCommitment",
    "SalaryProfile",
    "Transaction",
]
