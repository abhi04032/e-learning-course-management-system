from django.db import models


class TimeStampedModel(models.Model):
    """
    Reusable abstract base model providing automatic creation and update
    timestamps for LMS models.

    Because `abstract = True`, Django does NOT create a database table for
    this class. Instead, child models inherit these two columns directly.
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
