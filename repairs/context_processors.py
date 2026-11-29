from .models import Notification


def roles(request):
    user = request.user
    if not user.is_authenticated:
        return {}
    names = set(user.groups.values_list('name', flat=True))
    # Ungrouped legacy accounts retain tenant navigation; named non-tenant
    # roles never see tenant-only links. Staff/admin accounts are not tenants.
    nav_tenant = 'Tenant' in names or (not names and not user.is_staff)
    return {
        'nav_tenant': nav_tenant,
        'nav_staff': bool(names & {'Housing Officer', 'Manager'}),
        'nav_contractor': 'Contractor' in names,
        'nav_manager': 'Manager' in names,
        'notif_count': Notification.objects.filter(user=user, is_read=False).count(),
    }
