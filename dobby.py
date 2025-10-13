#!/usr/bin/env python3
"""
Dobby - Your Personal AI Assistant
A helpful AI assistant that can answer questions and help with various tasks.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

try:
    from openai import OpenAI
except ImportError:
    print("Error: OpenAI package not installed.")
    print("Please install requirements: pip install -r requirements.txt")
    sys.exit(1)


class Dobby:
    """Dobby AI Assistant - always ready to help!"""
    
    def __init__(self, api_key=None):
        """Initialize Dobby with OpenAI API key."""
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not found. "
                "Please set OPENAI_API_KEY environment variable or pass it to Dobby()."
            )
        
        self.client = OpenAI(api_key=self.api_key)
        self.conversation_history = []
        self.system_prompt = (
            "You are Dobby, a helpful and enthusiastic AI assistant. "
            "You are eager to help users with their questions and tasks. "
            "You are friendly, knowledgeable, and always ready to assist."
        )
    
    def chat(self, user_message):
        """
        Send a message to Dobby and get a response.
        
        Args:
            user_message (str): The user's message
            
        Returns:
            str: Dobby's response
        """
        # Add user message to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Prepare messages for API call
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.conversation_history)
        
        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            
            # Extract assistant's response
            assistant_message = response.choices[0].message.content
            
            # Add to conversation history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })
            
            return assistant_message
            
        except Exception as e:
            return f"Sorry, I encountered an error: {str(e)}"
    
    def reset_conversation(self):
        """Reset the conversation history."""
        self.conversation_history = []
    
    def get_conversation_history(self):
        """Get the current conversation history."""
        return self.conversation_history


def main():
    """Main function to run Dobby in interactive mode."""
    print("=" * 50)
    print("🧙 Welcome to Dobby - Your Personal AI Assistant!")
    print("=" * 50)
    print()
    
    # Check if API key is available
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("⚠️  OpenAI API key not found!")
        print()
        print("To use Dobby, you need to set up your OpenAI API key:")
        print("1. Create a .env file in the same directory as this script")
        print("2. Add this line: OPENAI_API_KEY=your-api-key-here")
        print()
        print("Or set it as an environment variable:")
        print("export OPENAI_API_KEY=your-api-key-here")
        print()
        sys.exit(1)
    
    try:
        # Initialize Dobby
        dobby = Dobby()
        print("Dobby is ready to help! (Type 'quit' or 'exit' to leave, 'reset' to start fresh)")
        print()
        
        # Interactive loop
        while True:
            try:
                user_input = input("You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['quit', 'exit']:
                    print("\nDobby: Goodbye! Dobby is always here when you need help! 👋")
                    break
                
                if user_input.lower() == 'reset':
                    dobby.reset_conversation()
                    print("\nDobby: Conversation reset! Let's start fresh! ✨\n")
                    continue
                
                # Get Dobby's response
                response = dobby.chat(user_input)
                print(f"\nDobby: {response}\n")
                
            except KeyboardInterrupt:
                print("\n\nDobby: Goodbye! Dobby is always here when you need help! 👋")
                break
                
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
