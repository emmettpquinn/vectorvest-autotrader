"""Main entry point for the VectorVest AutoTrader."""
import argparse
import logging
import sys
from datetime import datetime

from .config import Config
from .autotrader import AutoTrader


def setup_logging(log_level: str = 'INFO'):
    """Set up logging configuration."""
    # Create logs directory if it doesn't exist
    import os
    os.makedirs('logs', exist_ok=True)
    
    # Configure logging
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # File handler
    file_handler = logging.FileHandler(
        f'logs/autotrader_{datetime.now().strftime("%Y%m%d")}.log'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(log_format))
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(logging.Formatter(log_format))
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    # Suppress noisy third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)


def validate_config() -> bool:
    """Validate configuration and return True if valid."""
    errors = Config.validate()
    
    if errors:
        print("Configuration errors found:")
        for error in errors:
            print(f"  - {error}")
        print("\nPlease check your .env file and ensure all required variables are set.")
        print("You can use .env.example as a template.")
        return False
        
    return True


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='VectorVest AutoTrader')
    parser.add_argument(
        '--test', 
        action='store_true', 
        help='Test connections without executing trades'
    )
    parser.add_argument(
        '--log-level', 
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Set logging level'
    )
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 50)
    logger.info("VectorVest AutoTrader Starting")
    logger.info("=" * 50)
    
    try:
        # Validate configuration
        if not validate_config():
            sys.exit(1)
            
        # Create autotrader instance
        autotrader = AutoTrader(Config())
        
        if args.test:
            # Test mode - just check connections
            logger.info("Running in test mode - checking connections only")
            success = autotrader.test_connections()
            
            if success:
                logger.info("All tests passed!")
                sys.exit(0)
            else:
                logger.error("Some tests failed!")
                sys.exit(1)
        else:
            # Normal operation mode
            logger.info("Running in normal operation mode")
            autotrader.run()
            
    except KeyboardInterrupt:
        logger.info("AutoTrader interrupted by user")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
        
    logger.info("AutoTrader finished successfully")


if __name__ == '__main__':
    main()