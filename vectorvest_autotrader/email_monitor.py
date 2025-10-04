"""Email monitoring system for VectorVest alerts."""
import email
import imaplib
import logging
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from .config import Config


class EmailMessage:
    """Represents an email message from VectorVest."""
    
    def __init__(self, message_id: str, subject: str, body: str, date: datetime, sender: str):
        self.message_id = message_id
        self.subject = subject
        self.body = body
        self.date = date
        self.sender = sender
        
    def __repr__(self):
        return f"EmailMessage(id={self.message_id}, subject='{self.subject}', date={self.date})"


class EmailMonitor:
    """Monitor email for VectorVest trading alerts."""
    
    def __init__(self, config: Config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.mail = None
        
    def connect(self) -> bool:
        """Connect to the email server."""
        try:
            if self.config.EMAIL_USE_SSL:
                self.mail = imaplib.IMAP4_SSL(self.config.EMAIL_HOST, self.config.EMAIL_PORT)
            else:
                self.mail = imaplib.IMAP4(self.config.EMAIL_HOST, self.config.EMAIL_PORT)
                
            self.mail.login(self.config.EMAIL_USERNAME, self.config.EMAIL_PASSWORD)
            self.mail.select('INBOX')
            self.logger.info(f"Connected to email server: {self.config.EMAIL_HOST}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to email server: {e}")
            return False
            
    def disconnect(self):
        """Disconnect from the email server."""
        if self.mail:
            try:
                self.mail.close()
                self.mail.logout()
                self.logger.info("Disconnected from email server")
            except Exception as e:
                self.logger.error(f"Error disconnecting from email server: {e}")
                
    def search_recent_messages(self, minutes_back: int = None) -> List[EmailMessage]:
        """Search for recent VectorVest messages."""
        if not self.mail:
            raise RuntimeError("Not connected to email server")
            
        if minutes_back is None:
            minutes_back = self.config.EMAIL_CHECK_MINUTES
            
        # Calculate the date threshold
        threshold_date = datetime.now() - timedelta(minutes=minutes_back)
        date_str = threshold_date.strftime('%d-%b-%Y')
        
        # Build search criteria - only search for emails from VectorVest with "Executed" in subject
        search_criteria = [
            f'FROM "{self.config.EMAIL_FROM}"',
            f'SUBJECT "Executed"',
            f'SINCE {date_str}'
        ]
        
        search_query = f'({" ".join(search_criteria)})'
        self.logger.info(f"Searching emails with criteria: {search_query}")
        
        try:
            status, message_ids = self.mail.search(None, search_query)
            
            if status != 'OK':
                self.logger.error(f"Email search failed: {status}")
                return []
                
            if not message_ids[0]:
                self.logger.info("No matching emails found")
                return []
                
            messages = []
            for msg_id in message_ids[0].split():
                msg = self._fetch_message(msg_id)
                if msg and msg.date >= threshold_date:
                    messages.append(msg)
                    
            self.logger.info(f"Found {len(messages)} recent VectorVest messages")
            return messages
            
        except Exception as e:
            self.logger.error(f"Error searching emails: {e}")
            return []
            
    def _fetch_message(self, msg_id: bytes) -> Optional[EmailMessage]:
        """Fetch and parse a single email message."""
        try:
            status, msg_data = self.mail.fetch(msg_id, '(RFC822)')
            
            if status != 'OK':
                self.logger.error(f"Failed to fetch message {msg_id}")
                return None
                
            email_body = msg_data[0][1]
            email_message = email.message_from_bytes(email_body)
            
            # Extract message details
            message_id = email_message['Message-ID']
            subject = email_message['Subject']
            sender = email_message['From']
            date_str = email_message['Date']
            
            # Parse date
            try:
                date = email.utils.parsedate_to_datetime(date_str)
                if date.tzinfo is None:
                    # Assume UTC if no timezone info
                    date = date.replace(tzinfo=datetime.now().astimezone().tzinfo)
            except Exception as e:
                self.logger.error(f"Error parsing date '{date_str}': {e}")
                date = datetime.now()
                
            # Extract body
            body = self._extract_body(email_message)
            
            return EmailMessage(
                message_id=message_id,
                subject=subject,
                body=body,
                date=date,
                sender=sender
            )
            
        except Exception as e:
            self.logger.error(f"Error fetching message {msg_id}: {e}")
            return None
            
    def _extract_body(self, email_message) -> str:
        """Extract the body text from an email message."""
        body = ""
        
        if email_message.is_multipart():
            for part in email_message.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                # Skip attachments
                if "attachment" in content_disposition:
                    continue
                    
                if content_type == "text/plain":
                    try:
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                        break
                    except Exception:
                        continue
                elif content_type == "text/html" and not body:
                    try:
                        # Fallback to HTML if no plain text
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except Exception:
                        continue
        else:
            try:
                body = email_message.get_payload(decode=True).decode('utf-8', errors='ignore')
            except Exception:
                body = str(email_message.get_payload())
                
        return body
        
    def parse_trading_signal(self, message: EmailMessage) -> Optional[Dict]:
        """Parse a VectorVest email for trading information."""
        try:
            # Extract trading plan
            trading_plan_match = re.search(r'EQ - (.*?):', message.subject)
            if not trading_plan_match:
                self.logger.debug(f"No trading plan found in subject: {message.subject}")
                return None
                
            trading_plan = trading_plan_match.group(1).strip()
            
            # Check if this trading plan is allowed
            if trading_plan not in self.config.ALLOWED_TRADING_PLANS:
                self.logger.info(f"Skipping non-allowed trading plan: {trading_plan}")
                return None
                
            # Check if this is an executed order
            if "Executed" not in message.subject:
                self.logger.debug(f"Not an executed order: {message.subject}")
                return None
                
            # Extract action and ticker from subject
            action_match = re.search(r': (.*?) Order Executed', message.subject)
            ticker_match = re.search(r'Executed: (.*)', message.subject)
            
            if not action_match or not ticker_match:
                self.logger.error(f"Could not parse action/ticker from subject: {message.subject}")
                return None
                
            action = action_match.group(1).strip()
            unformatted_ticker = ticker_match.group(1).strip()
            
            # Extract quantity from body
            quantity_match = re.search(r'executed for (\d+) shares', message.body)
            if not quantity_match:
                self.logger.error(f"Could not parse quantity from body: {message.body[:200]}...")
                return None
                
            quantity = int(quantity_match.group(1))
            
            # Format ticker for Trading 212
            ticker = f"{unformatted_ticker}_US_EQ"
            
            # Adjust quantity for sell orders
            if action == "Sell Long":
                quantity *= -1
                
            return {
                'message_id': message.message_id,
                'trading_plan': trading_plan,
                'date': message.date,
                'unformatted_ticker': unformatted_ticker,
                'action': action,
                'ticker': ticker,
                'quantity': quantity
            }
            
        except Exception as e:
            self.logger.error(f"Error parsing trading signal from message {message.message_id}: {e}")
            return None