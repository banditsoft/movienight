"""
Email notification service for the Film Club App.

This module provides placeholders for sending email notifications in production.
Currently uses print statements, but can be integrated with SMTP or services like SendGrid.
"""
import os
from typing import Optional


class EmailService:
    """Email notification service with placeholders for integration."""
    
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.from_email = os.getenv("FROM_EMAIL", "noreply@filmclub.local")
        
    def send_invite_email(
        self,
        recipient_email: str,
        invite_id: str,
        inviter_name: str,
        inviter_email: str,
        subject: str = "You've been invited to join the Film Club!",
        body_template: Optional[str] = None
    ) -> dict:
        """
        Send an email invitation to a user.
        
        Args:
            recipient_email: Email address of the invitee
            invite_id: The invite ID to include in the email
            inviter_name: Name of the person sending the invite
            inviter_email: Email of the sender
            subject: Email subject line
            body_template: Optional custom HTML/plain text template
            
        Returns:
            Status response with message and any errors
        """
        # TODO: Implement SMTP integration in production
        # Example implementation using smtplib:
        # import smtplib
        # from email.mime.text import MIMEText
        # from email.mime.multipart import MIMEMultipart
        
        # msg = MIMEMultipart()
        # msg['From'] = self.from_email
        # msg['To'] = recipient_email
        # msg['Subject'] = subject
        # body = self._generate_invite_body(invite_id, inviter_name, inviter_email, recipient_email)
        # msg.attach(MIMEText(body, 'plain'))
        # server = smtplib.SMTP(self.smtp_host, self.smtp_port)
        # server.login(self.smtp_user, self.smtp_password)
        # server.sendmail(self.from_email, [recipient_email], msg.as_string())
        # server.quit()
        
        print(f"[EMAIL SERVICE] Would send invite email:")
        print(f"  To: {recipient_email}")
        print(f"  From: {self.from_email}")
        print(f"  Subject: {subject}")
        print(f"  Inviter: {inviter_name} <{inviter_email}>")
        print(f"  Invite ID: {invite_id}")
        print(f"  (Integration with SMTP server not yet configured)")
        
        return {
            "status": "placeholder",
            "message": f"Email invitation sent to {recipient_email}",
            "recipient_email": recipient_email,
            "invite_id": invite_id,
        }
    
    def send_welcome_email(
        self,
        user_email: str,
        username: str,
        subject: str = "Welcome to Film Club!",
    ) -> dict:
        """Send a welcome email when a new user registers."""
        # TODO: Implement welcome email
        
        print(f"[EMAIL SERVICE] Would send welcome email:")
        print(f"  To: {user_email}")
        print(f"  Username: {username}")
        print(f"  Subject: {subject}")
        print(f"  (Welcome email not yet implemented)")
        
        return {
            "status": "placeholder",
            "message": f"Welcome email would be sent to {user_email}",
        }
    
    def send_password_reset_email(
        self,
        user_email: str,
        reset_token: str,
        username: str,
        subject: str = "Password Reset Request",
    ) -> dict:
        """Send a password reset email."""
        # TODO: Implement password reset email
        
        print(f"[EMAIL SERVICE] Would send password reset email:")
        print(f"  To: {user_email}")
        print(f"  Username: {username}")
        print(f"  Reset Token: {reset_token}")
        print(f"  Subject: {subject}")
        print(f"  (Password reset not yet implemented)")
        
        return {
            "status": "placeholder",
            "message": f"Password reset email would be sent to {user_email}",
        }
    
    def send_movie_recommendation_email(
        self,
        user_id: str,
        subject: str = "Movie Recommendation for You!",
    ) -> dict:
        """Send a movie recommendation to a user."""
        # TODO: Implement recommendation email
        
        print(f"[EMAIL SERVICE] Would send movie recommendation:")
        print(f"  User ID: {user_id}")
        print(f"  Subject: {subject}")
        print(f"  (Recommendation emails not yet implemented)")
        
        return {
            "status": "placeholder",
            "message": f"Movie recommendation would be sent to user {user_id}",
        }


# Singleton instance for use throughout the app
email_service = EmailService()
