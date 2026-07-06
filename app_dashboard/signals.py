from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from app_accounts.models import Order, Product, Coupon, CouponUsage
from .models import ActivityLog, Notification
from django.conf import settings
import threading
import time

@receiver(post_save, sender=User)
def log_user_registered(sender, instance, created, **kwargs):
    if created:
        ActivityLog.objects.create(
            action_type='User Registered',
            description=f'New user registered: {instance.username}'
        )

@receiver(post_save, sender=Order)
def log_order_events(sender, instance, created, **kwargs):
    if created:
        ActivityLog.objects.create(
            action_type='Order Placed',
            description=f'Order {instance.order_number} placed for {instance.total_amount}'
        )
        Notification.objects.create(
            title='New Order Received',
            message=f'Order {instance.order_number} was placed by {instance.user.username}.',
            notification_type='Order'
        )
        
        # Check for Auto Order Simulation
        if getattr(settings, 'AUTO_ORDER_SIMULATION', False):
            def simulate_order(order_id):
                statuses = ['Confirmed', 'Packed', 'Shipped', 'Out For Delivery', 'Delivered']
                for status in statuses:
                    time.sleep(10)
                    try:
                        o = Order.objects.get(id=order_id)
                        o.status = status
                        o.save()
                    except:
                        break
            
            thread = threading.Thread(target=simulate_order, args=(instance.id,))
            thread.daemon = True
            thread.start()
            
    else:
        if instance.status == 'Cancelled':
            ActivityLog.objects.create(
                action_type='Order Cancelled',
                description=f'Order {instance.order_number} was cancelled'
            )

@receiver(post_save, sender=Product)
def log_product_events(sender, instance, created, **kwargs):
    if created:
        ActivityLog.objects.create(
            action_type='Product Added',
            description=f'Product {instance.name} added'
        )
    else:
        # Don't log every minor update if not needed, but requirement said 'Product Updated'
        # To avoid spam, we just log it
        ActivityLog.objects.create(
            action_type='Product Updated',
            description=f'Product {instance.name} updated'
        )

@receiver(post_save, sender=Coupon)
def log_coupon_created(sender, instance, created, **kwargs):
    if created:
        ActivityLog.objects.create(
            action_type='Coupon Created',
            description=f'Coupon {instance.code} created'
        )

@receiver(post_save, sender=CouponUsage)
def log_coupon_applied(sender, instance, created, **kwargs):
    if created:
        ActivityLog.objects.create(
            action_type='Coupon Applied',
            description=f'Coupon {instance.coupon.code} applied by {instance.user.username}'
        )
