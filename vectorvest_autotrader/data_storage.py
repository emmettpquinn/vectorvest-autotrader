"""Data storage system for tracking orders and preventing duplicates."""
import csv
import logging
import os
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional

from .config import Config


class DataStorage:
    """CSV-based storage system for tracking autotrader orders."""
    
    def __init__(self, config: Config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.csv_file = config.DATA_FILE
        self._ensure_csv_exists()
        
    def _ensure_csv_exists(self):
        """Create CSV file with headers if it doesn't exist."""
        if not os.path.exists(self.csv_file):
            headers = [
                'message_id',
                'trading_plan', 
                'date',
                'ticker',
                'action',
                'quantity',
                'email_processed',
                'order_executed',
                'profit_loss',
                'last_run'
            ]
            
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                
            self.logger.info(f"Created new data file: {self.csv_file}")
            
    def get_existing_message_ids(self) -> List[str]:
        """Get list of message IDs that have already been processed."""
        try:
            if not os.path.exists(self.csv_file):
                return []
                
            df = pd.read_csv(self.csv_file)
            if 'message_id' in df.columns:
                return df['message_id'].dropna().tolist()
            else:
                return []
                
        except Exception as e:
            self.logger.error(f"Error reading existing message IDs: {e}")
            return []
            
    def add_order_record(self, order_data: Dict, email_processed: bool = True, 
                        order_executed: bool = False, profit_loss: float = None):
        """Add a new order record to the CSV file."""
        try:
            # Format the date
            order_date = order_data.get('date')
            if isinstance(order_date, datetime):
                date_str = order_date.strftime('%d/%m/%Y')
            else:
                date_str = str(order_date)
                
            # Prepare row data
            row_data = [
                order_data.get('message_id', ''),
                order_data.get('trading_plan', ''),
                date_str,
                order_data.get('unformatted_ticker', ''),
                order_data.get('action', ''),
                order_data.get('quantity', 0),
                'Yes' if email_processed else 'No',
                'Yes' if order_executed else 'No',
                profit_loss or '',
                datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            ]
            
            # Append to CSV file
            with open(self.csv_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(row_data)
                
            self.logger.info(f"Added order record: {order_data.get('unformatted_ticker')} "
                           f"{order_data.get('action')} {order_data.get('quantity')}")
                           
        except Exception as e:
            self.logger.error(f"Error adding order record: {e}")
            
    def update_order_status(self, message_id: str, order_executed: bool = None, 
                          profit_loss: float = None):
        """Update the status of an existing order."""
        try:
            if not os.path.exists(self.csv_file):
                self.logger.warning(f"CSV file {self.csv_file} does not exist")
                return
                
            # Read the CSV file
            df = pd.read_csv(self.csv_file)
            
            # Find the row with matching message_id
            mask = df['message_id'] == message_id
            
            if not mask.any():
                self.logger.warning(f"No record found with message_id: {message_id}")
                return
                
            # Update the fields
            if order_executed is not None:
                df.loc[mask, 'order_executed'] = 'Yes' if order_executed else 'No'
                
            if profit_loss is not None:
                df.loc[mask, 'profit_loss'] = profit_loss
                
            # Save back to CSV
            df.to_csv(self.csv_file, index=False)
            self.logger.info(f"Updated order status for message_id: {message_id}")
            
        except Exception as e:
            self.logger.error(f"Error updating order status: {e}")
            
    def mark_row_as_error(self, message_id: str):
        """Mark a row with error formatting (in this case, just log it)."""
        try:
            if not os.path.exists(self.csv_file):
                return
                
            df = pd.read_csv(self.csv_file)
            mask = df['message_id'] == message_id
            
            if mask.any():
                # In CSV, we can't set background color, but we can add an error flag
                # or modify the order_executed field to indicate error
                df.loc[mask, 'order_executed'] = 'Error'
                df.to_csv(self.csv_file, index=False)
                self.logger.info(f"Marked row as error for message_id: {message_id}")
                
        except Exception as e:
            self.logger.error(f"Error marking row as error: {e}")
            
    def calculate_profit_loss(self, ticker: str, quantity: int) -> float:
        """Calculate profit/loss for a sell order by finding matching buy orders."""
        try:
            if not os.path.exists(self.csv_file):
                return 0.0
                
            df = pd.read_csv(self.csv_file)
            
            # Filter for this ticker and executed orders
            ticker_orders = df[
                (df['ticker'] == ticker) & 
                (df['order_executed'] == 'Yes')
            ].copy()
            
            if ticker_orders.empty:
                self.logger.info(f"No executed orders found for ticker {ticker}")
                return 0.0
                
            # Sort by date
            ticker_orders['date'] = pd.to_datetime(ticker_orders['date'], format='%d/%m/%Y')
            ticker_orders = ticker_orders.sort_values('date')
            
            # This is a simplified profit/loss calculation
            # In a real implementation, you would need to:
            # 1. Track individual buy/sell prices
            # 2. Use FIFO or other accounting methods
            # 3. Handle partial positions
            
            # For now, we'll return 0 as a placeholder
            # You would need to enhance this based on your specific requirements
            self.logger.info(f"Profit/loss calculation not fully implemented for {ticker}")
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error calculating profit/loss: {e}")
            return 0.0
            
    def sort_by_date(self):
        """Sort the CSV file by date."""
        try:
            if not os.path.exists(self.csv_file):
                return
                
            df = pd.read_csv(self.csv_file)
            
            if len(df) <= 1:  # Only header or empty
                return
                
            # Convert date column and sort
            df['date'] = pd.to_datetime(df['date'], format='%d/%m/%Y')
            df = df.sort_values('date')
            
            # Convert back to string format
            df['date'] = df['date'].dt.strftime('%d/%m/%Y')
            
            # Save sorted data
            df.to_csv(self.csv_file, index=False)
            self.logger.info("Sorted data by date")
            
        except Exception as e:
            self.logger.error(f"Error sorting by date: {e}")
            
    def update_last_run(self):
        """Update the last run timestamp in the first row."""
        try:
            if not os.path.exists(self.csv_file):
                return
                
            # Read the current data
            with open(self.csv_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.reader(f)
                rows = list(reader)
                
            if len(rows) < 1:
                return
                
            # Create or update a header comment
            last_run_info = f"# Last Run: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
            
            # Write back with the timestamp as a comment at the top
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                f.write(last_run_info + '\n')
                writer = csv.writer(f)
                writer.writerows(rows)
                
            self.logger.info("Updated last run timestamp")
            
        except Exception as e:
            self.logger.error(f"Error updating last run timestamp: {e}")
            
    def get_statistics(self) -> Dict:
        """Get basic statistics about the trading data."""
        try:
            if not os.path.exists(self.csv_file):
                return {}
                
            df = pd.read_csv(self.csv_file)
            
            stats = {
                'total_orders': len(df),
                'executed_orders': len(df[df['order_executed'] == 'Yes']),
                'failed_orders': len(df[df['order_executed'] == 'No']),
                'error_orders': len(df[df['order_executed'] == 'Error']),
                'unique_tickers': df['ticker'].nunique() if 'ticker' in df.columns else 0
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting statistics: {e}")
            return {}