"""
Wrapper script to run the engine with proper environment setup.
"""
import os
import sys

# Set required environment variables BEFORE loading dotenv
# This ensures they take precedence over .env file values
os.environ['AUTH_PASSWORD'] = '99372801'  # At least 8 chars required

# Now run the engine
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'engine'))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), 'engine', '.env'))

# Import and run main
import main
