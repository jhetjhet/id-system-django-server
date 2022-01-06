from rest_framework import pagination
from rest_framework.response import Response

class IDUserNumberPagination(pagination.PageNumberPagination):
    

    def get_paginated_response(self, data):
        nxt_page = self.page.next_page_number() if self.page.has_next() else None
        prev_page = self.page.previous_page_number() if self.page.has_previous() else None
        
        return Response({
            'count': self.page.paginator.count,
            'per_page': self.page.paginator.per_page,
            'num_page': self.page.paginator.num_pages,
            'next_page': nxt_page,
            'previous_page': prev_page,
            'results': data,
        })