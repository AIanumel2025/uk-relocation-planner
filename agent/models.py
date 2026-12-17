import uuid

from django.db import models

"""
A saved conversation with the agent, so follow-up questions work
("what if the bonus is CHF 40,000?") and a chat can be picked up again later.
"""


class Conversation(models.Model):
    id = models.UUIDField(primary_key = True, default = uuid.uuid4, editable = False)
    created_at = models.DateTimeField(auto_now_add = True)
    updated_at = models.DateTimeField(auto_now = True)

    # every message of the conversation, as PydanticAI's JSON: the user's
    # questions, the model's replies and thinking, and every tool call and result
    messages_json = models.TextField(default = "[]")

    # how many questions the user has asked, kept so the limit can be
    # checked without reading the whole history
    turns = models.PositiveIntegerField(default = 0)

    def __str__(self):
        return f"Conversation {self.id} ({self.turns} questions)"


class Question(models.Model):
    """
    One question asked to the agent, kept for the usage limits (limits.py):
    questions per connection per hour and per day, and the site's daily spend.
    """
    created_at = models.DateTimeField(auto_now_add = True, db_index = True)

    # who asked: a one-way hash of their IP address, so limits can be applied
    # per connection without storing anyone's address
    client = models.CharField(max_length = 64, db_index = True)

    # the estimated cost of answering it, filled in once the answer is back.
    # Stays 0 if the agent failed, though a failed call can still cost a little
    cost_usd = models.DecimalField(max_digits = 10, decimal_places = 6, default = 0)

    def __str__(self):
        return f"Question at {self.created_at:%Y-%m-%d %H:%M} (${self.cost_usd})"
