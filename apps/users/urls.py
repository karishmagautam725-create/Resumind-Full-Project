from django.urls import path

from apps.users.views import RegisterAPIView,MeAPIView

urlpatterns = [
  
    #API Path
    path("register/", RegisterAPIView.as_view(), name="register"),
    path('me/',MeAPIView.as_view())
]
