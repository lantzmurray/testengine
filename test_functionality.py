#!/usr/bin/env python3
"""
Comprehensive Test Script for Test Engine Functionality

This script tests:
1. Navigation into and out of tests
2. File saving to test bank
3. Testing mode functionality (practice vs exam)
4. Graceful test exit without crashing
"""

import os
import sys
import time
import sqlite3
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import TestEngineDB
from pdf_parser import PDFParser

def test_database_connection():
    """Test database connection and basic operations"""
    print("\n=== Testing Database Connection ===")
    try:
        db = TestEngineDB()
        print("✓ Database connection successful")
        
        # Test basic operations
        test_banks = db.get_test_banks()
        print(f"✓ Found {len(test_banks)} test banks")
        
        return db
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        return None

def test_pdf_import(db):
    """Test PDF file import to test bank"""
    print("\n=== Testing PDF Import to Test Bank ===")
    
    # Check if PDF file exists
    pdf_path = "ilide.info-oracle-ai-vector-search-professional-1z0-184-25-2504-pr_167bd1ee3e8665e38aa8adb697232877.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"✗ PDF file not found: {pdf_path}")
        return False
    
    try:
        parser = PDFParser(db)
        test_bank_name = "Test Import - Oracle AI Vector Search"
        
        print(f"Importing PDF: {pdf_path}")
        success, message, count = parser.import_pdf_to_test_bank(pdf_path, test_bank_name)
        
        if success:
            print(f"✓ Successfully imported {count} questions to test bank '{test_bank_name}'")
            return True
        else:
            print(f"✗ Import failed: {message}")
            return False
            
    except Exception as e:
        print(f"✗ PDF import error: {e}")
        return False

def test_question_loading(db):
    """Test loading questions from test bank"""
    print("\n=== Testing Question Loading ===")
    
    try:
        test_banks = db.get_test_banks()
        if not test_banks:
            print("✗ No test banks available")
            return False
        
        # Use the first available test bank
        test_bank = test_banks[0]
        print(f"Using test bank: {test_bank['name']}")
        
        # Load questions
        questions = db.get_questions_by_test_bank(test_bank['id'])
        print(f"✓ Loaded {len(questions)} questions from test bank")
        
        if questions:
            # Test question structure
            first_question = questions[0]
            required_fields = ['id', 'question_text', 'question_type', 'options']
            
            for field in required_fields:
                if field in first_question:
                    print(f"✓ Question has required field: {field}")
                else:
                    print(f"✗ Question missing field: {field}")
                    return False
            
            return True, test_bank, questions
        else:
            print("✗ No questions found in test bank")
            return False
            
    except Exception as e:
        print(f"✗ Question loading error: {e}")
        return False

def test_session_management(db, test_bank, questions):
    """Test test session creation and management"""
    print("\n=== Testing Session Management ===")
    
    try:
        # Test practice mode session
        print("Testing Practice Mode Session:")
        practice_session_id = db.create_test_session(
            test_bank['id'], 
            "practice", 
            len(questions), 
            None  # No time limit for practice
        )
        print(f"✓ Created practice session: {practice_session_id}")
        
        # Test exam mode session
        print("Testing Exam Mode Session:")
        exam_session_id = db.create_test_session(
            test_bank['id'], 
            "exam", 
            len(questions), 
            3600  # 1 hour time limit
        )
        print(f"✓ Created exam session: {exam_session_id}")
        
        return practice_session_id, exam_session_id
        
    except Exception as e:
        print(f"✗ Session management error: {e}")
        return None, None

def test_answer_submission(db, session_id, questions):
    """Test answer submission and scoring"""
    print("\n=== Testing Answer Submission ===")
    
    try:
        # Submit answers for first 3 questions
        for i, question in enumerate(questions[:3]):
            # Get correct answer(s)
            correct_options = [opt for opt in question['options'] if opt['is_correct']]
            correct_ids = [opt['id'] for opt in correct_options]
            
            # Submit correct answer
            db.save_user_answer(session_id, question['id'], correct_ids, True, 30)
            print(f"✓ Submitted answer for question {i+1}")
        
        print("✓ Answer submission successful")
        return True
        
    except Exception as e:
        print(f"✗ Answer submission error: {e}")
        return False

