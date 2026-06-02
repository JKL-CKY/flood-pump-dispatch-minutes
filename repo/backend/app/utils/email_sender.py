import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Optional
from app.config import settings


class EmailSender:
    def __init__(
        self,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        smtp_user: Optional[str] = None,
        smtp_password: Optional[str] = None
    ):
        self.smtp_host = smtp_host or settings.smtp_host
        self.smtp_port = smtp_port or settings.smtp_port
        self.smtp_user = smtp_user or settings.smtp_user
        self.smtp_password = smtp_password or settings.smtp_password

    def send_report(
        self,
        subject: str,
        markdown_content: str,
        html_content: Optional[str] = None,
        recipients: Optional[List[str]] = None,
        attachments: Optional[List[dict]] = None
    ) -> bool:
        recipients = recipients or [settings.recipient_email]
        
        msg = MIMEMultipart('alternative')
        msg['From'] = self.smtp_user
        msg['To'] = ', '.join(recipients)
        msg['Subject'] = subject

        msg.attach(MIMEText(markdown_content, 'plain', 'utf-8'))
        
        if html_content:
            msg.attach(MIMEText(html_content, 'html', 'utf-8'))

        if attachments:
            for att in attachments:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(att['content'])
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{att["filename"]}"'
                )
                msg.attach(part)

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.smtp_user, recipients, msg.as_string())
            return True
        except Exception as e:
            print(f"Email sending failed: {e}")
            return False

    def send_flood_report(
        self,
        meeting_id: str,
        markdown_content: str,
        html_content: Optional[str] = None,
        risk_level: str = "中"
    ) -> bool:
        risk_emoji = {"低": "🟢", "中": "🟡", "高": "🟠", "严重": "🔴"}.get(risk_level, "🟡")
        subject = f"{risk_emoji}【应急报告】城市内涝泵站调度会议纪要 - {meeting_id}"
        
        return self.send_report(
            subject=subject,
            markdown_content=markdown_content,
            html_content=html_content
        )
