from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """
    Custom template filter to get item from dictionary using a key
    Usage: {{ my_dict|get_item:key }}
    """
    try:
        return dictionary.get(key)
    except:
        return None


@register.filter
def format_rupiah(value):
    """
    Format number as Indonesian Rupiah
    Usage: {{ amount|format_rupiah }}
    Example: 1500000 → Rp 1.500.000
    """
    try:
        value = int(float(value))
        return f"Rp {value:,}".replace(',', '.')
    except (ValueError, TypeError):
        return "Rp 0"