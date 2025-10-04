"""Configuration management for VectorVest AutoTrader."""
import os
from typing import List
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""
    
    # Email Server Settings (IMAP)
    EMAIL_HOST = os.getenv('EMAIL_HOST', 'imap.gmail.com')
    EMAIL_PORT = int(os.getenv('EMAIL_PORT', '993'))
    EMAIL_USERNAME = os.getenv('EMAIL_USERNAME')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
    EMAIL_USE_SSL = os.getenv('EMAIL_USE_SSL', 'true').lower() == 'true'
    
    # Email search criteria
    EMAIL_FROM = os.getenv('EMAIL_FROM', 'alerts@vectorvest.com')
    
    # Trading 212 API
    TRADING212_USERNAME = os.getenv('TRADING212_USERNAME')
    TRADING212_PASSWORD = os.getenv('TRADING212_PASSWORD')
    TRADING212_API_URL = os.getenv('TRADING212_API_URL', 'https://live.trading212.com/api/v0')
    
    # Notification Email Settings (SMTP)
    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USERNAME = os.getenv('SMTP_USERNAME')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
    SMTP_USE_TLS = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'
    NOTIFICATION_EMAIL = os.getenv('NOTIFICATION_EMAIL')
    
    # Trading Settings
    ALLOWED_TRADING_PLANS = [
        plan.strip() 
        for plan in os.getenv('ALLOWED_TRADING_PLANS', 'EQ - Hot Stocks Portfolio - 50% Gain or 10% Loss').split(',')
    ]
    EMAIL_CHECK_MINUTES = int(os.getenv('EMAIL_CHECK_MINUTES', '70'))
    EXTENDED_HOURS_TRADING = os.getenv('EXTENDED_HOURS_TRADING', 'true').lower() == 'true'
    
    # Data Storage
    DATA_FILE = os.getenv('DATA_FILE', 'autotrader_data.csv')
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    @classmethod
    def validate(cls) -> List[str]:
        """Validate required configuration values."""
        errors = []
        
        if not cls.EMAIL_USERNAME:
            errors.append("EMAIL_USERNAME is required")
        if not cls.EMAIL_PASSWORD:
            errors.append("EMAIL_PASSWORD is required")
        if not cls.TRADING212_USERNAME:
            errors.append("TRADING212_USERNAME is required")
        if not cls.TRADING212_PASSWORD:
            errors.append("TRADING212_PASSWORD is required")
        if not cls.NOTIFICATION_EMAIL:
            errors.append("NOTIFICATION_EMAIL is required")
        if not cls.SMTP_USERNAME:
            errors.append("SMTP_USERNAME is required")
        if not cls.SMTP_PASSWORD:
            errors.append("SMTP_PASSWORD is required")
            
        return errors