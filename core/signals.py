from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from .models import Penyewaan, Transaksi, Notifikasi
from .whatsapp_utils import (
    send_whatsapp,
    send_whatsapp_to_admin,
    template_new_order_customer,
    template_new_order_admin,
    template_order_confirmed_customer,
    template_payment_uploaded_admin,
    template_payment_verified_customer,
    template_payment_rejected_customer,
    template_refund_completed_customer
)


@receiver(post_save, sender=Penyewaan)
def create_booking_notification(sender, instance, created, **kwargs):
    """
    Create notifications when a new booking is created
    Only sends WhatsApp notification to admin, not to customer
    """
    if created:
        # Create notification for admin
        Notifikasi.objects.create(
            user=None,  # For all admins
            jenis='info',
            judul='Pesanan Baru',
            pesan=f'Ada pesanan baru dari {instance.pelanggan.nama} untuk paket {instance.paket.nama}'
        )
        
        # Create notification for customer
        Notifikasi.objects.create(
            user=instance.pelanggan.user,
            jenis='info',
            judul='Pesanan Diterima',
            pesan='Pesanan Anda telah kami terima dan sedang dalam tahap peninjauan oleh admin.'
        )


@receiver(post_save, sender=Transaksi)
def send_transaction_notifications(sender, instance, created, **kwargs):
    """
    Send WhatsApp notifications when a new transaction is created
    This ensures total_harga is calculated correctly after detail items are saved
    """
    if created:
        # ⭐ Send WhatsApp to Customer
        try:
            message_customer = template_new_order_customer(instance.penyewaan)
            send_whatsapp(instance.penyewaan.pelanggan.nomor_telepon, message_customer)
        except Exception as e:
            print(f"Error sending WhatsApp to customer: {e}")
        
        # ⭐ Send WhatsApp to Admin
        try:
            message_admin = template_new_order_admin(instance.penyewaan)
            send_whatsapp_to_admin(message_admin)
        except Exception as e:
            print(f"Error sending WhatsApp to admin: {e}")



@receiver(post_save, sender=Transaksi)
def create_payment_notification(sender, instance, **kwargs):
    """
    Create notifications when payment status changes
    Also sends WhatsApp notifications based on status
    """
    # Check if this is an update (not creation) and status has changed
    if instance.pk:
        # Use original status from instance variable
        old_status = instance.original_status
        
        # If status has changed
        if old_status != instance.status:
            
            # Case 1: Customer uploaded payment proof (status='paid')
            if instance.status == 'paid':
                # ⭐ Send WhatsApp to Admin
                try:
                    message_admin = template_payment_uploaded_admin(instance)
                    send_whatsapp_to_admin(message_admin)
                except Exception as e:
                    print(f"Error sending WhatsApp to admin: {e}")
            
            # Case 2: Admin verified payment (status='verified')
            elif instance.status == 'verified':
                # Payment verified - send notification
                Notifikasi.objects.create(
                    user=instance.penyewaan.pelanggan.user,
                    jenis='success',
                    judul='Pembayaran Diterima',
                    pesan=f'Pembayaran untuk pesanan #{instance.penyewaan.id} telah diverifikasi. Pesanan Anda kini dikonfirmasi.'
                )
                
                # ⭐ Send WhatsApp to Customer
                try:
                    message_customer = template_payment_verified_customer(instance)
                    send_whatsapp(instance.penyewaan.pelanggan.nomor_telepon, message_customer)
                except Exception as e:
                    print(f"Error sending WhatsApp to customer: {e}")
            
            # Case 3: Admin rejected payment (status='failed')
            elif instance.status == 'failed':
                # Payment rejected - send notification
                Notifikasi.objects.create(
                    user=instance.penyewaan.pelanggan.user,
                    jenis='danger',
                    judul='Bukti Bayar Ditolak',
                    pesan='Bukti bayar ditolak, silakan unggah kembali.'
                )
                
                # ⭐ Send WhatsApp to Customer
                try:
                    message_customer = template_payment_rejected_customer(instance)
                    send_whatsapp(instance.penyewaan.pelanggan.nomor_telepon, message_customer)
                except Exception as e:
                    print(f"Error sending WhatsApp to customer: {e}")
            
            # Check for refund status changes
            old_status_refund = instance.original_status_refund
            if old_status_refund != instance.status_refund and instance.status_refund == 'completed':
                # Refund completed - send notification
                Notifikasi.objects.create(
                    user=instance.penyewaan.pelanggan.user,
                    jenis='info',
                    judul='Pengembalian Dana Berhasil',
                    pesan=f'Dana refund untuk pesanan #{instance.penyewaan.id} telah ditransfer ke rekening Anda.'
                )
                
                # ⭐ Send WhatsApp to Customer
                try:
                    message_customer = template_refund_completed_customer(instance)
                    send_whatsapp(instance.penyewaan.pelanggan.nomor_telepon, message_customer)
                except Exception as e:
                    print(f"Error sending WhatsApp refund notification to customer: {e}")


@receiver(post_save, sender=Penyewaan)
def create_status_change_notification(sender, instance, **kwargs):
    """
    Create notifications when rental status changes
    Sends WhatsApp notification when status changes from 'pending' to 'confirmed'
    """
    # Check if this is an update (not creation) and status has changed
    if instance.pk:
        # Use original status from instance variable
        old_status = instance.original_status
        
        # If status has changed
        if old_status != instance.status:
            
            # Case: Admin confirmed order (status='confirmed')
            if old_status == 'pending' and instance.status == 'confirmed':
                # Order confirmed - send notification
                Notifikasi.objects.create(
                    user=instance.pelanggan.user,
                    jenis='success',
                    judul='Pesanan Dikonfirmasi',
                    pesan=f'Pesanan #{instance.id} telah dikonfirmasi. Silakan lakukan pembayaran dan unggah bukti bayar di dashboard.'
                )
                
                # ⭐ Send WhatsApp to Customer
                try:
                    message_customer = template_order_confirmed_customer(instance)
                    send_whatsapp(instance.pelanggan.nomor_telepon, message_customer)
                except Exception as e:
                    print(f"Error sending WhatsApp to customer: {e}")