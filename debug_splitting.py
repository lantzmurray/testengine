#!/usr/bin/env python3
import sys
sys.path.append('src')
from pdf_parser import PDFParser
from database import TestEngineDB
import re

def debug_splitting():
    pdf_path = r"c:\Users\owner\Desktop\ProjectTests\Docs\ilide.info-1z0-1127-25-hrd57y-pr_e7a833f0a8dadafca967ce9b706dab3f.pdf"
    
    try:
        db = TestEngineDB()
        parser = PDFParser(db)
        
        # Extract and clean text
        text = parser.extract_text_from_pdf(pdf_path)
        text = parser.clean_text(text)
        
        print(f"Text length: {len(text)}")
        
        # Test the QUESTION splitting pattern
        print("\nTesting QUESTION splitting pattern...")
        question_splits = re.split(r'\n(?=QUESTION\s+\d+)', text)
        print(f"QUESTION splits found: {len(question_splits)}")
        
        if len(question_splits) > 1:
            print("First few splits:")
            for i, split in enumerate(question_splits[:3]):
                print(f"Split {i+1} (first 200 chars): {split[:200]}...")
                print(f"Contains QUESTION: {'QUESTION' in split}")
                print("---")
        
        # Test manual QUESTION finding
        print("\nManual QUESTION search...")
        question_matches = list(re.finditer(r'QUESTION\s+\d+', text))
        print(f"QUESTION matches found: {len(question_matches)}")
        
        if question_matches:
            for i, match in enumerate(question_matches[:5]):
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 100)
                context = text[start:end]
                print(f"Match {i+1}: {context}")
                print("---")
        
        # Test the actual _split_into_blocks method
        print("\nTesting _split_into_blocks method...")
        blocks = parser._split_into_blocks(text)
        print(f"Blocks returned: {len(blocks)}")
        
        if blocks:
            for i, block in enumerate(blocks[:3]):
                print(f"Block {i+1} (first 200 chars): {block[:200]}...")
                print("---")
        
        # Test if the issue is with line breaks
        print("\nTesting line break patterns...")
        lines = text.split('\n')
        question_lines = []
        for i, line in enumerate(lines):
            if 'QUESTION' in line and re.search(r'QUESTION\s+\d+', line):
                question_lines.append((i, line.strip()))
        
        print(f"Lines containing QUESTION pattern: {len(question_lines)}")
        for i, (line_num, line) in enumerate(question_lines[:5]):
            print(f"Line {line_num}: {line}")
                
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_splitting()