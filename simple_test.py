#!/usr/bin/env python3
import sys
sys.path.append('src')
from pdf_parser import PDFParser
from database import TestEngineDB

def test_pdf_parsing():
    pdf_path = r"c:\Users\owner\Desktop\ProjectTests\Docs\ilide.info-1z0-1127-25-hrd57y-pr_e7a833f0a8dadafca967ce9b706dab3f.pdf"
    
    try:
        db = TestEngineDB()
        parser = PDFParser(db)
        # Extract text from PDF first
        text = parser.extract_text_from_pdf(pdf_path)
        if not text:
            print("Failed to extract text from PDF")
            return
        
        # Clean the text
        text = parser.clean_text(text)
        
        # Test parsing questions
        questions = parser.parse_questions(text)
        
        print(f"Successfully parsed {len(questions)} questions from the PDF.")
        
        # Display details of first 3 questions
        for i, question in enumerate(questions[:3]):
            print(f"\n--- Question {i+1} ---")
            print(f"Text: {question.get('question', 'N/A')[:100]}...")
            print(f"Number of answers: {len(question.get('answers', []))}")
            print(f"Answer options: {[ans.get('option', 'N/A') + ': ' + ans.get('text', 'N/A')[:50] + '...' for ans in question.get('answers', [])]}")
            print(f"Correct answers: {question.get('correct_answers', 'N/A')}")
            print(f"Question type: {question.get('type', 'N/A')}")
            
    except Exception as e:
        print(f"Error parsing PDF: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_pdf_parsing()