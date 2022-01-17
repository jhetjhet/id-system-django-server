from .models import IDUser
from django.db.models import Count, Q
from django.utils import timezone
from calendar import monthrange, month_abbr
from datetime import datetime

def get_dashboard():
    query = IDUser.objects.all()
    data = {
        'members_count': query.count(),
    }

    today_yr = timezone.now().year

    kwargs = {}

    for month in range(1, 13):
        _, ld = monthrange(today_yr, month)
        month_fd = datetime(today_yr, month, 1)
        month_ld = datetime(today_yr, month, ld)

        aware_month_fd = timezone.make_aware(month_fd)
        aware_month_ld = timezone.make_aware(month_ld)

        kwargs[month_abbr[month]] = Count('id', filter=Q(register_date__range=(aware_month_fd, aware_month_ld)))
    
    # print(query.aggregate(**kwargs))
    # print(list(month_abbr))
    # print(data)

