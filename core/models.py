from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Q
from django.core.exceptions import ValidationError


class Pelanggan(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    nama = models.CharField(max_length=100)
    alamat = models.TextField()
    nomor_telepon = models.CharField(max_length=15, unique=True)
    email = models.EmailField()
    tanggal_dibuat = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = "Pelanggan"
        verbose_name_plural = "Pelanggan"


class Paket(models.Model):
    nama = models.CharField(max_length=100)
    deskripsi = models.TextField()
    harga = models.DecimalField(max_digits=15, decimal_places=2)
    stok = models.PositiveIntegerField()
    gambar = models.ImageField(upload_to='paket_images/', blank=True, null=True)
    tanggal_dibuat = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nama

    def is_available(self, jumlah_diminta):
        """
        Check if the package has sufficient physical stock
        Physical stock system: stock is deducted when ordered, restored when completed/cancelled
        """
        return self.stok >= jumlah_diminta

    class Meta:
        verbose_name = "Paket"
        verbose_name_plural = "Paket"


class Penyewaan(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Dikonfirmasi'),
        ('cancelled', 'Dibatalkan'),
        ('completed', 'Selesai'),
    ]
    
    pelanggan = models.ForeignKey(Pelanggan, on_delete=models.CASCADE)
    paket = models.ForeignKey(Paket, on_delete=models.SET_NULL, null=True, blank=True)
    tgl_pasang = models.DateTimeField()
    tgl_kembali = models.DateTimeField()
    ongkos_kirim = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    catatan = models.TextField(blank=True, null=True, verbose_name="Alamat Pemasangan")
    operator = models.ForeignKey('BagianOperasional', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Staf Lapangan")
    tanggal_dibuat = models.DateTimeField(auto_now_add=True)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__original_status = self.status  # Simpan status saat objek dimuat
    
    def save(self, *args, **kwargs):
        # Auto-calculate tgl_kembali as tgl_pasang + 1 day if not set
        if not self.tgl_kembali and self.tgl_pasang:
            self.tgl_kembali = self.tgl_pasang + timedelta(days=1)
        
        # Call clean method to validate ongkos_kirim
        self.clean()
        
        super().save(*args, **kwargs)
        
        # Debug: Print operator assignment
        if self.operator:
            print(f"DEBUG: Pesanan {self.id} ditugaskan kepada: {self.operator.nama}")
        
        # After saving, sync the total_harga to related transaction
        from .models import Transaksi
        try:
            transaksi = Transaksi.objects.get(penyewaan=self)
            transaksi.jumlah_bayar = self.total_harga
            transaksi.save()
            print(f"DEBUG: Sinkronisasi biaya. Ongkir: {self.ongkos_kirim}, Total baru: {self.total_harga}")
            
            # Trigger refund if rental is cancelled and payment was verified
            if self.status == 'cancelled' and transaksi.status in ['paid', 'verified']:
                transaksi.status_refund = 'pending'
                transaksi.save()
                print(f"DEBUG: Trigger Refund Aktif untuk Transaksi ID {transaksi.id}")
        except Transaksi.DoesNotExist:
            # Transaction might not exist yet, that's OK
            pass

    @property
    def original_status(self):
        return getattr(self, '_Penyewaan__original_status', self.status)
    
    @property
    def total_harga(self):
        """Calculate total price including shipping"""
        detail_total = self.detailpenyewaan_set.aggregate(
            total=Sum(models.F('jumlah') * models.F('harga_satuan'))
        )['total'] or 0
        return detail_total + self.ongkos_kirim

    def __str__(self):
        return f"Penyewaan {self.pelanggan.nama} - {self.paket.nama if self.paket else 'Paket Dihapus'}"

    def clean(self):
        if self.ongkos_kirim and self.ongkos_kirim < 0:
            raise ValidationError('Ongkos kirim tidak boleh bernilai negatif.')
        
        # Validate that tgl_kembali is after tgl_pasang
        if self.tgl_pasang and self.tgl_kembali:
            if self.tgl_kembali <= self.tgl_pasang:
                raise ValidationError('Tanggal kembali harus sesudah tanggal pasang.')
        
        print(f"DEBUG: Memvalidasi tanggal - Pasang: {self.tgl_pasang}, Kembali: {self.tgl_kembali}")
    
    def can_be_cancelled(self):
        # Pesanan tidak bisa dibatalkan jika sudah dibayar (transaksi paid/verified)
        transaksi = self.transaksi_set.first()
        if transaksi and transaksi.status in ['paid', 'verified']:
            return False
        print(f"DEBUG: Cek pembatalan ID {self.id}: {self.can_be_cancelled()}")
        return True

    class Meta:
        verbose_name = "Penyewaan"
        verbose_name_plural = "Penyewaan"
        indexes = [
            models.Index(fields=['tgl_pasang']),
            models.Index(fields=['status']),
            models.Index(fields=['pelanggan']),
            models.Index(fields=['tanggal_dibuat']),
        ]


class DetailPenyewaan(models.Model):
    penyewaan = models.ForeignKey(Penyewaan, on_delete=models.CASCADE)
    jumlah = models.PositiveIntegerField()
    harga_satuan = models.DecimalField(max_digits=15, decimal_places=2)

    @property
    def subtotal(self):
        """Calculate subtotal for this detail"""
        return (self.jumlah or 0) * (self.harga_satuan or 0)

    def save(self, *args, **kwargs):
        # Auto-populate harga_satuan from paket if not set
        if not self.harga_satuan and self.penyewaan.paket:
            self.harga_satuan = self.penyewaan.paket.harga
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Detail {self.penyewaan} - {self.jumlah} items"

    class Meta:
        verbose_name = "Detail Penyewaan"
        verbose_name_plural = "Detail Penyewaan"


class Transaksi(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Menunggu Verifikasi'),
        ('verified', 'Diterima'),
        ('failed', 'Ditolak'),
    ]
    
    penyewaan = models.ForeignKey(Penyewaan, on_delete=models.CASCADE)
    jumlah_bayar = models.DecimalField(max_digits=15, decimal_places=2)
    metode_pembayaran = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    tanggal_transaksi = models.DateTimeField(auto_now_add=True)
    referensi_pembayaran = models.CharField(max_length=100, blank=True, null=True)
    bukti_bayar = models.ImageField(upload_to='bukti_bayar/', blank=True, null=True)
    
    # Refund fields
    STATUS_REFUND_CHOICES = [
        ('none', 'Tidak Ada'),
        ('pending', 'Perlu Dikembalikan'),
        ('completed', 'Sudah Dikembalikan'),
    ]
    status_refund = models.CharField(max_length=20, choices=STATUS_REFUND_CHOICES, default='none')
    rekening_refund = models.CharField(max_length=100, blank=True, null=True, help_text='Nomor Rekening/E-Wallet Pelanggan')
    bukti_refund = models.ImageField(upload_to='bukti_refund/', blank=True, null=True, help_text='Unggah Bukti Transfer Pengembalian Dana')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__original_status = self.status  # Simpan status saat objek dimuat
        self.__original_status_refund = self.status_refund  # Simpan status_refund saat objek dimuat

    def __str__(self):
        return f"Transaksi {self.penyewaan} - {self.jumlah_bayar}"

    @property
    def original_status(self):
        return getattr(self, '_Transaksi__original_status', self.status)
    
    @property
    def original_status_refund(self):
        return getattr(self, '_Transaksi__original_status_refund', self.status_refund)

    class Meta:
        verbose_name = "Transaksi"
        verbose_name_plural = "Transaksi"
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['tanggal_transaksi']),
            models.Index(fields=['penyewaan']),
        ]


class Notifikasi(models.Model):
    JENIS_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Peringatan'),
        ('danger', 'Bahaya'),
        ('success', 'Sukses'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    jenis = models.CharField(max_length=20, choices=JENIS_CHOICES, default='info')
    judul = models.CharField(max_length=100)
    pesan = models.TextField()
    sudah_dibaca = models.BooleanField(default=False)
    tanggal_dibuat = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notifikasi: {self.judul}"

    class Meta:
        verbose_name = "Notifikasi"
        verbose_name_plural = "Notifikasi"
        ordering = ['-tanggal_dibuat']
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['sudah_dibaca']),
            models.Index(fields=['tanggal_dibuat']),
        ]


class BagianOperasional(models.Model):
    idBagianOperasional = models.AutoField(primary_key=True)
    username = models.CharField(max_length=50, unique=True)
    nama = models.CharField(max_length=100)
    password = models.CharField(max_length=100)  # Plain text password
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.nama} ({self.username})"
    
    class Meta:
        verbose_name = "Bagian Operasional"
        verbose_name_plural = "Bagian Operasional"
        db_table = 'bagian_operasional'





