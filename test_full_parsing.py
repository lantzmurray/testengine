#!/usr/bin/env python3
import sys
sys.path.append('src')
from pdf_parser import PDFParser
from database import TestEngineDB

def test_full_parsing():
    pdf_path = r"c:\Users\owner\Desktop\ProjectTests\Docs\ilide.info-1z0-1127-25-hrd57y-pr_e7a833f0a8dadafca967ce9b706dab3f.pdf"
    
    try:
        db = TestEngineDB()
        parser = PDFParser(db)
        
        print("Testing full PDF parsing...")
        
        # First extract text from PDF
        text = parser.extract_text_from_pdf(pdf_path)
        if not text:
            print("Failed to extract text from PDF")
            return
        
        # Clean the text
        text = parser.clean_text(text)
        
        # Parse questions from text
        try:
            questions = parser.parse_questions(text)
            print(f"\nTotal questions parsed: {len(questions)}")
        except ValueError as e:
            print(f"\nParsing failed: {e}")
            questions = []
        
        if questions:
            print("\nFirst 3 questions:")
            for i, question in enumerate(questions[:3]):
                print(f"\nQuestion {i+1}:")
                print(f"  Text: {question['question'][:100]}...")
                print(f"  Answers: {len(question['answers'])}")
                print(f"  Correct answers: {question['correct_answers']}")
                print(f"  Type: {question['question_type']}")
                
                for answer in question['answers']:
                    print(f"    {answer['option']}: {answer['text'][:50]}...")
        else:
            print("No questions were parsed!")
            
            # Let's debug why
            print("\nDebugging why no questions were parsed...")
            debug_text = parser.extract_text_from_pdf(pdf_path)
            debug_text = parser.clean_text(debug_text)  # Use same cleaned text as parse_questions
            blocks = parser._split_into_blocks(debug_text)
            print(f"Total blocks: {len(blocks)}")
            
            valid_questions = 0
            for i, block in enumerate(blocks):
                question = parser._parse_question_block(block)
                if question:
                    valid_questions += 1
                    if valid_questions <= 3:
                        print(f"Block {i+1} parsed successfully")
                else:
                    if i < 5:  # Show first 5 failed blocks
                        print(f"Block {i+1} failed to parse (first 200 chars): {block[:200]}...")
            
            print(f"Total valid questions found: {valid_questions}")
                
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_full_parsing()