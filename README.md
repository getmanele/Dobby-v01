# Dobby-v01 🧙

Your personal AI assistant - always ready to help!

## Overview

Dobby is a friendly and helpful AI assistant powered by OpenAI's GPT models. Like the loyal house-elf from Harry Potter, Dobby is always eager to assist you with questions, tasks, and conversations.

## Features

- 💬 Interactive chat interface
- 🧠 Powered by OpenAI's GPT-3.5-turbo
- 📝 Maintains conversation context
- 🔄 Easy conversation reset
- 🎯 Simple and intuitive command-line interface

## Installation

1. Clone the repository:
```bash
git clone https://github.com/getmanele/Dobby-v01.git
cd Dobby-v01
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your OpenAI API key:
   - Copy `.env.example` to `.env`
   - Add your OpenAI API key to the `.env` file
   - Get your API key from: https://platform.openai.com/api-keys

```bash
cp .env.example .env
# Edit .env and add your API key
```

## Usage

### Interactive Mode

Run Dobby in interactive mode:

```bash
python dobby.py
```

Then simply type your questions or messages:

```
You: Hello Dobby!
Dobby: Hello! I'm Dobby, your personal AI assistant. How may I help you today?

You: What can you help me with?
Dobby: I can help you with many things! ...
```

**Commands:**
- Type your message and press Enter to chat
- Type `reset` to start a fresh conversation
- Type `quit` or `exit` to leave

### Using Dobby in Your Code

You can also use Dobby programmatically:

```python
from dobby import Dobby

# Initialize Dobby
dobby = Dobby()

# Chat with Dobby
response = dobby.chat("Hello! Can you help me?")
print(response)

# Reset conversation
dobby.reset_conversation()

# Get conversation history
history = dobby.get_conversation_history()
```

## Requirements

- Python 3.7+
- OpenAI API key
- Dependencies listed in `requirements.txt`

## Configuration

Dobby uses environment variables for configuration:

- `OPENAI_API_KEY`: Your OpenAI API key (required)

You can set these in a `.env` file or as environment variables.

## Project Structure

```
Dobby-v01/
├── dobby.py          # Main Dobby AI assistant implementation
├── requirements.txt  # Python dependencies
├── .env.example     # Example environment variables
├── .gitignore       # Git ignore rules
└── README.md        # This file
```

## Contributing

Feel free to open issues or submit pull requests to improve Dobby!

## License

This project is open source and available for personal use.
