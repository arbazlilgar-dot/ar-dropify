from django import template
from app_dashboard.models import Notification

register = template.Library()

@register.simple_tag
def get_unread_notifications():
    return Notification.objects.filter(is_read=False)[:5]

@register.simple_tag
def get_unread_notifications_count():
    return Notification.objects.filter(is_read=False).count()
