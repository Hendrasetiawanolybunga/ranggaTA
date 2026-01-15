from django import forms
from django.contrib.auth.models import User
from .models import Pelanggan, Transaksi


class UserProfileForm(forms.ModelForm):
    """
    Form for updating user profile information
    """
    first_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Masukkan nama depan'
        })
    )
    last_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Masukkan nama belakang'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Masukkan email'
        })
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class PelangganProfileForm(forms.ModelForm):
    """
    Form for updating customer profile information
    """
    nomor_telepon = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Masukkan nomor telepon'
        })
    )
    alamat = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'rows': 3,
            'placeholder': 'Masukkan alamat lengkap'
        })
    )

    class Meta:
        model = Pelanggan
        fields = ['nomor_telepon', 'alamat']
    
    def clean_nomor_telepon(self):
        nomor_telepon = self.cleaned_data.get('nomor_telepon')
        # Get the instance if it exists (for updates)
        instance = getattr(self, 'instance', None)
        
        # Check if another customer already has this phone number
        if Pelanggan.objects.filter(nomor_telepon=nomor_telepon).exclude(pk=instance.pk if instance else None).exists():
            raise forms.ValidationError("Nomor WhatsApp ini sudah terdaftar. Silakan gunakan nomor lain.")
        return nomor_telepon


class PasswordChangeForm(forms.Form):
    """
    Form for changing user password
    """
    password1 = forms.CharField(
        label="Password Baru",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Masukkan password baru'
        }),
        required=False
    )
    password2 = forms.CharField(
        label="Konfirmasi Password Baru",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Ulangi password baru'
        }),
        required=False
    )

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password1 != password2:
            raise forms.ValidationError("Password baru dan konfirmasi password tidak cocok.")

        return cleaned_data


class RefundInfoForm(forms.ModelForm):
    """
    Form for refund information
    """
    rekening_refund = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control bg-secondary border-0 text-light',
            'placeholder': 'Masukkan Nomor Rekening atau E-Wallet untuk pengembalian dana'
        }),
        help_text="Masukkan Nomor Rekening atau E-Wallet untuk pengembalian dana (jika pesanan dibatalkan atau kelebihan bayar)",
        required=False
    )

    class Meta:
        model = Transaksi
        fields = ['rekening_refund']
        widgets = {
            'rekening_refund': forms.TextInput(attrs={
                'class': 'form-control bg-secondary border-0 text-light',
                'placeholder': 'Masukkan Nomor Rekening atau E-Wallet untuk pengembalian dana'
            })
        }