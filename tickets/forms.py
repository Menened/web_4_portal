from django import forms

from .models import Comment, Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["title", "description", "service", "priority"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }


class TicketModerationForm(forms.ModelForm):
    """Форма модератора: статус, приоритет, исполнитель."""
    class Meta:
        model = Ticket
        fields = ["status", "priority", "assignee"]


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 2, "placeholder": "Ваш комментарий…"})}
