#!/usr/bin/env python3
"""
Basic tests for Dobby AI Assistant
"""

import os
import sys
import unittest
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dobby import Dobby


class TestDobby(unittest.TestCase):
    """Test cases for Dobby AI Assistant"""
    
    def test_initialization_without_api_key(self):
        """Test that Dobby raises error without API key"""
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                Dobby()
    
    def test_initialization_with_api_key(self):
        """Test that Dobby initializes with API key"""
        with patch('dobby.OpenAI'):
            dobby = Dobby(api_key="test-key")
            self.assertIsNotNone(dobby)
            self.assertEqual(dobby.api_key, "test-key")
    
    def test_conversation_history_starts_empty(self):
        """Test that conversation history starts empty"""
        with patch('dobby.OpenAI'):
            dobby = Dobby(api_key="test-key")
            self.assertEqual(len(dobby.conversation_history), 0)
    
    def test_reset_conversation(self):
        """Test resetting conversation history"""
        with patch('dobby.OpenAI'):
            dobby = Dobby(api_key="test-key")
            dobby.conversation_history = [{"role": "user", "content": "test"}]
            dobby.reset_conversation()
            self.assertEqual(len(dobby.conversation_history), 0)
    
    def test_get_conversation_history(self):
        """Test getting conversation history"""
        with patch('dobby.OpenAI'):
            dobby = Dobby(api_key="test-key")
            test_history = [{"role": "user", "content": "test"}]
            dobby.conversation_history = test_history
            history = dobby.get_conversation_history()
            self.assertEqual(history, test_history)
    
    @patch('dobby.OpenAI')
    def test_chat_adds_to_history(self, mock_openai):
        """Test that chat adds messages to history"""
        # Setup mock
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test response"
        mock_client.chat.completions.create.return_value = mock_response
        
        # Test
        dobby = Dobby(api_key="test-key")
        response = dobby.chat("Hello")
        
        # Verify
        self.assertEqual(len(dobby.conversation_history), 2)
        self.assertEqual(dobby.conversation_history[0]["role"], "user")
        self.assertEqual(dobby.conversation_history[0]["content"], "Hello")
        self.assertEqual(dobby.conversation_history[1]["role"], "assistant")
        self.assertEqual(response, "Test response")
    
    @patch('dobby.OpenAI')
    def test_chat_handles_errors(self, mock_openai):
        """Test that chat handles API errors gracefully"""
        # Setup mock to raise error
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        # Test
        dobby = Dobby(api_key="test-key")
        response = dobby.chat("Hello")
        
        # Verify error message is returned
        self.assertIn("error", response.lower())


if __name__ == '__main__':
    print("Running Dobby tests...\n")
    unittest.main(verbosity=2)
