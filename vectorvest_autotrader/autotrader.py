"""Main autotrader logic combining all components."""
import logging
import time
from datetime import datetime, timedelta
from typing import List, Dict

from .config import Config
from .email_monitor import EmailMonitor
from .trading212_client import Trading212Client, Trading212Error
from .data_storage import DataStorage
from .email_notifier import EmailNotifier


class AutoTrader:
    """Main autotrader class that orchestrates the trading process."""
    
    def __init__(self, config: Config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.email_monitor = EmailMonitor(config)
        self.trading_client = Trading212Client(config)
        self.data_storage = DataStorage(config)
        self.email_notifier = EmailNotifier(config)
        
        self.failed_orders = []
        
    def run(self):
        """Main execution method."""
        self.logger.info("Starting AutoTrader execution")
        
        # Check if it's a weekend
        if self._is_weekend():
            self.logger.info("It's a weekend. Exiting script.")
            return
            
        try:
            # Connect to email server
            if not self.email_monitor.connect():
                self.logger.error("Failed to connect to email server")
                return
                
            # Process recent emails
            self._process_recent_emails()
            
            # Retry failed orders
            self._retry_failed_orders()
            
            # Update data storage
            self._finalize_data()
            
        except Exception as e:
            self.logger.error(f"Unexpected error in autotrader: {e}", exc_info=True)
            self.email_notifier.send_system_notification(
                "System Error", 
                f"AutoTrader encountered an unexpected error: {str(e)}"
            )
            
        finally:
            # Clean up
            self.email_monitor.disconnect()
            
        self.logger.info("AutoTrader execution completed")
        
    def _is_weekend(self) -> bool:
        """Check if today is a weekend."""
        today = datetime.now()
        return today.weekday() >= 5  # Saturday = 5, Sunday = 6
        
    def _process_recent_emails(self):
        """Process recent VectorVest emails for trading signals."""
        self.logger.info("Processing recent emails")
        
        # Get recent messages
        messages = self.email_monitor.search_recent_messages()
        
        if not messages:
            self.logger.info("No recent messages found")
            return
            
        # Get existing message IDs to avoid duplicates
        existing_ids = self.data_storage.get_existing_message_ids()
        
        processed_count = 0
        
        for message in messages:
            try:
                # Skip if already processed
                if message.message_id in existing_ids:
                    self.logger.debug(f"Skipping already processed message: {message.message_id}")
                    continue
                    
                # Parse trading signal
                order_data = self.email_monitor.parse_trading_signal(message)
                
                if not order_data:
                    self.logger.debug(f"No trading signal found in message: {message.subject}")
                    continue
                    
                self.logger.info(f"Processing trading signal: {order_data['ticker']} "
                               f"{order_data['action']} {order_data['quantity']}")
                
                # Try to execute the order
                success = self._try_execute_order(order_data)
                
                if success:
                    # Add successful order to storage
                    self.data_storage.add_order_record(
                        order_data, 
                        email_processed=True, 
                        order_executed=True
                    )
                    
                    # Calculate profit/loss for sell orders
                    if order_data['quantity'] < 0:
                        profit_loss = self.data_storage.calculate_profit_loss(
                            order_data['unformatted_ticker'], 
                            abs(order_data['quantity'])
                        )
                        self.data_storage.update_order_status(
                            order_data['message_id'], 
                            profit_loss=profit_loss
                        )
                else:
                    # Add to failed orders for retry
                    self.failed_orders.append(order_data)
                    
                processed_count += 1
                
                # Delay between orders (hardcoded 5 seconds)
                time.sleep(5.0)
                
            except Exception as e:
                self.logger.error(f"Error processing message {message.message_id}: {e}", exc_info=True)
                
        self.logger.info(f"Processed {processed_count} new messages")
        
    def _try_execute_order(self, order_data: Dict) -> bool:
        """Try to execute a trading order."""
        try:
            self.trading_client.execute_market_order(
                order_data['ticker'], 
                order_data['quantity']
            )
            
            self.logger.info(f"Order executed successfully: {order_data['ticker']}")
            return True
            
        except Trading212Error as e:
            self.logger.error(f"Order failed: {order_data['ticker']} - {e}")
            
            # Store the error for retry
            order_data['first_error'] = e
            return False
            
    def _retry_failed_orders(self):
        """Retry orders that failed on first attempt."""
        if not self.failed_orders:
            self.logger.info("No failed orders to retry")
            return
            
        self.logger.info(f"Retrying {len(self.failed_orders)} failed orders")
        
        for order_data in self.failed_orders:
            try:
                # Try the order again
                success = self._try_execute_order(order_data)
                
                if success:
                    # Add successful retry to storage
                    self.data_storage.add_order_record(
                        order_data, 
                        email_processed=True, 
                        order_executed=True
                    )
                    
                    # Calculate profit/loss for sell orders
                    if order_data['quantity'] < 0:
                        profit_loss = self.data_storage.calculate_profit_loss(
                            order_data['unformatted_ticker'], 
                            abs(order_data['quantity'])
                        )
                        self.data_storage.update_order_status(
                            order_data['message_id'], 
                            profit_loss=profit_loss
                        )
                        
                    self.logger.info(f"Retry successful for: {order_data['ticker']}")
                    
                else:
                    # Second failure - send notification and record error
                    self._handle_final_failure(order_data)
                    
                # Delay between retry attempts (hardcoded 5 seconds)
                time.sleep(5.0)
                
            except Exception as e:
                self.logger.error(f"Error retrying order {order_data['ticker']}: {e}", exc_info=True)
                self._handle_final_failure(order_data, e)
                
    def _handle_final_failure(self, order_data: Dict, error: Exception = None):
        """Handle an order that failed after all retry attempts."""
        try:
            # Use the stored error or the new error
            final_error = error or order_data.get('first_error')
            
            # Send failure notification
            self.email_notifier.send_failure_notification(order_data, final_error, attempt_number=2)
            
            # Add failed order to storage
            self.data_storage.add_order_record(
                order_data, 
                email_processed=True, 
                order_executed=False
            )
            
            # Mark row as error
            self.data_storage.mark_row_as_error(order_data['message_id'])
            
            self.logger.error(f"Final failure for order: {order_data['ticker']} - {final_error}")
            
        except Exception as e:
            self.logger.error(f"Error handling final failure: {e}", exc_info=True)
            
    def _finalize_data(self):
        """Finalize data storage operations."""
        try:
            # Sort data by date
            self.data_storage.sort_by_date()
            
            # Update last run timestamp
            self.data_storage.update_last_run()
            
            # Log statistics
            stats = self.data_storage.get_statistics()
            if stats:
                self.logger.info(f"Session statistics: {stats}")
                
        except Exception as e:
            self.logger.error(f"Error finalizing data: {e}", exc_info=True)
            
    def test_connections(self) -> bool:
        """Test all system connections."""
        self.logger.info("Testing system connections...")
        
        all_good = True
        
        # Test email connection
        if self.email_monitor.connect():
            self.logger.info("✓ Email connection successful")
            self.email_monitor.disconnect()
        else:
            self.logger.error("✗ Email connection failed")
            all_good = False
            
        # Test Trading 212 API
        if self.trading_client.test_connection():
            self.logger.info("✓ Trading 212 API connection successful")
        else:
            self.logger.error("✗ Trading 212 API connection failed")
            all_good = False
            
        # Test email notifications
        if self.email_notifier.test_email_connection():
            self.logger.info("✓ Email notification system successful")
        else:
            self.logger.error("✗ Email notification system failed")
            all_good = False
            
        if all_good:
            self.logger.info("All system connections are working correctly")
        else:
            self.logger.error("Some system connections failed")
            
        return all_good