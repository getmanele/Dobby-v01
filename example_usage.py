#!/usr/bin/env python3
"""
Example script showing how to use Dobby programmatically
"""

import os
from dobby import Dobby


def example_basic_usage():
    """Basic usage example"""
    print("=" * 50)
    print("Example 1: Basic Usage")
    print("=" * 50)
    
    # Note: You need to set OPENAI_API_KEY in your .env file
    # or environment for this to work
    
    try:
        # Initialize Dobby
        dobby = Dobby()
        
        # Have a conversation
        response = dobby.chat("Hello! What's your name?")
        print(f"User: Hello! What's your name?")
        print(f"Dobby: {response}\n")
        
        response = dobby.chat("Can you help me with Python programming?")
        print(f"User: Can you help me with Python programming?")
        print(f"Dobby: {response}\n")
        
    except ValueError as e:
        print(f"Error: {e}")
        print("\nPlease set your OPENAI_API_KEY in .env file")


def example_conversation_reset():
    """Example showing conversation reset"""
    print("=" * 50)
    print("Example 2: Conversation Reset")
    print("=" * 50)
    
    try:
        dobby = Dobby()
        
        # First conversation
        dobby.chat("My name is Alice")
        response = dobby.chat("What's my name?")
        print(f"Before reset - User: What's my name?")
        print(f"Dobby: {response}\n")
        
        # Reset and ask again
        dobby.reset_conversation()
        response = dobby.chat("What's my name?")
        print(f"After reset - User: What's my name?")
        print(f"Dobby: {response}\n")
        
    except ValueError as e:
        print(f"Error: {e}")


def example_conversation_history():
    """Example showing conversation history"""
    print("=" * 50)
    print("Example 3: Conversation History")
    print("=" * 50)
    
    try:
        dobby = Dobby()
        
        # Have a short conversation
        dobby.chat("Hello!")
        dobby.chat("Tell me a fun fact")
        
        # Get the history
        history = dobby.get_conversation_history()
        
        print("Conversation history:")
        for i, message in enumerate(history, 1):
            role = message['role'].capitalize()
            content = message['content'][:50] + "..." if len(message['content']) > 50 else message['content']
            print(f"{i}. {role}: {content}")
        
    except ValueError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    print("\n🧙 Dobby Usage Examples\n")
    
    # Check if API key is set
    if not os.getenv('OPENAI_API_KEY'):
        print("⚠️  Warning: OPENAI_API_KEY not found in environment")
        print("These examples require an OpenAI API key to work.\n")
        print("To run these examples:")
        print("1. Copy .env.example to .env")
        print("2. Add your OpenAI API key to .env")
        print("3. Run this script again\n")
    else:
        # Run examples
        example_basic_usage()
        print("\n")
        example_conversation_reset()
        print("\n")
        example_conversation_history()
