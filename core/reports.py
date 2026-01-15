"""
Report Generation Module for DSLighting27 (xhtml2pdf)
========================================================

This module handles all reporting functionality using xhtml2pdf:
- Preview reports in Jazzmin admin dashboard
- Export reports to PDF using xhtml2pdf (no GTK dependencies needed)
- Filter by date range
- Multiple report types: Penyewaan, Keuangan, Pelanggan, Paket

Requirements:
    - pip install xhtml2pdf
    - Works on Windows without additional dependencies
"""

import os
from django.conf import settings
from django.http import HttpResponse
from django.template.loader import get_template
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count
from xhtml2pdf import pisa
from datetime import datetime
from .models import Penyewaan, Pelanggan, Paket, Transaksi


def render_to_pdf(template_src, context_dict={}):
    """
    Helper function to convert HTML to PDF using xhtml2pdf
    
    Args:
        template_src: Path to template file
        context_dict: Context dictionary for template rendering
        
    Returns:
        HttpResponse with PDF content or error message
    """
    template = get_template(template_src)
    html = template.render(context_dict)
    response = HttpResponse(content_type='application/pdf')
    
    # 'inline' will open in browser tab, 'attachment' will force download
    response['Content-Disposition'] = 'inline; filename="laporan_dslighting27.pdf"'
    
    # Create PDF
    pisa_status = pisa.CreatePDF(html, dest=response)
    
    if pisa_status.err:
        return HttpResponse('Terjadi kesalahan saat memproses PDF', status=400)
    
    return response


def get_logo_path():
    """Get absolute path to company logo for xhtml2pdf"""
    
    return None



@staff_member_required
def report_preview(request):
    """
    View for Preview in Admin Dashboard & Generate PDF
    
    URL: /admin/reports/preview/?type=penyewaan&start_date=2024-01-01&end_date=2024-12-31
    
    Add &export=pdf to generate PDF instead of HTML preview
    """
    report_type = request.GET.get('type', 'penyewaan')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Logo path for PDF rendering
    logo_path = get_logo_path()
    
    context = {
        'report_type': report_type,
        'start_date': start_date,
        'end_date': end_date,
        # logo_path dihapus karena tidak digunakan di PDF baru
        'title': f"Laporan {report_type.capitalize()}",
        'generated_at': datetime.now(),
        'company_name': 'DSLIGHTING27',
        'company_address': 'Kupang, NTT',
        'company_phone': '085738314018',
    }

    # ================================================================
    # QUERY DATA BERDASARKAN JENIS LAPORAN
    # ================================================================
    
    if report_type == 'pelanggan':
        queryset = Pelanggan.objects.annotate(
            total_order=Count('penyewaan')
        ).order_by('-total_order')
        
        context['data'] = queryset
        context['total_customers'] = queryset.count()
        context['total_orders'] = queryset.aggregate(Sum('total_order'))['total_order__sum'] or 0
        
        # Calculate total spent manually (total_harga might be a property)
        total_spent = 0
        for pelanggan in queryset:
            for penyewaan in pelanggan.penyewaan_set.all():
                total_spent += penyewaan.total_harga
        context['total_spent'] = total_spent
    
    elif report_type == 'penyewaan':
        queryset = Penyewaan.objects.select_related('pelanggan', 'paket').all()
        
        # Apply date filter if provided
        if start_date and end_date:
            queryset = queryset.filter(tgl_pasang__range=[start_date, end_date])
        
        context['data'] = queryset.order_by('-tgl_pasang')
        context['total_orders'] = queryset.count()
        
        # Calculate total revenue manually (total_harga is a property, not DB field)
        # Filter out items where total_harga might cause issues
        valid_items = [item for item in queryset if hasattr(item, 'total_harga')]
        context['total_revenue'] = sum(getattr(item, 'total_harga', 0) for item in valid_items)
        
        # Status breakdown
        context['confirmed_count'] = queryset.filter(status='confirmed').count()
        context['pending_count'] = queryset.filter(status='pending').count()
        context['completed_count'] = queryset.filter(status='completed').count()
        context['cancelled_count'] = queryset.filter(status='cancelled').count()

    elif report_type == 'keuangan':
        queryset = Transaksi.objects.select_related('penyewaan', 'penyewaan__pelanggan').filter(
            status='verified'  # Only verified transactions
        )
        
        # Apply date filter if provided
        if start_date and end_date:
            queryset = queryset.filter(tanggal_transaksi__date__range=[start_date, end_date])
        
        context['data'] = queryset.order_by('-tanggal_transaksi')
        context['total_transactions'] = queryset.count()
        
        # Calculate total using jumlah_bayar (actual DB field)
        context['total_pendapatan'] = sum(item.jumlah_bayar for item in queryset)
        
        # Payment method breakdown
        context['transfer_count'] = queryset.filter(metode_pembayaran='transfer').count()
        context['cash_count'] = queryset.filter(metode_pembayaran='cash').count()

    elif report_type == 'paket':
        queryset = Paket.objects.annotate(
            kali_disewa=Count('penyewaan')
        ).order_by('-kali_disewa')
        
        context['data'] = queryset
        context['total_packages'] = queryset.count()
        context['total_rentals'] = queryset.aggregate(Sum('kali_disewa'))['kali_disewa__sum'] or 0
        
        # Calculate total revenue manually
        total_revenue = 0
        for paket in queryset:
            for penyewaan in paket.penyewaan_set.all():
                total_revenue += penyewaan.total_harga
        context['total_revenue'] = total_revenue

    # ================================================================
    # OUTPUT: PDF OR HTML PREVIEW
    # ================================================================
    
    if request.GET.get('export') == 'pdf':
        # Generate and return PDF
        return render_to_pdf('admin/reports/pdf_template.html', context)
    
    # Return HTML preview
    return render(request, 'admin/reports/preview.html', context)
