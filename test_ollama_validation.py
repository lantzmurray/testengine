#!/usr/bin/env python3
"""
Test script to verify Ollama validation functionality
"""

import sys
import os
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from pdf_parser import PDFParser
from database import TestEngineDB
import json

# Setup logging to match main application
log_file = os.path.join(os.getcwd(), 'logs.txt')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()  # Also log to console
    ]
)
logger = logging.getLogger(__name__)

def test_ollama_validation():
    """Test Ollama validation with a sample question"""
    
    logger.info("Starting Ollama validation test")
    
    # Initialize database and parser
    db = TestEngineDB()
    parser = PDFParser(db)
    
    # Sample question data
    sample_question = {
        'question_text': 'What is the capital of France?',
        'options': [
            {'text': 'London', 'is_correct': False, 'order': 1},
            {'text': 'Berlin', 'is_correct': False, 'order': 2},
            {'text': 'Paris', 'is_correct': True, 'order': 3},
            {'text': 'Madrid', 'is_correct': False, 'order': 4}
        ],
        'explanation': 'Paris is the capital and largest city of France.'
    }
    
    print("Testing Ollama validation...")
    print(f"Question: {sample_question['question_text']}")
    print("Options:")
    for i, option in enumerate(sample_question['options'], 1):
        marker = "✓" if option['is_correct'] else " "
        print(f"  {i}. [{marker}] {option['text']}")
    print(f"Explanation: {sample_question['explanation']}")
    print("\n" + "="*50)
    
    # Test validation
    result = parser._validate_with_ollama(sample_question)
    
    print("\nValidation Result:")
    print(f"Success: {result.get('success', False)}")
    
    if result.get('success'):
        validation_data = result.get('validation', {})
        print(f"Is Correct: {validation_data.get('is_correct', 'Unknown')}")
        print(f"Confidence: {validation_data.get('confidence', 'Unknown')}/10")
        print(f"Feedback: {validation_data.get('feedback', 'No feedback')}")
        
        suggested_explanation = validation_data.get('suggested_explanation')
        if suggested_explanation and suggested_explanation != sample_question['explanation']:
            print(f"Suggested Explanation: {suggested_explanation}")
        else:
            print("Suggested Explanation: No changes suggested")
    else:
        print(f"Error: {result.get('error', 'Unknown error')}")
    
    print("\n" + "="*50)
    
    # Test with an incorrect answer
    print("\nTesting with incorrect answer...")
    incorrect_question = {
        'question_text': 'What is 2 + 2?',
        'options': [
            {'text': '3', 'is_correct': False, 'order': 1},
            {'text': '5', 'is_correct': True, 'order': 2},  # Incorrect marked as correct
            {'text': '4', 'is_correct': False, 'order': 3},
            {'text': '6', 'is_correct': False, 'order': 4}
        ],
        'explanation': '2 + 2 equals 5 because of advanced mathematics.'  # Incorrect explanation
    }
    
    print(f"Question: {incorrect_question['question_text']}")
    print("Options:")
    for i, option in enumerate(incorrect_question['options'], 1):
        marker = "✓" if option['is_correct'] else " "
        print(f"  {i}. [{marker}] {option['text']}")
    print(f"Explanation: {incorrect_question['explanation']}")
    
    result2 = parser._validate_with_ollama(incorrect_question)
    
    print("\nValidation Result:")
    print(f"Success: {result2.get('success', False)}")
    
    if result2.get('success'):
        validation_data = result2.get('validation', {})
        print(f"Is Correct: {validation_data.get('is_correct', 'Unknown')}")
        print(f"Confidence: {validation_data.get('confidence', 'Unknown')}/10")
        print(f"Feedback: {validation_data.get('feedback', 'No feedback')}")
        
        suggested_explanation = validation_data.get('suggested_explanation')
        if suggested_explanation:
            print(f"Suggested Explanation: {suggested_explanation}")
    else:
        print(f"Error: {result2.get('error', 'Unknown error')}")
    
    # Test current default model setting
    print("\n" + "="*50)
    print("Current Settings:")
    default_model = db.get_setting('ollama_default_model') or 'mistral:latest'
    print(f"Default Ollama Model: {default_model}")
    
if __name__ == "__main__":
    test_ollama_validation()