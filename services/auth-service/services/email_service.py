import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import structlog
import os
from datetime import datetime

logger = structlog.get_logger()

class EmailService:
    """Email service for sending notifications."""
    
    def __init__(self):
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.from_email = os.getenv("FROM_EMAIL", "noreply@hospital.com")
        self.from_name = os.getenv("FROM_NAME", "Hospital Management System")
    
    async def send_password_reset_email(
        self,
        email: str,
        reset_token: str,
        user_name: str
    ) -> bool:
        """Send password reset email."""
        try:
            # Create reset link
            reset_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/reset-password?token={reset_token}"
            
            # Email content
            subject = "Password Reset Request"
            html_content = self._get_password_reset_template(user_name, reset_link)
            text_content = self._get_password_reset_text_template(user_name, reset_link)
            
            # Send email
            success = await self._send_email(
                to_email=email,
                subject=subject,
                html_content=html_content,
                text_content=text_content
            )
            
            if success:
                logger.info("Password reset email sent", email=email)
            
            return success
            
        except Exception as e:
            logger.error("Failed to send password reset email", email=email, error=str(e))
            return False
    
    async def send_verification_email(
        self,
        email: str,
        verification_token: str,
        user_name: str
    ) -> bool:
        """Send email verification email."""
        try:
            # Create verification link
            verification_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/verify-email?token={verification_token}"
            
            # Email content
            subject = "Verify Your Email Address"
            html_content = self._get_verification_template(user_name, verification_link)
            text_content = self._get_verification_text_template(user_name, verification_link)
            
            # Send email
            success = await self._send_email(
                to_email=email,
                subject=subject,
                html_content=html_content,
                text_content=text_content
            )
            
            if success:
                logger.info("Verification email sent", email=email)
            
            return success
            
        except Exception as e:
            logger.error("Failed to send verification email", email=email, error=str(e))
            return False
    
    async def send_two_factor_email(
        self,
        email: str,
        backup_codes: list,
        user_name: str
    ) -> bool:
        """Send two-factor authentication setup email with backup codes."""
        try:
            # Email content
            subject = "Two-Factor Authentication Enabled"
            html_content = self._get_two_factor_template(user_name, backup_codes)
            text_content = self._get_two_factor_text_template(user_name, backup_codes)
            
            # Send email
            success = await self._send_email(
                to_email=email,
                subject=subject,
                html_content=html_content,
                text_content=text_content
            )
            
            if success:
                logger.info("2FA setup email sent", email=email)
            
            return success
            
        except Exception as e:
            logger.error("Failed to send 2FA email", email=email, error=str(e))
            return False
    
    async def send_welcome_email(
        self,
        email: str,
        user_name: str,
        temporary_password: Optional[str] = None
    ) -> bool:
        """Send welcome email to new users."""
        try:
            # Email content
            subject = "Welcome to Hospital Management System"
            html_content = self._get_welcome_template(user_name, temporary_password)
            text_content = self._get_welcome_text_template(user_name, temporary_password)
            
            # Send email
            success = await self._send_email(
                to_email=email,
                subject=subject,
                html_content=html_content,
                text_content=text_content
            )
            
            if success:
                logger.info("Welcome email sent", email=email)
            
            return success
            
        except Exception as e:
            logger.error("Failed to send welcome email", email=email, error=str(e))
            return False
    
    async def _send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str
    ) -> bool:
        """Send email using SMTP."""
        try:
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{self.from_name} <{self.from_email}>"
            message["To"] = to_email
            
            # Add text and HTML parts
            text_part = MIMEText(text_content, "plain")
            html_part = MIMEText(html_content, "html")
            
            message.attach(text_part)
            message.attach(html_part)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(message)
            
            return True
            
        except Exception as e:
            logger.error("SMTP error", error=str(e))
            return False
    
    def _get_password_reset_template(self, user_name: str, reset_link: str) -> str:
        """Get password reset HTML template."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Password Reset</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #007bff; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f9f9f9; }}
                .button {{ display: inline-block; padding: 12px 24px; background-color: #007bff; color: white; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Password Reset</h1>
                </div>
                <div class="content">
                    <p>Hi {user_name},</p>
                    <p>We received a request to reset your password for your Hospital Management System account.</p>
                    <p>Click the button below to reset your password:</p>
                    <p><a href="{reset_link}" class="button">Reset Password</a></p>
                    <p>If you didn't request this password reset, please ignore this email.</p>
                    <p>This link will expire in 1 hour for security reasons.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Hospital Management System. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _get_password_reset_text_template(self, user_name: str, reset_link: str) -> str:
        """Get password reset text template."""
        return f"""
        Password Reset
        
        Hi {user_name},
        
        We received a request to reset your password for your Hospital Management System account.
        
        Click the link below to reset your password:
        {reset_link}
        
        If you didn't request this password reset, please ignore this email.
        
        This link will expire in 1 hour for security reasons.
        
        © 2024 Hospital Management System. All rights reserved.
        """
    
    def _get_verification_template(self, user_name: str, verification_link: str) -> str:
        """Get email verification HTML template."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Email Verification</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #28a745; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f9f9f9; }}
                .button {{ display: inline-block; padding: 12px 24px; background-color: #28a745; color: white; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Email Verification</h1>
                </div>
                <div class="content">
                    <p>Hi {user_name},</p>
                    <p>Thank you for registering with the Hospital Management System.</p>
                    <p>Please click the button below to verify your email address:</p>
                    <p><a href="{verification_link}" class="button">Verify Email</a></p>
                    <p>If you didn't create an account, please ignore this email.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Hospital Management System. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _get_verification_text_template(self, user_name: str, verification_link: str) -> str:
        """Get email verification text template."""
        return f"""
        Email Verification
        
        Hi {user_name},
        
        Thank you for registering with the Hospital Management System.
        
        Please click the link below to verify your email address:
        {verification_link}
        
        If you didn't create an account, please ignore this email.
        
        © 2024 Hospital Management System. All rights reserved.
        """
    
    def _get_two_factor_template(self, user_name: str, backup_codes: list) -> str:
        """Get two-factor authentication HTML template."""
        backup_codes_str = "<br>".join(backup_codes)
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Two-Factor Authentication Enabled</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #ffc107; color: #000; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f9f9f9; }}
                .backup-codes {{ background-color: #fff; padding: 15px; border: 1px solid #ddd; border-radius: 4px; font-family: monospace; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Two-Factor Authentication Enabled</h1>
                </div>
                <div class="content">
                    <p>Hi {user_name},</p>
                    <p>Two-factor authentication has been successfully enabled for your account.</p>
                    <p>Please save these backup codes in a secure location. You can use them to access your account if you lose access to your authentication device.</p>
                    <div class="backup-codes">
                        <strong>Backup Codes:</strong><br>
                        {backup_codes_str}
                    </div>
                    <p><strong>Important:</strong></p>
                    <ul>
                        <li>Store these codes in a safe place</li>
                        <li>Each code can only be used once</li>
                        <li>Keep them confidential</li>
                    </ul>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Hospital Management System. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _get_two_factor_text_template(self, user_name: str, backup_codes: list) -> str:
        """Get two-factor authentication text template."""
        backup_codes_str = "\n".join(backup_codes)
        return f"""
        Two-Factor Authentication Enabled
        
        Hi {user_name},
        
        Two-factor authentication has been successfully enabled for your account.
        
        Please save these backup codes in a secure location. You can use them to access your account if you lose access to your authentication device.
        
        Backup Codes:
        {backup_codes_str}
        
        Important:
        - Store these codes in a safe place
        - Each code can only be used once
        - Keep them confidential
        
        © 2024 Hospital Management System. All rights reserved.
        """
    
    def _get_welcome_template(self, user_name: str, temporary_password: str = None) -> str:
        """Get welcome HTML template."""
        password_section = ""
        if temporary_password:
            password_section = f"""
            <p>Your temporary password is: <strong>{temporary_password}</strong></p>
            <p>Please log in and change your password immediately.</p>
            """
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Welcome to Hospital Management System</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #007bff; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f9f9f9; }}
                .button {{ display: inline-block; padding: 12px 24px; background-color: #007bff; color: white; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome!</h1>
                </div>
                <div class="content">
                    <p>Hi {user_name},</p>
                    <p>Welcome to the Hospital Management System! Your account has been successfully created.</p>
                    {password_section}
                    <p><a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/login" class="button">Log In to Your Account</a></p>
                    <p>If you have any questions, please contact our support team.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 Hospital Management System. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _get_welcome_text_template(self, user_name: str, temporary_password: str = None) -> str:
        """Get welcome text template."""
        password_section = ""
        if temporary_password:
            password_section = f"""
        Your temporary password is: {temporary_password}
        Please log in and change your password immediately.
            """
        
        return f"""
        Welcome to Hospital Management System
        
        Hi {user_name},
        
        Welcome to the Hospital Management System! Your account has been successfully created.
        
        {password_section}
        
        Log in to your account: {os.getenv('FRONTEND_URL', 'http://localhost:3000')}/login
        
        If you have any questions, please contact our support team.
        
        © 2024 Hospital Management System. All rights reserved.
        """
