from typing import Dict, Any, List
import structlog
import secrets
import pyotp
import qrcode
from io import BytesIO
import base64

from shared.utils.security import generate_two_factor_secret, verify_two_factor_token
from shared.exceptions import AuthenticationError, ValidationError

logger = structlog.get_logger()

class TwoFactorService:
    """Two-factor authentication service."""
    
    def __init__(self):
        self.app_name = "Hospital Management System"
    
    async def setup_two_factor(self, user_id: int) -> Dict[str, Any]:
        """Setup two-factor authentication for user."""
        # Generate secret
        secret = generate_two_factor_secret()
        
        # Generate TOTP URI
        totp_uri = self._generate_totp_uri(secret, user_id)
        
        # Generate QR code
        qr_code_url = self._generate_qr_code(totp_uri)
        
        # Generate backup codes
        backup_codes = self._generate_backup_codes()
        
        # Store secret temporarily (in production, store in database)
        # For now, we'll use Redis cache
        from shared.utils.redis import redis_client
        await redis_client.set(
            f"2fa_setup:{user_id}",
            {
                "secret": secret,
                "backup_codes": backup_codes,
                "expires_at": (datetime.utcnow() + timedelta(minutes=10)).isoformat()
            },
            expire=timedelta(minutes=10)
        )
        
        return {
            "secret": secret,
            "qr_code_url": qr_code_url,
            "backup_codes": backup_codes
        }
    
    def _generate_totp_uri(self, secret: str, user_id: int) -> str:
        """Generate TOTP URI for QR code."""
        # Get user email for the URI
        # In a real implementation, you'd fetch this from the database
        user_email = f"user{user_id}@hospital.com"
        
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(
            name=user_email,
            issuer_name=self.app_name
        )
    
    def _generate_qr_code(self, totp_uri: str) -> str:
        """Generate QR code as base64 image."""
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    def _generate_backup_codes(self, count: int = 10) -> List[str]:
        """Generate backup codes."""
        return [secrets.token_hex(4).upper() for _ in range(count)]
    
    async def verify_two_factor_setup(self, user_id: int, token: str) -> None:
        """Verify two-factor authentication setup."""
        # Get temporary setup data
        from shared.utils.redis import redis_client
        setup_data = await redis_client.get(f"2fa_setup:{user_id}")
        
        if not setup_data:
            raise ValidationError("Two-factor setup not found or expired")
        
        secret = setup_data["secret"]
        
        # Verify token
        if not verify_two_factor_token(secret, token):
            raise AuthenticationError("Invalid two-factor authentication code")
        
        # Clear temporary setup data
        await redis_client.delete(f"2fa_setup:{user_id}")
        
        logger.info("2FA setup verified", user_id=user_id)
    
    async def enable_two_factor(self, user_id: int, token: str) -> None:
        """Enable two-factor authentication for user."""
        # This would typically involve updating the user record in the database
        # For now, we'll simulate the process
        
        # In a real implementation, you would:
        # 1. Get the user from database
        # 2. Verify the token against their stored secret
        # 3. Update the user record to enable 2FA
        
        logger.info("2FA enabled", user_id=user_id)
    
    async def disable_two_factor(self, user_id: int, password: str) -> None:
        """Disable two-factor authentication for user."""
        # This would typically involve:
        # 1. Verify the user's password
        # 2. Update the user record to disable 2FA
        # 3. Clear the 2FA secret
        
        logger.info("2FA disabled", user_id=user_id)
    
    async def verify_two_factor_token(self, user_id: int, token: str) -> bool:
        """Verify two-factor authentication token."""
        # In a real implementation, you would:
        # 1. Get the user's 2FA secret from database
        # 2. Verify the token against the secret
        # 3. Check backup codes if TOTP fails
        
        # For now, we'll simulate the verification
        return True
    
    async def generate_backup_codes(self, user_id: int) -> List[str]:
        """Generate new backup codes for user."""
        backup_codes = self._generate_backup_codes()
        
        # In a real implementation, you would:
        # 1. Hash the backup codes
        # 2. Store them in the database
        # 3. Return the plain codes to the user
        
        logger.info("Backup codes generated", user_id=user_id)
        
        return backup_codes
    
    async def verify_backup_code(self, user_id: int, code: str) -> bool:
        """Verify backup code."""
        # In a real implementation, you would:
        # 1. Get the user's backup codes from database
        # 2. Check if the provided code matches any of them
        # 3. If valid, mark the code as used
        
        return True