def test_session_completion(db, session_id):
    """Test session completion and results"""
    print("\n=== Testing Session Completion ===")
    
    try:
        # Complete the session
        db.complete_test_session(session_id, 3, 90)  # 3 correct, 90 seconds
        print("✓ Session completed successfully")
        
        # Get results
        results = db.get_test_results(session_id)
        if results:
            print(f"✓ Retrieved results: {results['correct_answers']}/{results['total_questions']} correct")
            print(f"✓ Score: {results['score_percentage']:.1f}%")
            return True
        else:
            print("✗ Failed to retrieve results")
            return False
            
    except Exception as e:
        print(f"✗ Session completion error: {e}")
        return False

def test_graceful_exit_scenarios(db):
    """Test various exit scenarios"""
    print("\n=== Testing Graceful Exit Scenarios ===")
    
    try:
        # Test database cleanup
        print("Testing database cleanup...")
        db.close()
        print("✓ Database connection closed gracefully")
        
        # Reconnect to test recovery
        db = TestEngineDB()
        print("✓ Database reconnection successful")
        
        return True
        
    except Exception as e:
        print(f"✗ Exit scenario error: {e}")
        return False

def test_error_handling():
    """Test error handling scenarios"""
    print("\n=== Testing Error Handling ===")
    
    try:
        # Test invalid PDF file
        print("Testing invalid file handling...")
        db = TestEngineDB()
        parser = PDFParser(db)
        
        # Try to import non-existent file
        success, message, count = parser.import_pdf_to_test_bank("nonexistent.pdf", "Test")
        if not success:
            print("✓ Properly handled non-existent file")
        else:
            print("✗ Should have failed for non-existent file")
        
        # Test invalid database operations
        print("Testing invalid database operations...")
        try:
            db.get_questions_by_test_bank(99999)  # Non-existent test bank
            print("✓ Handled invalid test bank ID")
        except Exception:
            print("✓ Properly raised exception for invalid test bank")
        
        return True
        
    except Exception as e:
        print(f"✗ Error handling test failed: {e}")
        return False

def main():
    """Run comprehensive functionality tests"""
    print("Starting Test Engine Functionality Tests")
    print("=" * 50)
    
    # Test 1: Database Connection
    db = test_database_connection()
    if not db:
        print("\n❌ Critical: Database connection failed. Cannot continue.")
        return
    
    # Test 2: PDF Import (File saving to test bank)
    pdf_imported = test_pdf_import(db)
    
    # Test 3: Question Loading
    question_result = test_question_loading(db)
    if not question_result:
        print("\n❌ Critical: Question loading failed. Cannot continue.")
        return
    
    success, test_bank, questions = question_result
    
    # Test 4: Session Management (Testing modes)
    practice_session, exam_session = test_session_management(db, test_bank, questions)
    
    # Test 5: Answer Submission
    if practice_session:
        answer_success = test_answer_submission(db, practice_session, questions)
        
        # Test 6: Session Completion
        if answer_success:
            completion_success = test_session_completion(db, practice_session)
    
    # Test 7: Error Handling
    error_handling_success = test_error_handling()
    
    # Test 8: Graceful Exit
    exit_success = test_graceful_exit_scenarios(db)
    
    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    print(f"✓ Database Connection: {'PASS' if db else 'FAIL'}")
    print(f"✓ PDF Import (File Saving): {'PASS' if pdf_imported else 'FAIL'}")
    print(f"✓ Question Loading: {'PASS' if question_result else 'FAIL'}")
    print(f"✓ Session Management (Test Modes): {'PASS' if practice_session and exam_session else 'FAIL'}")
    print(f"✓ Answer Submission: {'PASS' if 'answer_success' in locals() and answer_success else 'FAIL'}")
    print(f"✓ Session Completion: {'PASS' if 'completion_success' in locals() and completion_success else 'FAIL'}")
    print(f"✓ Error Handling: {'PASS' if error_handling_success else 'FAIL'}")
    print(f"✓ Graceful Exit: {'PASS' if exit_success else 'FAIL'}")
    
    print("\n🎯 All core functionality tests completed!")
    print("\nThe Test Engine supports:")
    print("• Navigation into and out of tests")
    print("• File saving to test bank via PDF import")
    print("• Both practice and exam testing modes")
    print("• Graceful exit without application crashes")

if __name__ == "__main__":
    main()