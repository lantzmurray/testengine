#!/usr/bin/env python3
import sys
sys.path.append('src')
from pdf_parser import PDFParser
from database import TestEngineDB
import re

def debug_block_parsing():
    pdf_path = r"c:\Users\owner\Desktop\ProjectTests\Docs\ilide.info-1z0-1127-25-hrd57y-pr_e7a833f0a8dadafca967ce9b706dab3f.pdf"
    
    try:
        db = TestEngineDB()
        parser = PDFParser(db)
        
        # Extract and split text
        text = parser.extract_text_from_pdf(pdf_path)
        blocks = parser._split_into_blocks(text)
        
        print(f"Total blocks found: {len(blocks)}")
        
        # Test parsing of first few blocks
        for i, block in enumerate(blocks[:3]):
            print(f"\n{'='*50}")
            print(f"TESTING BLOCK {i+1}")
            print(f"{'='*50}")
            print(f"Block content (first 500 chars):\n{block[:500]}...")
            
            try:
                question = parser._parse_question_block(block)
                if question:
                    print(f"\n✓ Successfully parsed question:")
                    print(f"  Question: {question['question'][:100]}...")
                    print(f"  Answers: {len(question['answers'])}")
                    print(f"  Correct answers: {question['correct_answers']}")
                    print(f"  Type: {question['question_type']}")
                    
                    for j, answer in enumerate(question['answers']):
                        print(f"    {answer['option']}: {answer['text'][:50]}...")
                else:
                    print(f"\n✗ Failed to parse question - returned None")
                    
                    # Debug the parsing step by step
                    print("\nDebugging parsing steps:")
                    lines = [line.strip() for line in block.split('\n') if line.strip()]
                    print(f"  Total lines: {len(lines)}")
                    
                    if lines:
                        first_line = lines[0]
                        print(f"  First line: {first_line}")
                        
                        # Test question patterns
                        question_match = None
                        for pattern in parser.question_patterns:
                            question_match = re.match(pattern, first_line, re.DOTALL)
                            if question_match:
                                print(f"  ✓ Question pattern matched: {pattern}")
                                print(f"  ✓ Question text: {question_match.group(2).strip()}")
                                break
                        
                        if not question_match:
                            print(f"  ✗ No question pattern matched")
                            print(f"  Available patterns: {parser.question_patterns}")
                        
                        # Test answer patterns
                        answer_lines = []
                        for line in lines[1:]:
                            for pattern in parser.answer_patterns:
                                if re.match(pattern, line):
                                    answer_lines.append(line)
                                    break
                        
                        print(f"  Answer lines found: {len(answer_lines)}")
                        for ans_line in answer_lines:
                            print(f"    {ans_line}")
                        
                        # Test correct answer patterns
                        correct_answer_lines = []
                        for line in lines:
                            for pattern in parser.correct_answer_patterns:
                                if re.search(pattern, line, re.IGNORECASE):
                                    correct_answer_lines.append(line)
                                    break
                        
                        print(f"  Correct answer lines found: {len(correct_answer_lines)}")
                        for corr_line in correct_answer_lines:
                            print(f"    {corr_line}")
                    
            except Exception as e:
                print(f"\n✗ Exception during parsing: {e}")
                import traceback
                traceback.print_exc()
                
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_block_parsing()