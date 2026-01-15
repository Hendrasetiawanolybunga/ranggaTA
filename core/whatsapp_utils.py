"""
WhatsApp Notification Utilities using Fonnte API
================================================

This module provides functions to send WhatsApp messages via Fonnte API.
All notifications for order status changes, payment updates, etc. are handled here.

Requirements:
    - pip install requests
    - Configure FONNTE_TOKEN in settings.py
    - Configure WA_ADMIN in settings.py

Usage:
    from core.whatsapp_utils import send_whatsapp
    
    send_whatsapp('6281234567890', 'Hello from DSLighting27!')
"""

import requests
from django.conf import settings
from django.utils import timezone
import logging
import json

# Setup logger
logger = logging.getLogger(__name__)


def clean_phone_number(phone):
    """
    Convert Indonesian phone number to international format
    
    Args:
        phone (str): Phone number in any format (08xxx, 8xxx, 628xxx)
        
    Returns:
        str: Phone number in international format (628xxx)
        
    Examples:
        >>> clean_phone_number('081234567890')
        '6281234567890'
        
        >>> clean_phone_number('6281234567890')
        '6281234567890'
        
        >>> clean_phone_number('81234567890')
        '6281234567890'
    """
    # Convert to string and remove whitespace
    phone = str(phone).strip().replace(' ', '').replace('-', '')
    
    # Remove leading + if exists
    if phone.startswith('+'):
        phone = phone[1:]
    
    # Convert 08xx to 628xx
    if phone.startswith('0'):
        phone = '62' + phone[1:]
    
    # Add 62 if starts with 8
    elif phone.startswith('8'):
        phone = '62' + phone
    
    return phone


