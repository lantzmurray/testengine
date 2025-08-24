#!/usr/bin/env python3
import sys
sys.path.append('src')
from pdf_parser import PDFParser
from database import TestEngineDB

def debug_parse_questions():
    pdf_path = r"c:\Users\owner\Desktop\ProjectTests\Docs\ilide.info-1z0-1127-25-hrd57y-pr_e7a833f0a8dadafca967ce9b706dab3f.pdf"
    
    try:
        db = TestEngineDB()
        parser = PDFParser(db)
        
        # Extract and clean text
        text = parser.extract_text_from_pdf(pdf_path)
        text = parser.clean_text(text)
        
        print(f"Text length: {len(text)}")
        print(f"Text preview (first 500 chars): {text[:500]}...")
        
        # Split into blocks
        blocks = parser._split_into_blocks(text)
        print(f"\nTotal blocks: {len(blocks)}")
        
        # Parse each block manually
        questions = []
        for i, block in enumerate(blocks):
            try:
                question = parser._parse_question_block(block)
                if question:
                    questions.append(question)
                    print(f"Block {i+1}: ✓ Parsed successfully")
                else:
                    print(f"Block {i+1}: ✗ Returned None")
            except Exception as e:
                print(f"Block {i+1}: ✗ Exception: {e}")
        
        print(f"\nManual parsing result: {len(questions)} questions")
        
        # Now try the actual parse_questions method with debug
        print("\nTrying parse_questions method...")
        try:
            # Let's manually implement the parse_questions logic with debug
            questions_method = []
            
            # Split text into potential question blocks
            blocks_method = parser._split_into_blocks(text)
            print(f"parse_questions: Got {len(blocks_method)} blocks")
            
            if not blocks_method:
                print("parse_questions: No blocks found")
                return
            
            for i, block in enumerate(blocks_method):
                try:
                    question = parser._parse_question_block(block)
                    if question:
                        questions_method.append(question)
                        print(f"parse_questions: Block {i+1} parsed successfully")
                    else:
                        print(f"parse_questions: Block {i+1} returned None")
                except Exception as e:
                    print(f"parse_questions: Block {i+1} failed with exception: {e}")
                    continue
            
            print(f"parse_questions: Final count: {len(questions_method)}")
            
            if not questions_method:
                print("parse_questions: No questions found, would raise ValueError")
            else:
                print(f"parse_questions: Success! {len(questions_method)} questions")
                
        except Exception as e:
            print(f"parse_questions method failed: {e}")
            import traceback
            traceback.print_exc()
                
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_parse_questions()