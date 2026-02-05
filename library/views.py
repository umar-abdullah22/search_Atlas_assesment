from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Author, Book, Member, Loan
from .serializers import AuthorSerializer, BookSerializer, MemberSerializer, LoanSerializer
from rest_framework.decorators import action
from django.utils import timezone
from datetime import timedelta
from .tasks import send_loan_notification, return_book_notification, check_overdue_loans


class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer

class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer

    @action(detail=True, methods=['post'])
    def loan(self, request, pk=None):
        book = self.get_object()
        if book.available_copies < 1:
            return Response({'error': 'No available copies.'}, status=status.HTTP_400_BAD_REQUEST)
        member_id = request.data.get('member_id')
        try:
            member = Member.objects.get(id=member_id)
        except Member.DoesNotExist:
            return Response({'error': 'Member does not exist.'}, status=status.HTTP_400_BAD_REQUEST)
        loan = Loan.objects.create(book=book, member=member)
        book.available_copies -= 1
        book.save()
        #to show overdue loans execution 
        check_overdue_loans.delay()
        send_loan_notification.delay(loan.id)
        return Response({'status': 'Book loaned successfully.'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def return_book(self, request, pk=None):
        book = self.get_object()
        member_id = request.data.get('member_id')
        try:
            loan = Loan.objects.get(book=book, member__id=member_id, is_returned=False)
        except Loan.DoesNotExist:
            return Response({'error': 'Active loan does not exist.'}, status=status.HTTP_400_BAD_REQUEST)
        loan.is_returned = True
        loan.return_date = timezone.now().date()
        loan.save()
        book.available_copies += 1
        book.save()
        return_book_notification.delay(loan.id)
        return Response({'status': 'Book returned successfully.'}, status=status.HTTP_200_OK)
    @action(detail=True, methods=['post'])
    def get_queryset(self):
        return Book.objects.select_related('author').all
    

class MemberViewSet(viewsets.ModelViewSet):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer

# Implement Due Date Extension Endpoint
# 📌 Description:
# Create an API endpoint that allows members to extend their loan before it’s overdue.
# 📍 Requirements:
# Add a New Action to LoanViewSet:
# Implement an action named extend_due_date within the LoanViewSet.
# Endpoint: POST /api/loans/{loan_id}/extend_due_date/
# Payload:
# {
#   "additional_days": 7
# }

# Endpoint Functionality:
# Validate that the loan is not already overdue.
# Validate that the additional_days is a positive integer.
# Extend the due_date by the specified number of days.
# Return the updated loan details in the response.
# ✅ Expected Outcome:
# A functional Celery task that sends overdue notifications.
# An operational API endpoint that allows members to extend the due date of their loans, with appropriate validations and responses.

class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer

    @action(detail=True, methods=['post'], url_path='extend_due_date')
    def extend_due_date(self, request, pk=None):
        loan= self.get_object()
        #retrive loan

        additional_days = request.data.get('additional_days')

        #validation if additonal days is provided
        if additional_days is None:
            return Response({
                'error': 'addtional days paremter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            additional_days= int(additional_days)
            # now that we have int
            if additional_days<=0:
                return Response({
                    'error': 'additnal days must be a pistive integer'},
                    status= status.HTTP_400_BAD_REQUEST
                )

        except (ValueError, TypeError):
            return Response({
                'error': 'additnal days must be a valid intege'},
                status= status.HTTP_400_BAD_REQUEST

            )

        today = timezone.now().date()
        # checking for overdue comapriosn

        if loan.due_date < today:
            return Response(
                {
                'error': 'Cannot extend due date for voerdue loans',
                'due_date': loan.due_date,
                'days_overdue': (today - loan.due_date).days
            }
            , status.HTTP_400_BAD_REQUEST)

