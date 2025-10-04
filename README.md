# VectorVest AutoTrader

Python autotrader that monitors VectorVest email alerts and executes trades using the Trading 212 API.

## Features

- 🐳 **Docker Support** - Easy containerized deployment
- 📧 **Universal Email** - Works with any IMAP server (Gmail, Outlook, etc.)
- 📈 **Trading 212 API** - Automated buy/sell order execution
- 📊 **CSV Tracking** - Persistent order history and duplicate prevention
- 🔄 **Retry Logic** - Two-attempt system for failed orders
- 📱 **Email Alerts** - SMTP notifications for failures
- ⏰ **Smart Scheduling** - Weekend detection and configurable timing
- 🔐 **Secure** - Environment-based credential management

## Quick Start with Docker

1. **Clone and configure**:
   ```bash
   git clone https://github.com/emmettpquinn/vectorvest-autotrader.git
   cd vectorvest-autotrader
   cp .env.example .env
   ```

2. **Edit `.env`** with your credentials (see Configuration section below)

3. **Build and run**:
   ```bash
   # Test connections first
   docker-compose run --rm vectorvest-autotrader python -m vectorvest_autotrader.main --test
   
   # Run once
   docker-compose run --rm vectorvest-autotrader
   
   # Run with scheduled execution (every 15 minutes during market hours)
   docker-compose --profile scheduler up -d
   ```

5. **View logs**:
   ```bash
   docker-compose logs -f
   ```

## Manual Setup (without Docker)

1. **Install dependencies**:
   ```bash
   poetry install
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Run autotrader**:
   ```bash
   # Test mode
   poetry run python -m vectorvest_autotrader.main --test
   
   # Normal operation
   poetry run python -m vectorvest_autotrader.main
   ```

## Configuration

Create a `.env` file with the following settings:

### Required Settings
```bash
# Email Server (IMAP)
EMAIL_HOST=imap.gmail.com
EMAIL_PORT=993
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
EMAIL_USE_SSL=true

# Trading 212 API
TRADING212_USERNAME=your-trading212-username
TRADING212_PASSWORD=your-trading212-password

# Notifications (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_USE_TLS=true
NOTIFICATION_EMAIL=your-notification@email.com
```

### Optional Settings
```bash
# Email filtering
EMAIL_FROM=alerts@vectorvest.com

# Trading preferences
ALLOWED_TRADING_PLANS=
EMAIL_CHECK_MINUTES=70
EXTENDED_HOURS_TRADING=true

# Logging
LOG_LEVEL=INFO
```

## Docker Commands

```bash
# Build the image
docker-compose build

# Run once (foreground)
docker-compose run --rm vectorvest-autotrader

# Run with scheduler (background)
docker-compose --profile scheduler up -d

# View logs
docker-compose logs -f vectorvest-autotrader

# Stop scheduled execution
docker-compose --profile scheduler down

# Test connections
docker-compose run --rm vectorvest-autotrader python -m vectorvest_autotrader.main --test

# Shell access for debugging
docker-compose run --rm vectorvest-autotrader bash
```

## Data Persistence

When using Docker, data is persisted in mounted volumes:
- `./data/` - CSV files with order history
- `./logs/` - Application log files

## Scheduling

The included `docker-compose.yml` supports scheduled execution:
- Uses Ofelia scheduler to run every 15 minutes during market hours
- Runs Monday-Friday, 9 AM to 4 PM (Eastern Time)
- Automatically handles weekends and holidays

## Hardcoded Behaviors

For security and simplicity, some values are hardcoded:
- ✅ Only processes emails with "Executed" in the subject
- ✅ 5-second delay between order executions
- ✅ Searches VectorVest alerts from any trading plan

## Security Notes

- Never commit your `.env` file
- Use app passwords for email authentication
- Store sensitive credentials as environment variables
- Run container as non-root user (handled automatically)

## Troubleshooting

1. **Connection issues**: Run with `--test` flag first
2. **Email authentication**: Use app passwords, not account passwords
3. **Trading 212 errors**: Check API credentials and instrument availability
4. **Docker logs**: Use `docker-compose logs -f` to monitor execution