from django.urls import path

from .views import JobDescriptionCreateAPIVIEW,JobDescriptionListAPIVIEW,JobDescriptionUpdateAPIVIEW,JobDescriptionDeleteAPIVIEW



urlpatterns = [
  
    #API Path
    path("create/", JobDescriptionCreateAPIVIEW.as_view(), name="job"),
    path("list/", JobDescriptionListAPIVIEW.as_view(), name="list"),
    path("<int:pk>/update/",JobDescriptionUpdateAPIVIEW.as_view(),name="update"),
    path("<int:pk>/delete/",JobDescriptionDeleteAPIVIEW.as_view(),name="delete")

]