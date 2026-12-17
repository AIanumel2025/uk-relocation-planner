"""
Usage limits on the agent, so a public site can't spend your credits.

The site has one shared password (Caddy asks for it), so the server can't
tell people apart. Instead:
  - each connection (IP address) may ask AGENT_QUESTIONS_PER_HOUR questions an
    hour and AGENT_QUESTIONS_PER_DAY a day. People on the same office network
    share one connection, and so one allowance.
  - the whole site stops answering once its estimated Claude usage for the day
    (midnight to midnight UTC) reaches AGENT_DAILY_BUDGET_USD.

Counts live in the database (agent.Question), so every gunicorn worker sees
the same totals. Two questions arriving at the same moment can both get in
just under a limit; with three workers the overshoot is at most a couple of
questions, which is fine for limits like these.
"""

import hashlib
import os
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from .models import Question


def setting(name, default):
    return type(default)(os.environ.get(name, default))


def questions_per_hour():
    return setting("AGENT_QUESTIONS_PER_HOUR", 20)


def questions_per_day():
    return setting("AGENT_QUESTIONS_PER_DAY", 60)


def daily_budget_usd():
    return Decimal(os.environ.get("AGENT_DAILY_BUDGET_USD", "3"))


def client_of(request):
    """
    A stable, anonymous name for the connection a request came from.

    Caddy puts the visitor's real address first in X-Forwarded-For (and
    replaces any value the visitor sent), and Next.js adds its own after it.
    Without that header (the dev server on your Mac) the direct address is used.
    """
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    address = forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
    # hashed with the secret key: the database never holds anyone's IP address
    return hashlib.sha256(f"{settings.SECRET_KEY}:{address}".encode()).hexdigest()


class LimitReached(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


def start_of_today():
    return timezone.now().replace(hour = 0, minute = 0, second = 0, microsecond = 0)


def spent_today():
    total = Question.objects.filter(created_at__gte = start_of_today()).aggregate(total = Sum("cost_usd"))["total"]
    return total or Decimal("0")


def check(client):
    """Raises LimitReached if this connection, or the site, may not ask now."""
    now = timezone.now()
    if spent_today() >= daily_budget_usd():
        raise LimitReached(
            "The agent has reached its spending limit for today. It will be back "
            "after midnight UTC. The calculator tabs still work.", status = 503)

    mine = Question.objects.filter(client = client)
    if mine.filter(created_at__gte = now - timedelta(hours = 1)).count() >= questions_per_hour():
        raise LimitReached(
            f"You've asked {questions_per_hour()} questions in the last hour, the most allowed. "
            "Please try again a little later.", status = 429)
    if mine.filter(created_at__gte = now - timedelta(days = 1)).count() >= questions_per_day():
        raise LimitReached(
            f"You've asked {questions_per_day()} questions in the last 24 hours, the most allowed. "
            "Please try again tomorrow.", status = 429)


def record(client):
    """Counts a question as soon as it is accepted, before the agent runs."""
    return Question.objects.create(client = client)


def settle(question, cost):
    """Adds the answer's estimated cost to the question, once it is known."""
    if cost:
        Question.objects.filter(pk = question.pk).update(cost_usd = Decimal(str(round(cost, 6))))