def send_whatsapp(target, message):
    """
    Send WhatsApp message via Fonnte API
    
    Args:
        target (str): Phone number (will be auto-formatted to 628xxx)
        message (str): Message content (supports markdown formatting)
        
    Returns:
        dict: API response or None if error
        
    Example Response (Success):
        {
            'status': True,
            'message': 'Success',
            'id': 'msg_xxxxx'
        }
        
    Example Response (Error):
        {
            'status': False,
            'reason': 'Invalid token'
        }
    """
    # Validate settings
    if not hasattr(settings, 'FONNTE_TOKEN') or not settings.FONNTE_TOKEN:
        logger.error("FONNTE_TOKEN not configured in settings.py")
        print("\n❌ [WA-CONFIG-ERROR] FONNTE_TOKEN tidak ditemukan di settings.py")
        return None
    
    if settings.FONNTE_TOKEN == 'ISI_DENGAN_TOKEN_DARI_DASHBOARD_FONNTE':
        logger.warning("FONNTE_TOKEN still using placeholder value. Please update in settings.py")
        print("\n⚠️ [WA-CONFIG-WARNING] FONNTE_TOKEN masih menggunakan nilai placeholder!")
        print("   Silakan update FONNTE_TOKEN di settings.py dengan token asli dari dashboard Fonnte.")
        return None
    
    # Clean target phone number
    target_clean = clean_phone_number(target)
    
    # Prepare API request
    url = "https://api.fonnte.com/send"
    payload = {
        'target': target_clean,
        'message': message,
        'countryCode': '62',
    }
    headers = {
        'Authorization': settings.FONNTE_TOKEN
    }
    
    # ═══════════════════════════════════════════════════════════════
    # DEBUG INFO - Print to Terminal/Console
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "="*70)
    print(f"📱 [WA-DEBUG] Mengirim pesan WhatsApp ke: {target_clean}")
    print("="*70)
    
    # Show message preview (first 100 chars)
    message_preview = message[:100].replace('\n', ' ')
    if len(message) > 100:
        message_preview += "..."
    print(f"📝 [WA-CONTENT] Preview: {message_preview}")
    print(f"📊 [WA-INFO] Panjang pesan: {len(message)} karakter")
    print(f"🔗 [WA-API] Endpoint: {url}")
    print(f"🕐 [WA-TIME] {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 70)
    
    try:
        # Send request with timeout (increased to 15 seconds)
        print("⏳ [WA-STATUS] Mengirim request ke Fonnte API...")
        response = requests.post(url, data=payload, headers=headers, timeout=15)
        result = response.json()
        
        # ═══════════════════════════════════════════════════════════════
        # SUCCESS/FAILURE Response Handling
        # ═══════════════════════════════════════════════════════════════
        if result.get('status'):
            # SUCCESS
            message_id = result.get('id', 'N/A')
            print(f"✅ [WA-SUCCESS] Pesan berhasil terkirim!")
            print(f"   └─ Message ID: {message_id}")
            print(f"   └─ Target: {target_clean}")
            logger.info(f"WhatsApp sent successfully to {target_clean} (ID: {message_id})")
        else:
            # FAILED
            reason = result.get('reason', 'Unknown error')
            print(f"❌ [WA-FAILED] Gagal mengirim pesan!")
            print(f"   └─ Alasan: {reason}")
            print(f"   └─ Target: {target_clean}")
            print(f"   └─ Response: {result}")
            logger.error(f"WhatsApp failed to {target_clean}: {reason}")
        
        print("="*70 + "\n")
        return result
        
    except requests.exceptions.Timeout:
        # TIMEOUT ERROR
        print(f"⏱️ [WA-ERROR] Timeout! Request melebihi 15 detik")
        print(f"   └─ Target: {target_clean}")
        print(f"   └─ Kemungkinan: Server Fonnte lambat atau internet bermasalah")
        print("="*70 + "\n")
        logger.error(f"Timeout sending WhatsApp to {target_clean}")
        return None
        
    except requests.exceptions.ConnectionError as e:
        # CONNECTION ERROR
        print(f"🌐 [WA-ERROR] Koneksi gagal ke server Fonnte")
        print(f"   └─ Target: {target_clean}")
        print(f"   └─ Error: {str(e)}")
        print(f"   └─ Kemungkinan: Tidak ada koneksi internet")
        print("="*70 + "\n")
        logger.error(f"Connection error sending WhatsApp to {target_clean}: {str(e)}")
        return None
        
    except requests.exceptions.RequestException as e:
        # GENERAL REQUEST ERROR
        print(f"⚠️ [WA-ERROR] Request error")
        print(f"   └─ Target: {target_clean}")
        print(f"   └─ Error: {str(e)}")
        print("="*70 + "\n")
        logger.error(f"Request error sending WhatsApp to {target_clean}: {str(e)}")
        return None
        
    except json.JSONDecodeError as e:
        # JSON PARSING ERROR
        print(f"📄 [WA-ERROR] Response dari Fonnte bukan JSON valid")
        print(f"   └─ Target: {target_clean}")
        print(f"   └─ Error: {str(e)}")
        print(f"   └─ Raw Response: {response.text if 'response' in locals() else 'N/A'}")
        print("="*70 + "\n")
        logger.error(f"JSON decode error from Fonnte for {target_clean}: {str(e)}")
        return None
        
    except Exception as e:
        # UNEXPECTED ERROR
        print(f"🔥 [WA-ERROR] Unexpected error!")
        print(f"   └─ Target: {target_clean}")
        print(f"   └─ Error Type: {type(e).__name__}")
        print(f"   └─ Error Message: {str(e)}")
        print("="*70 + "\n")
        logger.error(f"Unexpected error sending WhatsApp to {target_clean}: {str(e)}")
        return None


def send_whatsapp_to_admin(message):
    """
    Send WhatsApp message to admin (convenience wrapper)
    
    Args:
        message (str): Message content
        
    Returns:
        dict: API response or None if error
    """
    if not hasattr(settings, 'WA_ADMIN') or not settings.WA_ADMIN:
        logger.error("WA_ADMIN not configured in settings.py")
        return None
    
    return send_whatsapp(settings.WA_ADMIN, message)


def format_currency(amount):
    """
    Format number as Indonesian Rupiah
    
    Args:
        amount: Number to format
        
    Returns:
        str: Formatted currency (e.g., "Rp 1.500.000")
    """
    try:
        return f"Rp {int(amount):,}".replace(',', '.')
    except (ValueError, TypeError):
        return f"Rp {amount}"


# Message Templates
def template_new_order_customer(penyewaan):
    """Generate new order message for customer"""
    return (
        f"📦 *PESANAN DITERIMA*\n\n"
        f"Halo {penyewaan.pelanggan.nama},\n"
        f"Pesanan #{penyewaan.id} telah kami terima dan sedang dalam tahap peninjauan oleh admin. Mohon tunggu notifikasi selanjutnya untuk instruksi pembayaran."
    )


def template_new_order_admin(penyewaan):
    """Generate new order message for admin"""
    return (
        f"🔔 *NOTIFIKASI ADMIN: PESANAN MASUK*\n\n"
        f"Ada pesanan baru dari {penyewaan.pelanggan.nama}\n"
        f"ID Pesanan: #{penyewaan.id}\n"
        f"Paket: {penyewaan.paket.nama}\n"
        f"Total: {format_currency(penyewaan.total_harga)}\n\n"
        f"Lihat Detail & Verifikasi:\n"
        f"{settings.BASE_URL}/admin/core/penyewaan/{penyewaan.id}/change/\n\n"
        f"DSLighting27 Admin"
    )


def template_payment_uploaded_admin(transaksi):
    """Generate payment proof uploaded message for admin"""
    return (
        f"💸 *BUKTI BAYAR MASUK*\n\n"
        f"Pelanggan {transaksi.penyewaan.pelanggan.nama} telah upload bukti bayar untuk #{transaksi.penyewaan.id}.\n\n"
        f"Nominal: {format_currency(transaksi.jumlah_bayar)}\n"
        f"Metode: {transaksi.metode_pembayaran}\n\n"
        f"Segera verifikasi di sini:\n"
        f"{settings.BASE_URL}/admin/core/penyewaan/{transaksi.penyewaan.id}/change/\n\n"
        f"DSLighting27 Admin"
    )


def template_payment_verified_customer(transaksi):
    """Generate payment verified message for customer"""
    return (
        f"✅ *PEMBAYARAN DITERIMA*\n\n"
        f"Halo {transaksi.penyewaan.pelanggan.nama},\n"
        f"Pembayaran untuk pesanan #{transaksi.penyewaan.id} telah kami verifikasi.\n\n"
        f"Status: *Dikonfirmasi*\n"
        f"Nominal: {format_currency(transaksi.jumlah_bayar)}\n\n"
        f"Terima kasih telah memilih DSLighting27!\n\n"
        f"Cek detail pesanan:\n"
        f"{settings.BASE_URL}/dashboard/"
    )


def template_payment_rejected_customer(transaksi):
    """Generate payment rejected message for customer"""
    return (
        f"❌ *BUKTI PEMBAYARAN DITOLAK*\n\n"
        f"Halo {transaksi.penyewaan.pelanggan.nama},\n"
        f"Maaf, bukti pembayaran untuk pesanan #{transaksi.penyewaan.id} ditolak.\n\n"
        f"Silakan upload ulang bukti pembayaran yang valid:\n"
        f"{settings.BASE_URL}/upload-payment/{transaksi.penyewaan.id}/\n\n"
        f"Hubungi kami jika ada pertanyaan.\n\n"
        f"DSLighting27"
    )


def template_order_cancelled_customer(penyewaan):
    """Generate order cancelled message for customer"""
    return (
        f"⚠️ *PESANAN DIBATALKAN*\n\n"
        f"Halo {penyewaan.pelanggan.nama},\n"
        f"Pesanan #{penyewaan.id} telah dibatalkan karena tidak ada pembayaran dalam 2 jam.\n\n"
        f"Stok telah dikembalikan ke gudang.\n"
        f"Anda dapat melakukan pemesanan ulang kapan saja:\n"
        f"{settings.BASE_URL}/\n\n"
        f"Terima kasih,\n"
        f"DSLighting27"
    )
    
    

def template_order_confirmed_customer(penyewaan):
    """Generate order confirmed message for customer"""
    return (
        f"✅ PESANAN DIKONFIRMASI\n\n"
        f"Halo {penyewaan.pelanggan.nama}, Pesanan #{penyewaan.id} telah disetujui. Silakan lakukan pembayaran dan unggah bukti bayar di dashboard Anda: {settings.BASE_URL}/dashboard/"
    )
    
    
def template_refund_completed_customer(transaksi):
    """Generate refund completed message for customer"""
    return (
        f"💸 PENGEMBALIAN DANA BERHASIL\n\n"
        f"Halo {transaksi.penyewaan.pelanggan.nama},\n"
        f"Dana refund untuk pesanan #{transaksi.penyewaan.id} telah ditransfer ke rekening {transaksi.rekening_refund}.\n\n"
        f"Silakan cek bukti transfer di dashboard Anda:\n"
        f"{settings.BASE_URL}/dashboard/"
    )
