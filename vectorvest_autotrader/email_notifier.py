"""Email notification system for sending failure alerts."""
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict

from .config import Config


class EmailNotifier:
    """Send email notifications for failed orders and other alerts."""
    
    def __init__(self, config: Config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
    def send_failure_notification(self, order_data: Dict, error: Exception, attempt_number: int = 2):
        """Send email notification for a failed order."""
        try:
            # Extract error details
            error_type = getattr(error, 'error_type', 'Unknown')
            error_message = str(error)
            
            # Parse error message for better categorization
            error_parts = error_message.split(':', 1)
            if len(error_parts) >= 2:
                error_type = error_parts[0].strip()
                error_desc = error_parts[1].strip()
            else:
                error_desc = error_message
                
            # Generate possible reasons based on error type
            possible_reasons = self._get_possible_reasons(error_type, error_message, order_data)
            
            # Create email subject and body
            subject = f"AutoTrader - Order Failure: {order_data.get('unformatted_ticker')} ({order_data.get('trading_plan')})"
            
            body = f"""
Order Details:
- Ticker: {order_data.get('unformatted_ticker')}
- Action: {order_data.get('action')}
- Trading Plan: {order_data.get('trading_plan')}
- Quantity: {abs(order_data.get('quantity', 0))} shares ({'Buy' if order_data.get('quantity', 0) > 0 else 'Sell'})
- Error Time: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
- Attempt: {attempt_number} of 2

Error Details:
- Type: {error_type}
- Description: {error_desc}

Possible Reasons:
{possible_reasons}

This notification was sent automatically by the VectorVest AutoTrader system.
            """.strip()
            
            # Send the email
            self._send_email(subject, body)
            self.logger.info(f"Failure notification sent for {order_data.get('unformatted_ticker')}")
            
        except Exception as e:
            self.logger.error(f"Failed to send failure notification: {e}")
            
    def _get_possible_reasons(self, error_type: str, error_message: str, order_data: Dict) -> str:
        """Generate possible reasons for the error."""
        reasons = []
        
        error_lower = error_message.lower()
        
        if error_type == 'SellingEquityNotOwned' or 'not owned' in error_lower:
            reasons.append('- Attempted to sell shares not currently owned.')
            
        if error_type == 'InstrumentNotFound' or 'not found' in error_lower:
            reasons.append('- The ticker symbol is invalid or not available on Trading 212.')
            
        if 'not available for your dealer' in error_lower:
            reasons.append('- The instrument is not available for your account/dealer.')
            
        if order_data.get('quantity', 0) < 0 and not reasons:
            reasons.append('- Attempted to sell shares not currently owned.')
            
        if 'insufficient funds' in error_lower:
            reasons.append('- Not enough cash available to complete the purchase.')
            
        if 'market closed' in error_lower:
            reasons.append('- The market is closed or unavailable.')
            
        if 'rate limit' in error_lower or 'too many requests' in error_lower:
            reasons.append('- API rate limit exceeded, try again later.')
            
        if 'unauthorized' in error_lower or 'authentication' in error_lower:
            reasons.append('- API authentication failed, check credentials.')
            
        # Default reason if none matched
        if not reasons:
            reasons.append('- Temporary API outage or unknown error.')
            
        return '\n'.join(reasons)
        
    def send_system_notification(self, subject: str, message: str):
        """Send a general system notification."""
        try:
            full_subject = f"AutoTrader - {subject}"
            body = f"""
{message}

This notification was sent automatically by the VectorVest AutoTrader system.
Time: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
            """.strip()
            
            self._send_email(full_subject, body)
            self.logger.info(f"System notification sent: {subject}")
            
        except Exception as e:
            self.logger.error(f"Failed to send system notification: {e}")
            
    def _send_email(self, subject: str, body: str):
        """Send an email using SMTP."""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.config.SMTP_USERNAME
            msg['To'] = self.config.NOTIFICATION_EMAIL
            msg['Subject'] = subject
            
            # Add body to email
            msg.attach(MIMEText(body, 'plain'))
            
            # Create SMTP session
            if self.config.SMTP_USE_TLS:
                server = smtplib.SMTP(self.config.SMTP_HOST, self.config.SMTP_PORT)
                server.starttls()  # Enable TLS
            else:
                server = smtplib.SMTP_SSL(self.config.SMTP_HOST, self.config.SMTP_PORT)
                
            # Login and send email
            server.login(self.config.SMTP_USERNAME, self.config.SMTP_PASSWORD)
            
            text = msg.as_string()
            server.sendmail(self.config.SMTP_USERNAME, self.config.NOTIFICATION_EMAIL, text)
            server.quit()
            
            self.logger.debug(f"Email sent successfully to {self.config.NOTIFICATION_EMAIL}")
            
        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            raise
            
    def test_email_connection(self) -> bool:
        """Test the email connection and credentials."""
        try:
            self.send_system_notification(
                "Connection Test", 
                "This is a test email to verify the email notification system is working correctly."
            )
            return True
            
        except Exception as e:
            self.logger.error(f"Email connection test failed: {e}")
            return False