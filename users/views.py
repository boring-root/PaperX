from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from users.forms import TraderRegisterForm
from users.serializers import LoginSerializer, RegisterSerializer
from users.models import UserFeedback


class RegisterAPI(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({'id': user.id, 'username': user.username}, status=status.HTTP_201_CREATED)


class LoginAPI(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        login(request, serializer.validated_data['user'])
        return Response({'message': 'Logged in successfully.'})


def register_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = TraderRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration complete. Virtual balance credited: ₹10,000.')
            return redirect('dashboard')
    else:
        form = TraderRegisterForm()
    return render(request, 'registration/register.html', {'form': form})


def login_page(request):
    if request.user.is_authenticated:
        if request.user.role == 'admin' or request.user.is_staff:
            return redirect('admin_users_page')
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        serializer = LoginSerializer(data={'username': username, 'password': password})
        if serializer.is_valid():
            user = serializer.validated_data['user']
            login(request, user)
            messages.success(request, 'Welcome back.')
            if user.role == 'admin' or user.is_staff:
                return redirect('admin_users_page')
            return redirect('dashboard')
        
        from django.db.models import Q
        from users.models import User
        user_obj = User.objects.filter(Q(username=username) | Q(email=username)).first()
        if user_obj and not user_obj.is_active and user_obj.check_password(password):
            messages.error(request, 'Your account has been suspended. Please contact support.')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'registration/login.html')


@login_required
def logout_page(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('landing')


class SubmitFeedbackAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != 'trader':
            return Response({'error': 'Only traders can submit feedback.'}, status=status.HTTP_403_FORBIDDEN)
        
        message = request.data.get('message', '').strip()
        if not message:
            return Response({'error': 'Message cannot be empty.'}, status=status.HTTP_400_BAD_REQUEST)
        
        UserFeedback.objects.create(user=request.user, message=message)
        return Response({'message': 'Feedback submitted successfully.'}, status=status.HTTP_201_CREATED)
