"""Trading 212 API client for executing market orders."""
import base64
import json
import logging
import requests
from typing import Dict, Optional

from .config import Config


class Trading212Error(Exception):
    """Custom exception for Trading 212 API errors."""
    
    def __init__(self, message: str, error_type: str = None, response_data: dict = None):
        super().__init__(message)
        self.error_type = error_type
        self.response_data = response_data or {}


class Trading212Client:
    """Client for interacting with Trading 212 API."""
    
    def __init__(self, config: Config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        
        # Set up authentication
        credentials = f"{config.TRADING212_USERNAME}:{config.TRADING212_PASSWORD}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Basic {encoded_credentials}"
        })
        
    def execute_market_order(self, ticker: str, quantity: int) -> Dict:
        """Execute a market order on Trading 212.
        
        Args:
            ticker: The instrument ticker (e.g., "AAPL_US_EQ")
            quantity: Number of shares (positive for buy, negative for sell)
            
        Returns:
            Dict containing the order response
            
        Raises:
            Trading212Error: If the order fails
        """
        url = f"{self.config.TRADING212_API_URL}/equity/orders/market"
        
        payload = {
            "quantity": quantity,
            "ticker": ticker,
            "extendedHours": self.config.EXTENDED_HOURS_TRADING
        }
        
        self.logger.info(f"Executing market order: {quantity} shares of {ticker}")
        self.logger.debug(f"Request payload: {payload}")
        
        try:
            response = self.session.post(url, json=payload, timeout=30)
            response_data = response.json() if response.content else {}
            
            self.logger.debug(f"API Response: Status {response.status_code}, Data: {response_data}")
            
            if response.status_code == 200:
                self.logger.info(f"Order executed successfully: {ticker}")
                return response_data
            else:
                # Extract error information
                error_message = self._extract_error_message(response_data, response.status_code)
                error_type = self._extract_error_type(response_data, response.status_code)
                
                self.logger.error(f"Order failed: {error_message}")
                raise Trading212Error(error_message, error_type, response_data)
                
        except requests.exceptions.RequestException as e:
            error_message = f"Network error: {str(e)}"
            self.logger.error(error_message)
            raise Trading212Error(error_message, "NetworkError")
            
        except json.JSONDecodeError as e:
            error_message = f"Invalid JSON response: {str(e)}"
            self.logger.error(error_message)
            raise Trading212Error(error_message, "InvalidResponse")
            
    def _extract_error_message(self, response_data: dict, status_code: int) -> str:
        """Extract a meaningful error message from the API response."""
        if isinstance(response_data, dict):
            # Try common error message fields
            for field in ['message', 'error', 'detail', 'description']:
                if field in response_data:
                    return str(response_data[field])
                    
            # Check for error code
            if 'code' in response_data:
                return f"Error code: {response_data['code']}"
                
        # Fallback to status code
        status_messages = {
            400: "Bad Request - Invalid order parameters",
            401: "Unauthorized - Check API credentials",
            403: "Forbidden - Insufficient permissions",
            404: "Not Found - Instrument not available",
            429: "Too Many Requests - Rate limit exceeded",
            500: "Internal Server Error - API temporarily unavailable"
        }
        
        return status_messages.get(status_code, f"HTTP {status_code}: {response_data}")
        
    def _extract_error_type(self, response_data: dict, status_code: int) -> str:
        """Extract error type for categorization."""
        if isinstance(response_data, dict):
            # Check for specific error codes or types
            error_code = response_data.get('code', '').lower()
            error_message = str(response_data.get('message', '')).lower()
            
            if 'sellingequitynotowned' in error_code or 'not owned' in error_message:
                return 'SellingEquityNotOwned'
            elif 'instrumentnotfound' in error_code or 'not found' in error_message:
                return 'InstrumentNotFound'
            elif 'insufficient funds' in error_message:
                return 'InsufficientFunds'
            elif 'market closed' in error_message:
                return 'MarketClosed'
            elif 'not available for your dealer' in error_message:
                return 'NotAvailableForDealer'
                
        # Fallback based on status code
        if status_code == 401:
            return 'Unauthorized'
        elif status_code == 403:
            return 'Forbidden'
        elif status_code == 404:
            return 'InstrumentNotFound'
        elif status_code == 429:
            return 'RateLimitExceeded'
        elif status_code >= 500:
            return 'ServerError'
            
        return 'UnknownError'
        
    def get_account_info(self) -> Dict:
        """Get account information (for testing connectivity)."""
        url = f"{self.config.TRADING212_API_URL}/equity/account/info"
        
        try:
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                response_data = response.json() if response.content else {}
                error_message = self._extract_error_message(response_data, response.status_code)
                raise Trading212Error(error_message, "AccountInfoError", response_data)
                
        except requests.exceptions.RequestException as e:
            raise Trading212Error(f"Network error: {str(e)}", "NetworkError")
            
    def test_connection(self) -> bool:
        """Test the API connection and credentials."""
        try:
            self.get_account_info()
            self.logger.info("Trading 212 API connection test successful")
            return True
        except Trading212Error as e:
            self.logger.error(f"Trading 212 API connection test failed: {e}")
            return False