"""Password-reset delivery using SMTP locally or Resend HTTPS on Railway Hobby."""

from email.message import EmailMessage
import smtplib
import ssl
import httpx

from app.core.config import Settings


class MailDeliveryError(RuntimeError):
    def __init__(self, status_code: int | None = None):
        super().__init__("Password reset email provider could not deliver the request")
        self.status_code = status_code


def reset_mail_configured(settings: Settings) -> bool:
    if settings.mail_provider == "resend":
        return bool(settings.mail_from_email and settings.resend_api_key
                    and settings.resend_api_key.get_secret_value().strip())
    auth_complete = bool(settings.smtp_username) == bool(settings.smtp_password)
    return bool(settings.smtp_host and settings.smtp_from_email and auth_complete)


def send_password_reset_mail(recipient: str, token: str, settings: Settings) -> None:
    if not reset_mail_configured(settings):
        raise RuntimeError("Password reset email is not configured")
    message = EmailMessage()
    message["From"] = settings.mail_from_email if settings.mail_provider == "resend" else settings.smtp_from_email
    message["To"] = recipient
    message["Subject"] = "AppHealth: mã đặt lại mật khẩu"
    message.set_content(
        "Bạn đã yêu cầu đặt lại mật khẩu AppHealth.\n\n"
        "Mở ứng dụng, chọn Quên mật khẩu rồi nhập mã 8 chữ số sau:\n\n"
        f"{token}\n\n"
        f"Mã có hiệu lực trong {settings.password_reset_minutes} phút và chỉ dùng một lần. "
        "Nếu bạn không yêu cầu, hãy bỏ qua email này.\n"
    )
    if settings.mail_provider == "resend":
        # Never put provider response bodies/requests into an exception or log.
        # No retries: the provider may have delivered a message before a timeout.
        try:
            with httpx.Client(timeout=10.0, follow_redirects=False, trust_env=False) as client:
                response = client.post("https://api.resend.com/emails", headers={
                    "Authorization": "Bearer " + settings.resend_api_key.get_secret_value(),
                }, json={"from": str(message["From"]), "to": [recipient],
                         "subject": str(message["Subject"]), "text": message.get_content()})
        except httpx.HTTPError:
            raise MailDeliveryError() from None
        if response.status_code not in {200, 201, 202}:
            raise MailDeliveryError(response.status_code)
        return
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as client:
        client.ehlo()
        if settings.smtp_starttls:
            client.starttls(context=ssl.create_default_context())
            client.ehlo()
        if settings.smtp_username:
            client.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        client.send_message(message)
