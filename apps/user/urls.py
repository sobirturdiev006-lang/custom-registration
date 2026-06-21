from django.urls import path

from .views import CreateUserAPIView, VerifyAPIView, GetNewVerification, ChangeUserInformationView, ChangeUserPhotoView, \
    LoginView, LoginRefreshView, LogOutView, ForgotPasswordView, ResetPasswordView, TodoListCreateView, TodoDetailView, UserProfileView


urlpatterns = [
    path('todo/create/', TodoListCreateView.as_view(), name='todo_list_create'),
    path('todo/detail/<int:pk>/', TodoDetailView.as_view(), name='todo_detail'),

    path('profile/', UserProfileView.as_view(), name='profile'),

    path("signup/", CreateUserAPIView.as_view(), name="signup"),
    path("verify/", VerifyAPIView.as_view(), name="verify"),
    path("new-verify/", GetNewVerification.as_view(), name="new-verify"),
    path('change-user/', ChangeUserInformationView.as_view(), name="change-user"),
    path('change-user-photo/', ChangeUserPhotoView.as_view(), name="change-user-photo"),
    path('login/', LoginView.as_view(), name="login"),
    path('login-refresh/', LoginRefreshView.as_view(), name="login-refresh"),
    path('logout/', LogOutView.as_view(), name="logout"),
    path('forgot-password/', ForgotPasswordView.as_view(), name="forgot-password"),
    path('reset-password/', ResetPasswordView.as_view(), name="reset-password"),
]

