from .models import Notification


def roles(request):
    user = request.user
    if not user.is_authenticated:
        return {}
    names = set(user.groups.values_list('name', flat=True))
    return {
        'nav_staff': bool(names & {'Housing Officer', 'Manager'}),
        'nav_contractor': 'Contractor' in names,
        'nav_manager': 'Manager' in names,
        'notif_count': Notification.objects.filter(user=user, is_read=False).count(),
    }