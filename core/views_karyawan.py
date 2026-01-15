from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.hashers import check_password
from django.views.decorators.http import require_http_methods
from .models import BagianOperasional, Penyewaan
from django.http import HttpResponseForbidden, HttpResponseRedirect
from django.urls import reverse
from django.contrib import messages


def karyawan_login(request):
    """
    Login view for operational staff
    """
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        try:
            karyawan = BagianOperasional.objects.get(username=username)
            # Check plain text password
            if karyawan.password == password:
                # Save karyawan_id to session
                request.session['karyawan_id'] = karyawan.idBagianOperasional
                request.session['karyawan_nama'] = karyawan.nama
                return HttpResponseRedirect(reverse('karyawan_dashboard'))
            else:
                messages.error(request, 'Password salah!')
        except BagianOperasional.DoesNotExist:
            messages.error(request, 'Username tidak ditemukan!')
    
    return render(request, 'frontend/karyawan_login.html')


def karyawan_dashboard(request):
    """
    Dashboard for operational staff to view confirmed rentals
    """
    # Check if karyawan is logged in
    if 'karyawan_id' not in request.session:
        return HttpResponseRedirect(reverse('karyawan_login'))
    
    # Get confirmed rentals
    penyewaan_list = Penyewaan.objects.filter(
        status='confirmed'
    ).select_related('pelanggan', 'paket').order_by('-tanggal_dibuat')
    
    context = {
        'penyewaan_list': penyewaan_list,
        'karyawan_nama': request.session.get('karyawan_nama', 'Staff')
    }
    
    return render(request, 'frontend/karyawan_dashboard.html', context)


@require_http_methods(["POST"])
def karyawan_update_status(request, penyewaan_id):
    """
    Update rental status to 'completed' by operational staff
    """
    # Check if karyawan is logged in
    if 'karyawan_id' not in request.session:
        return JsonResponse({'success': False, 'message': 'Akses ditolak!'})
    
    from django.db import transaction as db_transaction
    
    try:
        with db_transaction.atomic():
            penyewaan = get_object_or_404(Penyewaan, id=penyewaan_id)
            
            # Get old status before update
            old_status = penyewaan.status
            
            # Update status to completed
            penyewaan.status = 'completed'
            penyewaan.save()
            
            # If status changed from active (pending/confirmed) to completed, restore stock
            if old_status in ['pending', 'confirmed'] and penyewaan.status in ['completed']:
                detail = penyewaan.detailpenyewaan_set.first()
                if detail and penyewaan.paket:
                    # Restore stock based on the quantity in detail
                    penyewaan.paket.stok += detail.jumlah
                    penyewaan.paket.save()
    
    except Exception as e:
        return JsonResponse({
            'success': False, 
            'message': f'Error updating status and restoring stock: {str(e)}'
        })
    
    return JsonResponse({
        'success': True, 
        'message': f'Status penyewaan #{penyewaan_id} berhasil diupdate menjadi completed! Stok paket dikembalikan.'
    })


def karyawan_logout(request):
    """
    Logout operational staff
    """
    # Clear session data
    if 'karyawan_id' in request.session:
        del request.session['karyawan_id']
    if 'karyawan_nama' in request.session:
        del request.session['karyawan_nama']
    
    messages.success(request, 'Anda telah logout.')
    return HttpResponseRedirect(reverse('karyawan_login'))