from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("donate/", views.donate, name="donate"),
    path("payment/verify/", views.payment_verify, name="payment_verify"),
    path("payment/demo/", views.payment_demo, name="payment_demo"),
    path("payment/cancel/", views.payment_cancel, name="payment_cancel"),
    path("payment/failed/", views.payment_failed, name="payment_failed"),
    path("receipt/<uuid:public_id>/", views.receipt, name="receipt"),
    path("receipt/<uuid:public_id>/download/", views.receipt_download, name="receipt_download"),
    path("signup/", views.signup, name="signup"),
    path("after-login/", views.after_login, name="after_login"),
    path("my-donations/", views.my_donations, name="my_donations"),
    path("my-donations/download/csv/", views.my_donations_csv, name="my_donations_csv"),
    path("my-donations/download/pdf/", views.my_donations_pdf, name="my_donations_pdf"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/export/", views.export_csv, name="export_csv"),
]
