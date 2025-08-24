# Test Engine Application

A comprehensive test engine application built with Python and Tkinter for creating, managing, and taking practice tests from PDF documents.

## Ollama Integration (Optional)

The Test Engine includes optional AI validation for imported questions using Ollama. This feature is completely optional and the app works perfectly without it.

### Supported Models (all under 9GB):
- `gemma2:2b` - Recommended, fast and accurate
- `phi3:mini` - Microsoft's efficient model
- `qwen2:1.5b` - Alibaba's compact model  
- `tinyllama` - Smallest option, basic validation

### Setup (Optional):
1. Install Ollama from https://ollama.ai
2. Pull a model: `ollama pull gemma2:2b`
3. Start Ollama service
4. Check the validation option when importing files

### What it does:
- Analyzes question accuracy and answer correctness
- Provides confidence scores (1-10)
- Gives feedback on question quality
- Suggests improvements

**Note**: If Ollama is not available, the app simply skips validation and continues normally.

## Features

### Core Functionality
- **PDF Import**: Extract questions from PDF documents with support for multiple choice and select-all-that-apply formats
- **Test Bank Management**: Create, organize, and manage multiple test banks
- **Question Display**: Clean interface supporting both single-select and multi-select questions
- **Answer Validation**: Real-time feedback with correct answer explanations

### Test Modes
- **Practice Mode**: Immediate feedback after each question with explanations
- **Exam Mode**: Timed testing with results shown only at completion
- **Custom Question Ranges**: Select specific question ranges for focused practice

### Advanced Features
- **Timer Functionality**: Configurable time limits with warnings at 5 and 1 minute remaining
- **Score Tracking**: Comprehensive statistics and performance history
- **Theme Support**: Light and dark theme toggle
- **Results Storage**: Persistent storage of test sessions and detailed analytics
- **Error Handling**: User-friendly error messages and robust error recovery

### Analytics & Reporting
- **Test History**: View all past test sessions with detailed results
- **Performance Statistics**: Track improvement trends and average scores
- **Time Analysis**: Monitor time spent per question and overall test duration
- **Answer Review**: Review all answers after test completion

## Installation

### Prerequisites
- Python 3.7 or higher
- Required Python packages (install via pip):

```bash
pip install -r requirements.txt
```

### Dependencies
- `PyPDF2`: PDF text extraction
- `pdfplumber`: Advanced PDF parsing
- `tkinter`: GUI framework (built-in with Python)
- `sqlite3`: Database storage (built-in with Python)

## Usage

### Starting the Application
```bash
python src/main.py
```

### Importing Questions
1. Click "Manage Test Banks" from the main menu
2. Click "Import from PDF" 
3. Select your PDF file containing questions
4. The application will automatically parse and import questions

### Taking a Test
1. Select "Start Test" from the main menu
2. Choose your test bank and configure settings:
   - Test mode (Practice or Exam)
   - Question range
   - Time limit (for Exam mode)
3. Answer questions using the intuitive interface
4. Review results and performance statistics

### Managing Test Banks
- Create new test banks for different subjects
- Import questions from PDF documents
- Delete unused test banks
- View question counts and statistics

## Project Structure

```
ProjectTests/
├── src/
│   ├── main.py          # Main application entry point
│   ├── database.py      # Database operations and schema
│   └── pdf_parser.py    # PDF parsing and question extraction
├── data/                # Database files (auto-created)
├── test_banks/          # Exported test bank files
├── raw_files/           # Original PDF documents
├── Docs/                # Sample PDF documents
├── requirements.txt     # Python dependencies
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

## Supported Question Formats

The application supports parsing questions in these formats:

### Multiple Choice (Single Answer)
```
1. What is the capital of France?
A) London
B) Paris
C) Berlin
D) Madrid

Answer: B
```

### Select All That Apply
```
2. Which of the following are programming languages? (Select all that apply)
A) Python
B) HTML
C) Java
D) CSS
E) JavaScript

Answer: A, C, E
```

## Database Schema

The application uses SQLite with the following main tables:
- `test_banks`: Store test bank information
- `questions`: Store individual questions and answers
- `test_sessions`: Track test attempts and results
- `user_answers`: Store user responses and correctness
- `app_settings`: Application preferences and themes

## Error Handling

The application includes comprehensive error handling for:
- File access and permission issues
- PDF parsing errors
- Database connection problems
- Invalid question formats
- Network and system errors

## Themes

Supports both light and dark themes with:
- Automatic theme persistence
- Easy toggle via menu or button
- Consistent styling across all components

## Performance Features

- **Threaded PDF Import**: Non-blocking PDF processing with progress indicators
- **Efficient Database Queries**: Optimized for large question sets
- **Memory Management**: Proper cleanup and resource management
- **Responsive UI**: Smooth navigation and interaction

## Contributing

To extend the application:
1. Follow the existing code structure and patterns
2. Add comprehensive error handling for new features
3. Update the database schema if needed
4. Test thoroughly with various PDF formats

## License

This project is for educational and personal use.

## Support

For issues or questions:
1. Check the error messages for specific guidance
2. Verify PDF format compatibility
3. Ensure all dependencies are installed
4. Check file permissions for import/export operations